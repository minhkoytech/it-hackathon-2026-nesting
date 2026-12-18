"""AI agent of the web demo: a chat assistant on Claude (Messages API, tool use) that reads pattern sets and runs
the team's v16 solver, then explains the result in Vietnamese.

The layouts still come from the solver (sparrow + blocks) and the checker; the agent picks which tool to run and
explains what came back. It needs the `anthropic` package and Claude API credentials on the server
(ANTHROPIC_API_KEY, or `ant auth login` on a developer machine); without them the chat says so and nothing else
changes. The page can be public, so a whole server has a budget of turns per hour.
"""
import json
import os
import threading
import time
import traceback
import uuid
from collections import deque

MODEL = os.environ.get("AGENT_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("AGENT_EFFORT", "medium")
MAX_TOKENS = 16000
MAX_STEPS = 8                  # model calls for one user message
MAX_TURNS = 20                 # user messages in one chat
MAX_CHARS = 1500               # characters in one user message
TURNS_PER_HOUR = int(os.environ.get("AGENT_TURNS_PER_HOUR", "30"))     # all chats of this server together
KEEP_CHATS = 50
SOLVE_WAIT = 600               # seconds a tool waits for its solve (queue included)
LOG_TAIL = 30                  # solver log lines handed to the model

SYSTEM = """Bạn là trợ lý AI của website "Sơ đồ cắt vải" (bài toán xếp rập lên vải của IT Hackathon 2026).

Bài toán: xếp nhiều bộ rập hoàn chỉnh nhất lên một tấm vải (tối đa 6000 × 1500 mm). Mảnh cách nhau ít nhất 1 mm,
không cần cách mép vải; được xoay tự do, không được lật; chỉ bộ đủ mọi mảnh mới được tính. Điểm là vải thừa
WA = L·W − n·A_bộ, nên chỉ số bộ n quyết định; bằng nhau thì bài chạy nhanh hơn thắng. Mỗi đầu vào có tối đa 2 phút.

Bộ giải v16 của nhóm (chạy 110 giây mỗi bộ):
- Pha 1, xếp khối (khoảng 68 giây): Sparrow (mã nguồn mở, MIT) nén song song nhiều khối khoảng 30 mảnh; quy hoạch
  động chọn tổ hợp khối dài không quá chiều dài tấm có nhiều bộ nhất; các khối được trượt sát nhau theo biên thật.
- Pha 2, ép dải (khoảng 35 giây): dựng dải chứa n+1 bộ rồi nén cả dải song song ở nhiều vùng, 12 giây cuối theo đúng
  hình mảnh; thành công thì được thêm 1 bộ. Bỏ qua pha 2 nếu dải dài hơn tấm quá 4%; bỏ sớm khi tốc độ nén cho thấy
  không kịp.
- Mọi đáp án được dựng lại bằng số thực 64 bit và chấm bằng checker theo đúng luật đề; khe khi tối ưu là 1,02 mm.
- Kết quả đã đo: 401 bộ trên 20 bộ đánh giá (dùng 83,7% vải), 812 bộ trên 40 bộ, 100% hợp lệ, lâu nhất 104,5 giây.
  Solver nền (tham lam) được 342 bộ; bản có học máy XGBoost (Model 3) được 382 bộ.

Công cụ:
- describe_set: thông tin một bộ rập (nhanh). Tên là bộ train như set_000250, hoặc "current" cho bộ đang mở trên trang.
- solve_set: chạy bộ giải v16 cho một bộ rập, mất khoảng 110 giây (lâu hơn nếu đang có người xếp trước). Trang tự
  hiện sơ đồ trực tiếp trong lúc chạy. Chỉ gọi khi người dùng muốn xếp; mỗi tin nhắn chỉ một lần.

Cách trả lời:
- Tiếng Việt, ngắn gọn, văn bản thuần; liệt kê bằng dòng bắt đầu bằng "- ". Không dùng bảng hay tiêu đề markdown.
- Số liệu chỉ lấy từ kết quả công cụ hoặc dữ kiện ở trên; không đoán số bộ trước khi chạy. Không biết thì nói không biết.
- Khi báo kết quả xếp: số bộ, tỷ lệ dùng vải, vải thừa, thời gian, checker hợp lệ hay không, và còn cách cận trên
  theo diện tích bao nhiêu bộ (cận này không đạt được vì khe 1 mm và hình mảnh không khít nhau).
- Mỗi tin nhắn của người dùng bắt đầu bằng dòng [Trang đang mở: ...] do trang tự thêm, cho biết bộ "current" là bộ nào.
- Chỉ giúp về bài toán xếp rập, website và thuật toán của nhóm; việc khác thì từ chối nhẹ nhàng."""

TOOLS = [
    {
        "name": "describe_set",
        "description": ("Thông tin một bộ rập: kích thước tấm vải, số loại và số mảnh mỗi bộ, diện tích một bộ, "
                        "số bộ tối đa theo diện tích (cận trên), các loại mảnh lớn nhất. Chạy ngay, không tốn thời gian."),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": 'Tên bộ train, ví dụ "set_000250"; hoặc "current".'}},
            "required": ["name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "solve_set",
        "description": ("Chạy bộ giải v16 của nhóm (110 giây) cho một bộ rập và trả về số bộ, tỷ lệ dùng vải, vải thừa, "
                        "kết quả checker và các bước cuối của nhật ký. Trang hiển thị sơ đồ trực tiếp trong lúc chạy."),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": 'Tên bộ train, ví dụ "set_000250"; hoặc "current".'}},
            "required": ["name"],
            "additionalProperties": False,
        },
    },
]

TOOL_LABEL = {"describe_set": "Đang xem thông tin {name}", "solve_set": "Đang xếp {name} bằng bộ giải v16"}

CHATS = {}
CHATS_LOCK = threading.Lock()
TURN_TIMES = deque()           # start times of the turns in the last hour, all chats
_client = None


class Busy(Exception):
    """A turn the server refuses for now (the page shows the message as is)."""


_probe = {"ok": None, "reason": "", "at": 0.0}
_probe_lock = threading.Lock()


def status():
    """Whether this server can call Claude: one free request (the model's entry) the first time, again
    5 minutes after a failure. The page hides the chat when it cannot."""
    with _probe_lock:
        if _probe["ok"] is None or (not _probe["ok"] and time.time() - _probe["at"] > 300):
            try:
                import anthropic  # noqa: F401
            except ImportError:
                _probe.update(ok=False, reason="máy chủ chưa cài thư viện anthropic (pip install anthropic).")
            else:
                try:
                    client().with_options(timeout=10.0, max_retries=0).models.retrieve(MODEL)
                    _probe.update(ok=True, reason="")
                except Exception as e:  # noqa: BLE001
                    why = _api_error_text(e)
                    _probe.update(ok=False, reason=why[0].lower() + why[1:])
            _probe["at"] = time.time()
        return {"enabled": _probe["ok"], "model": MODEL, "reason": _probe["reason"]}


def client():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic()
    return _client


def _prune():
    """Forgets the oldest idle chats beyond KEEP_CHATS (call with CHATS_LOCK held)."""
    idle = sorted((c["touched"], k) for k, c in CHATS.items() if not c["busy"])
    for _, k in idle[:max(0, len(CHATS) - KEEP_CHATS)]:
        del CHATS[k]


def start_turn(host, chat_id, message, page_label, page_input):
    """Queues one user message; returns the chat id. The answer arrives as events (see events())."""
    message = (message or "").strip()
    if not message:
        raise ValueError("Tin nhắn rỗng.")
    if len(message) > MAX_CHARS:
        raise ValueError(f"Tin nhắn dài quá {MAX_CHARS} ký tự.")
    now = time.time()
    with CHATS_LOCK:
        while TURN_TIMES and now - TURN_TIMES[0] > 3600:
            TURN_TIMES.popleft()
        if len(TURN_TIMES) >= TURNS_PER_HOUR:
            raise Busy("Trợ lý AI đã dùng hết lượt của giờ này trên máy chủ. Vui lòng thử lại sau.")
        chat = CHATS.get(chat_id) if chat_id else None
        if chat is None:
            _prune()
            chat_id = uuid.uuid4().hex[:12]
            chat = {"messages": [], "events": [], "busy": False, "turns": 0, "touched": now,
                    "page_label": None, "page_input": None}
            CHATS[chat_id] = chat
        if chat["busy"]:
            raise Busy("Trợ lý đang trả lời tin nhắn trước.")
        if chat["turns"] >= MAX_TURNS:
            raise Busy(f"Cuộc trò chuyện đã đủ {MAX_TURNS} tin nhắn. Bấm “Cuộc trò chuyện mới” để bắt đầu lại.")
        chat["busy"] = True
        chat["turns"] += 1
        chat["touched"] = now
        chat["page_label"], chat["page_input"] = page_label, page_input
        TURN_TIMES.append(now)
    text = f"[Trang đang mở: {page_label or 'chưa có bộ rập nào'}]\n{message}"
    threading.Thread(target=_run_turn, args=(host, chat, text), daemon=True).start()
    return chat_id


def events(chat_id, since):
    chat = CHATS.get(chat_id)
    if chat is None:
        return None
    with CHATS_LOCK:
        return {"events": chat["events"][since:], "busy": chat["busy"]}


def _emit(chat, ev):
    with CHATS_LOCK:
        chat["events"].append(ev)
        chat["touched"] = time.time()


def _api_error_text(e):
    """A short Vietnamese message for a failed API call; details go to the server console."""
    import anthropic
    if isinstance(e, TypeError) and "authentication" in str(e).lower():
        return "Máy chủ chưa có khóa Claude API (biến môi trường ANTHROPIC_API_KEY)."
    if isinstance(e, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)):
        return "Khóa Claude API của máy chủ không hợp lệ hoặc không có quyền."
    if isinstance(e, anthropic.RateLimitError):
        return "Claude API đang giới hạn tốc độ. Vui lòng thử lại sau ít phút."
    if isinstance(e, anthropic.BadRequestError) and "credit" in str(e).lower():
        return "Tài khoản Claude API của máy chủ đã hết credit."
    if isinstance(e, anthropic.APIConnectionError):
        return "Máy chủ không kết nối được tới Claude API."
    return "Trợ lý AI gặp lỗi khi gọi Claude API."


