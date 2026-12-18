"""Web demo server (standard library only).

Run:  python web/server.py [--port 8000]      then open http://127.0.0.1:8000
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import traceback
import uuid
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from nest import solve_sparrow, sparrow_bridge           # noqa: E402
from nest.checker import check                           # noqa: E402
from nest.geometry import instance_from_dict             # noqa: E402
from nest.site_format import to_site                     # noqa: E402

import agent                                             # noqa: E402  (web/agent.py: the AI chat assistant)

STATIC = os.path.join(ROOT, "web", "static")
TRAIN_CANDIDATES = (
    os.path.join(ROOT, "dataset", "train"),
    os.path.join(ROOT, "ITHackathon-main", "train"),
    os.path.join(ROOT, "ITHackathon", "train"),
)
DATASET_URL = "https://github.com/miqua2308/ITHackathon.git"      # the public train sets; not part of this repo
SAMPLE_RE = re.compile(r"^set_\d{6}\.json$")
MAX_BODY = 32 * 1024 * 1024
STRONG_SECONDS = 110           # like the contest command line (python -m nest.solve_sparrow, --time 110)
TIME_LIMIT_MAX = STRONG_SECONDS
# the page can be public (README: "Link công khai"), so it takes only inputs within the problem's limits,
# queues few solves and forgets old ones
MAX_WAITING = 3                # solves waiting behind the running one; more are refused until one ends
KEEP_FINISHED = 30             # finished solves kept for /api/job and /api/stream
MAX_L, MAX_W = 6000, 1500      # the problem's fabric
MAX_TYPES, MAX_PIECES, MAX_VERTICES = 30, 40, 256      # the problem's limits on one set

JOBS = {}
JOBS_LOCK = threading.Lock()
SOLVE_LOCK = threading.Lock()  # one solve at a time: both engines use most CPU cores


def train_dir():
    """Return the first training dataset directory containing sample JSON files."""
    for path in TRAIN_CANDIDATES:
        if os.path.isdir(path) and any(SAMPLE_RE.match(f) for f in os.listdir(path)):
            return path
    for entry in sorted(os.listdir(ROOT)):
        path = os.path.join(ROOT, entry, "train")
        if os.path.isdir(path) and any(SAMPLE_RE.match(f) for f in os.listdir(path)):
            return path
    return TRAIN_CANDIDATES[0]


def has_samples():
    path = train_dir()
    return os.path.isdir(path) and any(SAMPLE_RE.match(f) for f in os.listdir(path))


def ensure_dataset():
    """Clone the public train sets into dataset/ when this machine has none (a fresh clone or pull of the repo)."""
    if has_samples():
        return
    target = os.path.join(ROOT, "dataset")
    print(f"Chưa có bộ train, đang tải từ {DATASET_URL} vào dataset/ ...", flush=True)
    # give up on a dead connection, and never wait for a password prompt
    cmd = ["git", "-c", "http.lowSpeedLimit=1000", "-c", "http.lowSpeedTime=30",
           "clone", "--depth", "1", "--quiet", DATASET_URL, target]
    try:
        subprocess.run(cmd, check=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.CalledProcessError) as e:
        why = "xem lỗi git ở trên" if isinstance(e, subprocess.CalledProcessError) else "máy chưa cài git?"
        print(f"Không tải được bộ train ({why}).", flush=True)
        print(f"Tự tải bằng lệnh: git clone {DATASET_URL} dataset", flush=True)
        return
    print(f"Đã tải bộ train: {train_dir()}" if has_samples() else "Đã tải nhưng không thấy tệp set_*.json.", flush=True)


def sparrow_available():
    return os.path.exists(sparrow_bridge.SPARROW_EXE)


def summarize(inst):
    ub = inst.L * inst.W / inst.set_area
    return {
        "L": inst.L, "W": inst.W,
        "types": [{"id": p.id, "quantity": p.quantity, "area": p.area,
                   "vertices": p.vertices, "radius": p.radius} for p in inst.pieces],
        "set_area": inst.set_area,
        "pieces_per_set": inst.pieces_per_set,
        "area_bound": ub,
        "max_sets": int(math.floor(ub + 1e-9)),
    }


def result_stats(inst, sol, seconds, engine):
    res = check(inst, sol)
    return {
        "engine": engine,
        "valid": res["valid"],
        "n": res["n"],
        "utilization": res["utilization"],
        "waste_area": res["waste_area"],
        "fabric_area": inst.L * inst.W,
        "area_bound": inst.L * inst.W / inst.set_area,
        "pieces": len(sol.get("placements", [])),
        "errors": res["errors"][:20],
        "seconds": seconds,
    }


def drop_until_valid(inst, sol):
    res = check(inst, sol)
    while not res["valid"] and sol["placements"]:
        last = max(p["set_id"] for p in sol["placements"])
        sol = {"placements": [p for p in sol["placements"] if p["set_id"] != last]}
        res = check(inst, sol)
    return sol


def check_limits(inst):
    """Refuses inputs beyond the problem's limits (a public page should not take any size)."""
    if inst.L > MAX_L or inst.W > MAX_W:
        raise ValueError(f"Tấm vải tối đa {MAX_L} × {MAX_W} mm như đề.")
    if len(inst.pieces) > MAX_TYPES:
        raise ValueError(f"Một bộ có tối đa {MAX_TYPES} loại mảnh (đầu vào có {len(inst.pieces)}).")
    if inst.pieces_per_set > MAX_PIECES:
        raise ValueError(f"Một bộ có tối đa {MAX_PIECES} mảnh (đầu vào có {inst.pieces_per_set}).")
    for pt in inst.pieces:
        if pt.is_circle and pt.radius < 1:
            raise ValueError(f"Bán kính của {pt.id} phải ≥ 1 mm như đề.")
        if not pt.is_circle and len(pt.vertices) > MAX_VERTICES:
            raise ValueError(f"Mảnh {pt.id} có {len(pt.vertices)} đỉnh; đề cho tối đa {MAX_VERTICES}.")


def pending_jobs():
    """Solves queued or running (call with JOBS_LOCK held)."""
    return [j for j in JOBS.values() if j["status"] in ("queued", "running")]


def prune_jobs():
    """Forgets all but the newest KEEP_FINISHED finished solves (call with JOBS_LOCK held)."""
    done = sorted((j["created"], k) for k, j in JOBS.items() if j["status"] in ("done", "error"))
    for _, k in done[:max(0, len(done) - KEEP_FINISHED)]:
        del JOBS[k]


class QueueFull(ValueError):
    pass


def start_job(inst):
    """Queues a strong solve of inst (within the problem's limits) and returns its job id."""
    check_limits(inst)
    engine, seconds = "strong", STRONG_SECONDS     # one mode since the fast one was dropped
    job_id = uuid.uuid4().hex[:12]
    with JOBS_LOCK:
        busy = len(pending_jobs())
        if busy > MAX_WAITING:
            raise QueueFull(f"Máy chủ đang bận: đã có {busy} lượt xếp đang chạy hoặc chờ. "
                            "Mỗi lượt mất khoảng 2 phút, vui lòng thử lại sau.")
        prune_jobs()
        JOBS[job_id] = {"status": "queued", "engine": engine, "budget": seconds, "log": [],
                        "started": None, "created": time.time(), "events": [],
                        "cond": threading.Condition()}
    threading.Thread(target=run_job, args=(job_id, inst, engine, seconds), daemon=True).start()
    return job_id


class AgentHost:
    """What the AI assistant (web/agent.py) may do on this server: read a set, solve it, wait for the solve."""

    @staticmethod
    def load(name, page_input):
        """(label, instance, train file name or None): the page's own JSON, or a train set by name."""
        if page_input is not None:
            return name or "JSON trên trang", instance_from_dict(page_input), None
        fname = (name or "").strip()
        fname = fname if fname.endswith(".json") else fname + ".json"
        if not SAMPLE_RE.match(fname):
            raise ValueError(f"Không có bộ train tên “{name}”. Tên đúng có dạng set_000250.")
        path = os.path.join(train_dir(), fname)
        if not os.path.isfile(path):
            raise ValueError(f"Máy chủ không có bộ {fname}.")
        with open(path, encoding="utf-8") as f:
            return fname, instance_from_dict(json.load(f)), fname

    summarize = staticmethod(summarize)
    start = staticmethod(start_job)

    @staticmethod
    def wait(job_id, timeout):
        job = JOBS.get(job_id)
        if job is None:
            return {"status": "error", "error": "Lượt xếp đã bị xóa khỏi máy chủ."}
        deadline = time.time() + timeout
        with job["cond"]:
            while job["status"] not in ("done", "error") and time.time() < deadline:
                job["cond"].wait(1.0)
        return {k: job.get(k) for k in ("status", "result", "log", "error")}