def _run_turn(host, chat, text):
    msgs = chat["messages"]
    msgs.append({"role": "user", "content": text})
    solved = False
    try:
        for _ in range(MAX_STEPS):
            try:
                resp = client().beta.messages.create(
                    model=MODEL,
                    max_tokens=MAX_TOKENS,
                    system=SYSTEM,
                    tools=TOOLS,
                    messages=msgs,
                    thinking={"type": "adaptive"},
                    output_config={"effort": EFFORT},
                    cache_control={"type": "ephemeral"},
                    betas=["server-side-fallback-2026-07-01"],
                    fallbacks="default",                 # a declined request is retried on the recommended model
                )
            except Exception as e:  # noqa: BLE001 - every failure becomes one message on the page
                traceback.print_exc()
                _emit(chat, {"type": "error", "text": _api_error_text(e)})
                return
            # the whole content goes back as is: thinking blocks must be replayed unchanged
            msgs.append({"role": "assistant", "content": resp.content})
            for block in resp.content:
                if block.type == "text" and block.text.strip():
                    _emit(chat, {"type": "text", "text": block.text.strip()})
            if resp.stop_reason == "refusal":
                _emit(chat, {"type": "error", "text": "Trợ lý không trả lời yêu cầu này."})
                return
            if resp.stop_reason == "max_tokens":
                _emit(chat, {"type": "error", "text": "Câu trả lời dài quá giới hạn nên bị cắt."})
                return
            if resp.stop_reason == "pause_turn":
                continue
            calls = [b for b in resp.content if b.type == "tool_use"]
            if resp.stop_reason != "tool_use" or not calls:
                return
            results = []
            for call in calls:
                name = str((call.input or {}).get("name", "")).strip()
                _emit(chat, {"type": "tool", "tool": call.name,
                             "text": TOOL_LABEL.get(call.name, call.name).format(name=name or "?")})
                try:
                    if call.name == "solve_set" and solved:
                        raise ValueError("Mỗi tin nhắn chỉ chạy bộ giải một lần.")
                    if call.name == "solve_set":
                        solved = True
                    out = _run_tool(host, chat, call.name, name)
                    results.append({"type": "tool_result", "tool_use_id": call.id,
                                    "content": json.dumps(out, ensure_ascii=False)})
                except (ValueError, KeyError, TypeError) as e:     # bad name or input: the model may fix it
                    results.append({"type": "tool_result", "tool_use_id": call.id,
                                    "content": str(e) or "Không chạy được công cụ.", "is_error": True})
                except Exception:  # noqa: BLE001 - details only in the console
                    traceback.print_exc()
                    results.append({"type": "tool_result", "tool_use_id": call.id,
                                    "content": "Công cụ gặp lỗi trên máy chủ.", "is_error": True})
            msgs.append({"role": "user", "content": results})
        _emit(chat, {"type": "error", "text": "Trợ lý dừng vì đã gọi công cụ quá nhiều lần cho một tin nhắn."})
    finally:
        with CHATS_LOCK:
            chat["busy"] = False
            chat["events"].append({"type": "done"})