def run_job(job_id, inst, engine, seconds):
    job = JOBS[job_id]
    cond = job["cond"]

    def emit(ev_name, payload):
        with cond:
            job["events"].append((ev_name, payload))
            cond.notify_all()

    with SOLVE_LOCK:
        job["status"] = "running"
        job["started"] = time.time()
        emit("status", {"status": "running", "budget": seconds, "elapsed": 0.0})

        def log(msg):
            job["log"].append(msg)
            emit("log", {"line": msg, "elapsed": time.time() - job["started"]})

        def on_place(pl, trials=None):
            emit("place", {"placement": pl, "trials": trials or [], "elapsed": time.time() - job["started"]})

        def on_solution(sol, n):
            used = n * inst.set_area
            fabric = inst.L * inst.W
            emit("solution", {
                "solution": sol,
                "n": n,
                "utilization": used / fabric,
                "waste_area": fabric - used,
                "fabric_area": fabric,
                "pieces": len(sol.get("placements", [])),
                "elapsed": time.time() - job["started"],
            })

        try:
            # without sparrow this falls back to Model 2, then to the greedy solver (see solve_sparrow.fallback)
            sol, _ = solve_sparrow.solve(inst, seconds, log=log, on_place=on_place, on_solution=on_solution)
            sol = drop_until_valid(inst, sol)
            elapsed = time.time() - job["started"]
            job["result"] = {"solution": sol, "stats": result_stats(inst, sol, elapsed, engine)}
            job["status"] = "done"
            log(f"Xong: {job['result']['stats']['n']} bộ sau {elapsed:.1f} giây")
            emit("done", {"result": job["result"], "elapsed": elapsed})
        except Exception:  # report to the page instead of killing the thread; details only in the console
            traceback.print_exc()
            job["status"] = "error"
            job["error"] = "Thuật toán gặp lỗi khi xếp bộ này."
            emit("job_error", {"error": job["error"]})


class Handler(BaseHTTPRequestHandler):
    server_version = "NestDemo/1.0"

    def log_message(self, fmt, *args):
        pass

    # ---------- helpers
    def send_json(self, obj, status=HTTPStatus.OK):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, msg, status=HTTPStatus.BAD_REQUEST):
        self.send_json({"error": msg}, status)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BODY:
            raise ValueError("Dữ liệu gửi lên rỗng hoặc quá lớn.")
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except json.JSONDecodeError:
            raise ValueError("JSON không hợp lệ.")

    def send_file(self, path, ctype):
        with open(path, "rb") as f:
            body = f.read()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def stream_job(self, job):
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        cond = job["cond"]
        events = job["events"]
        cursor = 0
        while True:
            with cond:
                if cursor >= len(events) and job["status"] not in ("done", "error"):
                    cond.wait(timeout=0.4)
                batch = events[cursor:]
                cursor = len(events)
                finished = job["status"] in ("done", "error")
                started = job.get("started")
            try:
                if batch:
                    for ev_name, payload in batch:
                        line = f"event: {ev_name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
                        self.wfile.write(line.encode("utf-8"))
                else:
                    tick = {"elapsed": (time.time() - started) if started else 0.0, "status": job["status"]}
                    if job["status"] == "queued":
                        with JOBS_LOCK:
                            tick["ahead"] = sum(j["created"] < job["created"] for j in pending_jobs())
                    self.wfile.write(f"event: tick\ndata: {json.dumps(tick)}\n\n".encode("utf-8"))
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                break
            if finished and cursor >= len(events):
                break

    # ---------- routes
    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        if url.path in ("/", "/index.html"):
            return self.send_file(os.path.join(STATIC, "index.html"), "text/html; charset=utf-8")
        if url.path.startswith("/static/"):
            name = os.path.basename(url.path)
            path = os.path.join(STATIC, name)
            types = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
                     ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".png": "image/png"}
            ext = os.path.splitext(name)[1]
            if ext in types and os.path.isfile(path):
                return self.send_file(path, types[ext])
            return self.send_error_json("Không có tệp này.", HTTPStatus.NOT_FOUND)
        if url.path == "/api/info":
            return self.send_json({
                "sparrow": sparrow_available(),
                "strong_seconds": STRONG_SECONDS,
                "time_limit_max": TIME_LIMIT_MAX,
                "agent": agent.status(),
            })
        if url.path == "/api/agent":
            try:
                since = max(0, int((q.get("since") or ["0"])[0]))
            except ValueError:
                since = 0
            out = agent.events((q.get("id") or [""])[0], since)
            if out is None:
                return self.send_error_json("Cuộc trò chuyện đã hết hạn.", HTTPStatus.NOT_FOUND)
            return self.send_json(out)
        if url.path == "/api/samples":
            tdir = train_dir()
            names = sorted(f for f in os.listdir(tdir) if SAMPLE_RE.match(f)) if os.path.isdir(tdir) else []
            return self.send_json({"names": names})
        if url.path == "/api/sample":
            name = (q.get("name") or [""])[0]
            tdir = train_dir()
            path = os.path.join(tdir, name)
            if not SAMPLE_RE.match(name) or not os.path.isfile(path):
                return self.send_error_json("Không tìm thấy bộ mẫu.", HTTPStatus.NOT_FOUND)
            with open(path, encoding="utf-8") as f:
                return self.send_json({"name": name, "input": json.load(f)})
        if url.path == "/api/job":
            job = JOBS.get((q.get("id") or [""])[0])
            if not job:
                return self.send_error_json("Không có tác vụ này.", HTTPStatus.NOT_FOUND)
            out = {k: job.get(k) for k in ("status", "engine", "budget", "log", "error", "result")}
            out["elapsed"] = time.time() - job["started"] if job.get("started") else 0
            return self.send_json(out)
        if url.path == "/api/stream":
            job = JOBS.get((q.get("id") or [""])[0])
            if not job:
                return self.send_error_json("Không có tác vụ này.", HTTPStatus.NOT_FOUND)
            return self.stream_job(job)
        return self.send_error_json("Không có đường dẫn này.", HTTPStatus.NOT_FOUND)

    def do_POST(self):
        url = urlparse(self.path)
        try:
            body = self.read_json()
            if url.path == "/api/inspect":
                inst = instance_from_dict(body.get("input"))
                return self.send_json({"summary": summarize(inst)})
            if url.path == "/api/solve":
                try:
                    return self.send_json({"job_id": start_job(instance_from_dict(body.get("input")))})
                except QueueFull as e:
                    return self.send_error_json(str(e), HTTPStatus.TOO_MANY_REQUESTS)
            if url.path == "/api/agent":
                page = body.get("page") or {}
                page_input = page.get("input")
                if page_input is not None and not isinstance(page_input, dict):
                    raise ValueError("Dữ liệu trang không hợp lệ.")
                try:
                    chat_id = agent.start_turn(AgentHost, body.get("chat_id"), body.get("message"),
                                               str(page.get("name") or "")[:120] or None, page_input)
                except agent.Busy as e:
                    return self.send_error_json(str(e), HTTPStatus.TOO_MANY_REQUESTS)
                return self.send_json({"chat_id": chat_id})
            if url.path == "/api/check":
                inst = instance_from_dict(body.get("input"))
                sol = body.get("solution")
                if not isinstance(sol, dict):
                    raise ValueError("Đáp án phải là JSON có 'placements'.")
                return self.send_json({"stats": result_stats(inst, sol, None, "upload")})
            if url.path == "/api/site-format":
                inst = instance_from_dict(body.get("input"))
                return self.send_json(to_site(inst, body.get("solution")))
        except (ValueError, KeyError, TypeError) as e:
            return self.send_error_json(str(e) or "Dữ liệu không hợp lệ.")
        return self.send_error_json("Không có đường dẫn này.", HTTPStatus.NOT_FOUND)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # messages are Vietnamese; Windows consoles default to cp1252
    ensure_dataset()

    def say_agent():       # checks the Claude API once at start, so the first page load does not wait for it
        st = agent.status()
        print(f"Trợ lý AI: bật ({st['model']})" if st["enabled"] else f"Trợ lý AI: tắt, {st['reason']}", flush=True)
    threading.Thread(target=say_agent, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), Handler)
    print(f"Web demo: http://0.0.0.0:{a.port}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