def _load(host, chat, name):
    """(label, instance, train set file name or None) for a tool's "name" argument."""
    if name in ("current", "", None):
        if chat["page_input"] is None and not chat["page_label"]:
            raise ValueError("Trang chưa mở bộ rập nào.")
        return host.load(chat["page_label"], chat["page_input"])
    return host.load(name, None)


def _run_tool(host, chat, tool, name):
    label, inst, sample = _load(host, chat, name)
    if tool == "describe_set":
        s = host.summarize(inst)
        biggest = sorted(s["types"], key=lambda t: -t["area"])[:5]
        return {
            "name": label,
            "fabric_mm": [s["L"], s["W"]],
            "piece_types": len(s["types"]),
            "pieces_per_set": s["pieces_per_set"],
            "set_area_mm2": round(s["set_area"]),
            "max_sets_by_area": s["max_sets"],
            "area_bound": round(s["area_bound"], 2),
            "largest_types": [{"id": t["id"], "quantity": t["quantity"], "area_mm2": round(t["area"]),
                               "shape": "tròn" if t["radius"] else f"đa giác {len(t['vertices'])} đỉnh"}
                              for t in biggest],
        }
    if tool == "solve_set":
        job_id = host.start(inst)
        # the page opens the train set (sample) if it shows another one, then follows the solve live
        _emit(chat, {"type": "job", "job_id": job_id, "name": label, "sample": sample})
        job = host.wait(job_id, SOLVE_WAIT)
        if job["status"] != "done":
            raise ValueError(job.get("error") or "Lượt xếp chưa xong trong thời gian chờ.")
        st = job["result"]["stats"]
        return {
            "name": label,
            "sets": st["n"],
            "checker_valid": st["valid"],
            "utilization_percent": round(100 * st["utilization"], 2),
            "waste_m2": round(st["waste_area"] / 1e6, 3),
            "seconds": round(st["seconds"], 1),
            "max_sets_by_area": int(st["area_bound"] + 1e-9),
            "log_tail": job["log"][-LOG_TAIL:],
        }
    raise ValueError(f"Không có công cụ {tool}.")
