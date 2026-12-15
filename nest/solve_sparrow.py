"""Solvers that drive sparrow.

solve()        v10, block packing (see nest/blocks.py) aimed at one more set.
solve_strip()  v5, whole-fabric racing scheduler with two kinds of warm start:

1. A short greedy pass (blf) sets a floor: the answer is never worse.
2. Phase A: several sparrow processes pack n0+1, n0+2, ... sets in parallel. Each stops as soon as its
   strip fits the fabric (patched sparrow, --target-width). A slot that frees up first tries the next
   count "incrementally": the best n-set layout plus one extra set beside the fabric.
3. Phase B: every slot races on the smallest set count that does not fit yet. Most slots continue from
   its shortest strip so far ("tiếp"), a few start incrementally from the best n-set layout ("nối");
   tuning showed neither wins on every instance, so both run. When one succeeds the others are stopped
   and the race moves on to the next count.
Each result keeps the most complete sets inside a sliding window of length L (see sparrow_bridge.from_ext).

Usage: python -m nest.solve_sparrow input.json -o output.json [--time 110] [--svg out.svg]
"""
import argparse
import itertools
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import time
from collections import Counter

from . import sparrow_bridge as sb
from .checker import check
from .geometry import instance_to_dict, load_instance
from .render import render_svg

BASELINE_SECONDS = 6       # quick greedy floor
PHASE_A_SHARE = 0.45       # share of the sparrow time spent scanning set counts
WORKERS_EACH = 4           # sparrow separator threads per process
INC_SLOTS = 2              # phase-B slots that start from the best n-set layout + one extra set
HOPE_RATIO = 0.84          # phase A skips counts above this share of the area bound (best seen: 0.81)
SAFETY_SECONDS = 4         # checking + writing the answer after the last sparrow run
OVERSHOOT_SECONDS = 5      # sparrow finishes its current separation before stopping: ask for less time
HARD_STOP_SECONDS = 2      # kill whatever still runs this close to the total budget
MIN_JOB_SECONDS = 8        # do not start a sparrow run shorter than this
TARGET_SLACK = 0.05        # mm: stop sparrow once the strip is this much inside the fabric (f32 rounding)
POLL = 0.2


FALLBACK_SPARE = 4          # s: Model 2 is asked to finish this much before it gets killed (it stops its
                            # search 4 s before that; closing its 20-process pool can take a few seconds)


def kill_tree(proc):
    """Kills a process and its children (Model 2 runs a process pool)."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        os.killpg(proc.pid, signal.SIGKILL)
    proc.wait()


def fallback(inst, until, threads, log, on_place=None, on_solution=None):
    """Packing without sparrow until `until` (wall clock): the NOTE Model 2 in its own process, killed at
    `until` because its multi-start step does not watch the clock; when Model 2 cannot run (numba missing),
    the greedy floor with 8 angles (shown live through the callbacks). Returns an unchecked solution, or None."""
    from . import blf
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with tempfile.TemporaryDirectory() as d:
        inp, out = os.path.join(d, "input.json"), os.path.join(d, "output.json")
        with open(inp, "w", encoding="utf-8") as f:
            json.dump(instance_to_dict(inst), f)
        log(f"  chạy Model 2 (NOTE), còn {until - time.time():.0f} giây")
        cmd = [sys.executable, "-m", "note.solver", inp, "-o", out, "--until", f"{until - FALLBACK_SPARE:.3f}",
               "--workers", str(threads)]
        # one BLAS thread per process: OpenBLAS otherwise commits buffers for every core in every pool process
        # (1.5 GB each with 22 cores; 20 processes ran out of memory), and Model 2 does not use BLAS anyway
        env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
        proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                start_new_session=os.name != "nt")
        try:
            _, err = proc.communicate(timeout=max(0.0, until - time.time()))
        except subprocess.TimeoutExpired:
            kill_tree(proc)
            log("  Model 2 quá giờ, đã dừng")
            return None
        if proc.returncode == 0 and os.path.exists(out):
            with open(out, encoding="utf-8") as f:
                return json.load(f)
        tail = err.decode("utf-8", "replace").strip().splitlines()[-1:] or ["?"]
        log(f"  Model 2 không chạy được ({tail[0]})")
    secs = until - time.time()
    if secs < 2:
        return None
    log(f"  chạy solver nền {secs:.0f} giây, 8 góc xoay")
    return blf.solve(inst, time_limit=secs, angles=[k * math.pi / 4 for k in range(8)],
                     on_place=on_place, on_solution=on_solution)[0]


def threads_available():
    return max(4, (os.cpu_count() or 8) - 2)


def solve_strip(inst, time_limit=110, threads=None, margin=0.02, seed=0, log=None,
                baseline_seconds=BASELINE_SECONDS, workers_each=WORKERS_EACH):
    """v5. Returns (solution, n). time_limit is the total wall-clock budget in seconds."""
    from . import blf
    t_start = time.time()
    deadline = t_start + time_limit - SAFETY_SECONDS
    threads = threads or threads_available()
    slots = max(1, threads // workers_each)
    ub = inst.L * inst.W / inst.set_area
    cap = int(math.floor(ub + 1e-9))
    say = log or (lambda *_: None)
    clock = lambda: time.time() - t_start   # noqa: E731

    # 1) greedy floor
    angles = [k * math.pi / 2 for k in range(4)]
    base_sol, _ = blf.solve(inst, time_limit=baseline_seconds, angles=angles)
    base_res = check(inst, base_sol)
    best = {"sol": base_sol if base_res["valid"] else {"placements": []},
            "n": base_res["n"] if base_res["valid"] else 0,
            "sparrow": False}      # incremental warm starts only from a tight (sparrow) layout
    say(f"[{clock():5.1f}s] solver nền: {best['n']} bộ (trần diện tích {ub:.2f})")
    if best["n"] >= cap:
        return best["sol"], best["n"]

    sep = sb.separation(margin)
    target_width = inst.L - TARGET_SLACK
    layouts = {}            # n -> (strip width, sparrow solution) of the shortest strip seen
    running = {}            # SparrowJob -> n
    kinds = {}              # SparrowJob -> "mới" (from scratch) | "tiếp" (continues n's strip) | "nối" (incremental)
    seeds = itertools.count(seed + 1)

    def launch(n, until, warm=None, kind="mới"):
        secs = int(until - time.time()) - OVERSHOOT_SECONDS
        if secs < MIN_JOB_SECONDS or n > cap:
            return False
        ext = sb.to_ext(inst, n, sep, name=f"n{n}")
        job = sb.SparrowJob(ext, secs, workers_each, next(seeds), warm, target_width)
        running[job] = n
        kinds[job] = kind
        return True

    def incremental_warm():
        return sb.to_sparrow_solution(inst, best["sol"], extra_sets=1)

    def record(n, sol, kind):
        if sol is None:
            say(f"[{clock():5.1f}s]   n={n:3d} ({kind}): sparrow không trả kết quả")
            return
        width = sol["strip_width"]
        if n not in layouts or width < layouts[n][0]:
            layouts[n] = (width, sol)
        out, k = sb.from_ext(inst, sol, n)
        res = check(inst, out)
        say(f"[{clock():5.1f}s]   n={n:3d} ({kind}): dải dài {width:7.1f} mm ({width / inst.L:6.1%} tấm vải), "
            f"giữ được {k:3d} bộ, checker {'hợp lệ' if res['valid'] else 'LỖI'}")
        if res["valid"] and res["n"] > best["n"]:
            best["sol"], best["n"], best["sparrow"] = out, res["n"], True

    def kill_redundant():
        for job, n in list(running.items()):
            if n <= best["n"]:
                job.kill()
                del running[job]
                kinds.pop(job, None)

    def reap():
        """Collects finished jobs; returns how many finished."""
        finished = [j for j in running if j.done()]
        for job in finished:
            record(running.pop(job), job.result(), kinds.pop(job))
        if finished:
            kill_redundant()
        return len(finished)

    try:
        # 2) phase A: scan set counts above the floor; a slot that succeeds early takes the next count
        phase_a_end = time.time() + PHASE_A_SHARE * (deadline - time.time())
        hi = min(cap, max(best["n"] + 1, int(HOPE_RATIO * ub)), best["n"] + slots)
        counts = list(range(best["n"] + 1, hi + 1))
        order = (sorted(counts, reverse=True) * slots)[:slots]   # spare slots: extra seeds, highest counts first
        for n in order:
            if not launch(n, phase_a_end):
                break
        top = hi
        say(f"[{clock():5.1f}s] pha 1: sparrow thử n = {sorted(running.values())}, "
            f"{workers_each} luồng mỗi lượt, đến giây {phase_a_end - t_start:.0f}")
        while running and time.time() < deadline:
            time.sleep(POLL)
            if reap():
                while len(running) < slots:
                    busy = set(running.values())
                    free = [n for n in range(best["n"] + 1, top + 1) if n not in busy]
                    inc_busy = any(kinds[j] == "nối" and n == best["n"] + 1 for j, n in running.items())
                    if best["sparrow"] and not inc_busy and best["n"] < cap:
                        if not launch(best["n"] + 1, phase_a_end, incremental_warm(), "nối"):
                            break
                        top = max(top, best["n"] + 1)
                        continue
                    if free:
                        n = free[0]
                    elif best["n"] + 1 <= top:
                        n = best["n"] + 1          # second seed on the first count that does not fit yet
                    else:
                        top += 1
                        n = top
                    top = max(top, n)
                    if not launch(n, phase_a_end):
                        break

        # 3) phase B: race all slots on the next set count, warm-started from its shortest strip
        while best["n"] < cap and deadline - time.time() >= MIN_JOB_SECONDS:
            goal = best["n"] + 1
            n_inc = min(INC_SLOTS, slots - 1) if best["sparrow"] else 0
            if goal in layouts:
                warm = layouts[goal][1]
                for _ in range(slots - n_inc):
                    launch(goal, deadline, warm, "tiếp")
                how = f"{slots - n_inc} lượt tiếp từ dải {layouts[goal][0]:.1f} mm"
            else:
                for n in range(goal, goal + slots - n_inc):
                    launch(n, deadline)
                how = f"{slots - n_inc} lượt mới"
            if n_inc:
                inc = incremental_warm()
                for _ in range(n_inc):
                    launch(goal, deadline, inc, "nối")
                how += f", {n_inc} lượt nối từ {best['n']} bộ + 1 bộ"
            say(f"[{clock():5.1f}s] pha 2: đua n = {goal}: {how}")
            if not running:
                break
            hard_stop = t_start + time_limit - HARD_STOP_SECONDS
            while running and best["n"] < goal and time.time() < hard_stop:
                time.sleep(POLL)
                reap()
            if best["n"] < goal:
                break          # time is up without reaching the goal
            kill_redundant()
    finally:
        for job in list(running):
            job.kill()
    return best["sol"], best["n"]


BLOCK_PHASE_SHARE = 0.45   # share of the sparrow time for the first round of blocks, when phase B squeezes blocks
WHOLE_SHARE = 0.35         # share of the sparrow time for phase B when it squeezes the whole strip
PHASE_B_CHUNK = 20         # s per phase-B run; the next run restarts from the best block (tuned: 16-20 >= 50)
MIN_SLOTS = 3              # parallel sparrow runs on any machine: fewer threads each before fewer block sizes
SEAM_SPREAD = 0.3          # mm more at every seam of a whole-strip warm start: sparrow's shapes are slightly inflated
WHOLE_MAX_PIECES = 1200    # bigger strips take too much memory and time per step; phase B squeezes blocks instead
HOPELESS_SHARE = 0.04      # phase B ends when one more set overshoots the fabric by more than this share of it (240 mm):
                           # in 320 whole-strip squeezes of training sets the largest start that still gained a set
                           # was 120 mm, and no squeeze took off more than 165 mm in 36 s. Ending early wins ties,
                           # which go to the faster run. Not when the greedy floor beat every block line-up: such
                           # blocks are loose (thin slivers: 7600 mm off in 34 s). Set it to 1e9 to squeeze anyway
GIVE_UP_AFTER = 6          # s into a whole-strip squeeze, phase B also ends once the strip still overshoots the fabric
GIVE_UP_RATE = 3.0         # by more than the seconds the squeeze has left (+3 s for the merge round under way) times
GIVE_UP_PACE = 2           # this many mm/s, or this many times its pace over the last 6 s if faster (an odd input
GIVE_UP_ROUND = 3          # gained a set squeezing 5 mm/s), but not in its last 6 s. In 117 recorded squeezes
GIVE_UP_WINDOW = 6         # (training strips, the 40 measured sets, odd inputs) every success kept at least 2.3 times
                           # the room it needed. Set the rate to 1e9 to squeeze to the end (for comparing settings).
                           # Checking from 6 s instead of 12 keeps that room and saves ~0.7 s per set, if the pace is
                           # known: a slow start (256-vertex pieces: sparrow's first width at 2 s) has no 6 s window yet
EXACT_SECONDS = 12         # the last seconds of a whole-strip squeeze use exact outlines, not sparrow's simplified ones
                           # (up to 0.1% bigger): on 12 training strips x 2, 24 s + 12 s left the strip 5.3 +- 1.2 mm
                           # shorter than 36 s simplified (17/20 runs); exact outlines all along: 2.2 +- 1.8 mm
EXACT_OPTIONS = ("--simpl-tolerance", "0")
WHOLE_STOP_SECONDS = 2     # whole-strip runs watch the clock, but end with a merge and writing the answer
PROMPT_STOP_SECONDS = 1    # OVERSHOOT_SECONDS for a sparrow that watches the clock (the one with windows)
BLOCK_OPTIONS = ("--expl-patience", "1", "50",  # sparrow's 3 strikes x 200 iterations suit 20 min runs: in 60 s
                           # it gives up on a width, and shakes the layout up, only once
                 "--tune", "expl_step=0.004,c_strikes=1,c_iters=50,cont=20,eps=0.007,snd_t0=0.005,"
                           "poles1=32,poles2=10,poles3=5,gls_min=1.1")
                           # screened on 2600 runs of training blocks, together 0.45% +- 0.09% shorter blocks
WHOLE_OPTIONS = ("--tune", "eps=0.005,snd_t0=0.005")    # phase B, screened on 200 squeezes of 16 training strips:
                           # eps 0.005 squeezes 6.6 +- 2.0 mm more in 36 s (of 30 to 100 mm)
BLOCK_OPTIONS_FINENESS = 20    # ... but pieces smaller than in any training set (at most 19.1) need sparrow's own
                           # patience: 40 mm squares and triangles 3170 and 3317 sets with 1 x 50, else 3268 and 3325


def solve(inst, time_limit=110, threads=None, margin=0.02, seed=0, log=None,
          baseline_seconds=BASELINE_SECONDS, workers_each=WORKERS_EACH, trace=None,
          on_place=None, on_solution=None):
    """v10, block packing aimed at one more set. Returns (solution, n); time_limit is the wall-clock budget.

    1. greedy floor (blf), on the main thread while phase A runs;
    2. phase A: one sparrow run per block size m (m sets in the shortest strip), in parallel; spare slots
       run a second seed of the most promising sizes. The best line-up of blocks along the fabric is a
       knapsack over block sizes in which neighbouring blocks slide together until their pieces are
       SEAM_CLEAR apart, and a block may be turned 180 degrees for a better seam (blocks.Lineups);
    3. phase B aims at n + 1 sets: the shortest mix of blocks for n + 1 sets overshoots the fabric by
       some mm. That whole strip goes back to sparrow, which squeezes it in several windows at once and
       adds up their gains (our patch), until it fits the fabric; then the same for the next count.
    Where that is not possible (a sparrow built from an older patch, or very many pieces), phase B starts
    earlier and squeezes single blocks: every block size in that mix needs the same relative squeeze. All
    slots run ~20 s sparrow runs on those sizes (most used first), each warm-started from the best block so
    far with a new seed and that target width; after every run the mix and the targets are recomputed. When
    no mix of the sizes packed so far holds n + 1 sets (few slots, so few sizes), more sizes are packed.
    """
    from . import blf
    from . import blocks as bk
    t_start = time.time()
    deadline = t_start + time_limit - SAFETY_SECONDS
    hard_stop = t_start + time_limit - HARD_STOP_SECONDS
    threads = threads or threads_available()
    workers_each = min(workers_each, max(1, threads // MIN_SLOTS))   # 6 threads: 3 runs x 2, not 1 x 4
    slots = max(1, threads // workers_each)
    ub = inst.L * inst.W / inst.set_area
    cap = int(math.floor(ub + 1e-9))
    say = log or (lambda *_: None)
    clock = lambda: time.time() - t_start   # noqa: E731
    sep = sb.separation(margin)
    seeds = itertools.count(seed + 1)

    best = {"sol": {"placements": []}, "n": 0, "src": "solver nền"}
    block = {}        # m -> (width, sparrow solution) of the shortest strip for m sets
    shapes = {}       # m -> that block upright and turned 180 degrees, with the profiles of its edges
    running = {}      # SparrowJob -> m
    broken = []       # why sparrow could not start, if it could not
    launched = [0]    # sparrow runs started
    windows = sb.supports("--windows")                           # sparrow built from our v9 patch?
    usual_pieces = bk.fineness(inst) <= BLOCK_OPTIONS_FINENESS
    known = all(sb.supports(o) for o in BLOCK_OPTIONS + WHOLE_OPTIONS if o.startswith("--"))
    block_options = BLOCK_OPTIONS if usual_pieces and known else ()
    whole_options = WHOLE_OPTIONS if usual_pieces and known else ()
    exact_seconds = EXACT_SECONDS if usual_pieces and sb.supports(EXACT_OPTIONS[0]) else 0
    overshoot = PROMPT_STOP_SECONDS if windows else OVERSHOOT_SECONDS
    try_whole = windows and cap * inst.pieces_per_set <= WHOLE_MAX_PIECES
    whole = {}        # set count -> length its whole strip was squeezed to
    out_of_reach = []  # set counts phase B gave up on: their shortest line-up is far too long

    def start(m, until, warm=None, target=None):
        secs = int(until - time.time()) - overshoot
        if secs < MIN_JOB_SECONDS:
            return False
        ext = sb.to_ext(inst, m, sep, name=f"b{m}")
        try:
            job = sb.SparrowJob(ext, secs, workers_each, next(seeds), warm, target, extra=block_options)
        except OSError as e:     # no sparrow binary (it is built from source, not in the repo) or not runnable
            broken.append(e)
            return False
        running[job] = m
        launched[0] += 1
        return True

    def chunk_end(chunks=1):
        end = time.time() + chunks * PHASE_B_CHUNK + overshoot
        return deadline if deadline - end < MIN_JOB_SECONDS + overshoot else end

    def widths():
        return {m: w for m, (w, _) in block.items()}

    def lineups():
        return bk.Lineups([st for m in sorted(shapes) for st in shapes[m]], inst.L, sep)

    def accept(cand, n, src):
        best["sol"], best["n"], best["src"] = cand, n, src
        if on_place is not None:
            for placement in cand["placements"]:
                on_place(placement, [])
        if on_solution is not None:
            on_solution(best["sol"], best["n"])

    def combine(stage):
        lu = lineups()
        n, seq = lu.best()
        if n <= best["n"]:
            return
        cand = lu.assemble(inst, seq)
        res = check(inst, cand)
        say(f"[{clock():5.1f}s] {stage}: ghép {lu.describe(seq)} = {n} bộ, "
            f"checker {'hợp lệ' if res['valid'] else 'LỖI'}")
        if not res["valid"]:                    # safety net: the plain wall-to-wall line-up
            ws = widths()
            n, counts = bk.best_combination(ws, inst.L, sep)
            cand = bk.assemble(inst, {m: s for m, (_, s) in block.items()}, counts, sep)
            res = check(inst, cand)
            say(f"[{clock():5.1f}s] {stage}: ghép không trượt {bk.describe(counts, ws)} = {n} bộ, "
                f"checker {'hợp lệ' if res['valid'] else 'LỖI'}")
        if res["valid"] and res["n"] > best["n"]:
            accept(cand, res["n"], "khối")

    def reap():
        """Collects finished runs; True if any block got shorter."""
        better = False
        for job in [j for j in running if j.done()]:
            m = running.pop(job)
            sol = job.result()
            if sol is None:
                continue
            w = sol["strip_width"]
            if trace is not None:                   # every finished block, for experiments
                trace.append((m, w, sol))
            mark = ""
            if m not in block or w < block[m][0]:
                block[m] = (w, sol)
                shapes[m] = bk.shapes_of(inst, m, sol)
                better, mark = True, " *"
            say(f"[{clock():5.1f}s]   khối {m} bộ: dài {w:7.1f} mm = {(w + sep) / m:6.1f} mm/bộ{mark}")
        return better

    def widen(goal):
        """No line-up of the sizes packed so far holds goal sets: free slots pack the next untried sizes."""
        tried = set(block) | set(running.values())
        extra = [m for m in bk.pick_block_sizes(inst, len(tried) + slots, cap) if m not in tried]
        started = []
        for m in extra[:slots - len(running)]:
            if not start(m, chunk_end(2)):
                break
            started.append(m)
        if started:
            say(f"[{clock():5.1f}s] pha 2: các cỡ khối đã có không ghép được {goal} bộ; xếp thêm khối m = {started}")

    def squeeze_whole():
        """Phase B on the whole strip: the shortest line-up of best + 1 sets, squeezed by all threads in parallel
        windows until it fits the fabric or the time is up. Returns False if that is not possible."""
        goal = best["n"] + 1
        if goal > cap or goal in whole:
            return False
        lu = lineups()
        over, seq = lu.plan(goal)
        if seq and over > HOPELESS_SHARE * inst.L and best["src"] != "solver nền":
            out_of_reach.append(goal)
            say(f"[{clock():5.1f}s] pha 2: {goal} bộ = {lu.describe(seq)}, dư {over:.1f} mm: quá xa để nén vừa, dừng sớm")
            return False
        secs = int(deadline - time.time() - WHOLE_STOP_SECONDS)
        if not seq or secs < MIN_JOB_SECONDS:
            return False
        whole[goal] = inst.L + over
        warm = sb.to_sparrow_solution(inst, lu.assemble(inst, seq, SEAM_SPREAD), extra_sets=0)
        warm["strip_width"] = lu.length(seq, SEAM_SPREAD)
        exact = exact_seconds if secs - exact_seconds >= MIN_JOB_SECONDS else 0
        say(f"[{clock():5.1f}s] pha 2: {goal} bộ = {lu.describe(seq)}, dư {over:.1f} mm; "
            f"nén cả dải bằng {slots} vùng song song, {secs} giây"
            + (f" ({exact} giây cuối theo đúng hình mảnh)" if exact else ""))
        # sparrow's strip keeps a wall gap at both ends that the fabric does not need
        target = inst.L + 2 * sb.EDGE_ROOM - TARGET_SLACK
        seen, t0, sol = [], 0, None       # seen: (seconds into the squeeze, strip width) over both runs
        stages = [(secs - exact, whole_options)] + ([(exact, whole_options + EXACT_OPTIONS)] if exact else [])
        for run_secs, options in stages:
            job = sb.SparrowJob(sb.to_ext(inst, goal, sep, name="whole"), run_secs, workers_each, next(seeds),
                                sol or warm, target, windows=slots, extra=options)
            running[job] = goal
            look, gave_up = time.time() + 1, None
            while not job.done() and time.time() < hard_stop:
                time.sleep(POLL)
                if time.time() >= look:      # read sparrow's log once a second
                    look = time.time() + 1
                    now = seen + [(t0 + t, w) for t, w in job.progress()]
                    if now and GIVE_UP_AFTER <= now[-1][0] <= secs - GIVE_UP_WINDOW:
                        t, w = now[-1]
                        before = [p for p in now if p[0] <= t - GIVE_UP_WINDOW]   # its pace needs a full window
                        pace = (before[-1][1] - w) / (t - before[-1][0]) if before else math.inf
                        if w - inst.L > (secs - t + GIVE_UP_ROUND) * max(GIVE_UP_RATE, GIVE_UP_PACE * pace):
                            gave_up = t, w
                            break
            del running[job]
            if gave_up:
                job.kill()
                whole[goal] = gave_up[1]
                out_of_reach.append(goal)
                say(f"[{clock():5.1f}s] pha 2: sau {gave_up[0]} giây dải {goal} bộ còn dư "
                    f"{gave_up[1] - inst.L:.1f} mm, không kịp nén nốt: dừng sớm")
                return False
            if not job.done():
                job.kill()
                break
            seen += [(t0 + t, w) for t, w in job.progress()]
            t0 += run_secs
            out = job.result()
            if out is None:
                break
            sol = out
            if sol["strip_width"] <= target:
                break
        if sol is None:
            say(f"[{clock():5.1f}s] pha 2: sparrow không trả về dải nào")
            return True
        whole[goal] = sol["strip_width"]
        cand, _ = sb.from_ext(inst, sol, goal)
        res = check(inst, cand)
        say(f"[{clock():5.1f}s] pha 2: dải {goal} bộ còn dư {whole[goal] - inst.L:.1f} mm -> {res['n']} bộ, "
            f"checker {'hợp lệ' if res['valid'] else 'LỖI'}")
        if res["valid"] and res["n"] > best["n"]:
            accept(cand, res["n"], "cả dải")
        return True

    def refill():
        """Phase B on single blocks: fills free slots with runs aimed at best + 1 sets."""
        goal = best["n"] + 1
        if goal > cap or not block:
            return
        ws = widths()
        lu = lineups()
        over, seq = lu.plan(goal)
        if not seq:
            widen(goal)
            return
        counts = lu.counts(seq)
        share = {m: c * ws[m] for m, c in counts.items()}      # mm of the fabric each size takes
        squeeze = max(0.0, over) / sum(share.values())
        busy = Counter(running.values())
        started = []
        while len(running) < slots:
            m = min(share, key=lambda m: (busy[m], -share[m]))
            target = ws[m] * (1 - squeeze) - TARGET_SLACK
            if not start(m, chunk_end(), block[m][1], target):
                break
            busy[m] += 1
            started.append(f"{m}→{target:.0f}")
        if started:
            say(f"[{clock():5.1f}s] pha 2: {goal} bộ cần {lu.describe(seq)}, dư {over:.1f} mm "
                f"(nén {squeeze:.2%}); chạy khối {', '.join(started)} mm")

    try:
        # phase A: one block size per slot
        runs = bk.phase_a_runs(inst, slots, cap)
        share = 1 - WHOLE_SHARE if try_whole else BLOCK_PHASE_SHARE
        phase_a_end = time.time() + share * (deadline - time.time())
        for m in runs:
            start(m, phase_a_end)
        say(f"[{clock():5.1f}s] pha 1: xếp khối m = {runs} bộ song song ({inst.pieces_per_set} mảnh/bộ)")

        # the greedy floor runs on the main thread while sparrow packs the blocks
        # the live view only shows the floor's progress; best takes it after the checker below
        base_sol, _ = blf.solve(inst, time_limit=baseline_seconds, angles=[k * math.pi / 2 for k in range(4)],
                                on_place=on_place, on_solution=on_solution)
        base_res = check(inst, base_sol)
        if base_res["valid"] and base_res["n"] > best["n"]:
            best["sol"], best["n"] = base_sol, base_res["n"]
            if on_solution is not None:
                on_solution(best["sol"], best["n"])
        say(f"[{clock():5.1f}s] solver nền: {best['n']} bộ (trần diện tích {ub:.2f})")
        if best["n"] >= cap:
            return best["sol"], best["n"]

        while running and time.time() < hard_stop:
            time.sleep(POLL)
            if reap() and on_solution is not None:   # early line-ups only for the live view
                combine("pha 1")
        combine("pha 1")

        if not block and (broken or launched[0]):   # sparrow missing, or every run crashed
            why = f"không chạy được sparrow ({broken[0]})" if broken else "sparrow không trả về khối nào"
            say(f"[{clock():5.1f}s] {why}; dùng solver dự phòng")
            sol = fallback(inst, deadline, threads, say, on_place, on_solution)
            res = check(inst, sol) if sol else None
            if res is not None and res["valid"] and res["n"] > best["n"]:
                best["sol"], best["n"], best["src"] = sol, res["n"], "solver dự phòng"
                if on_solution is not None:
                    on_solution(best["sol"], best["n"])

        # phase B: aim at one more set, squeezing its whole strip; then the same for the next count, ...
        while try_whole and block and squeeze_whole():
            pass
        # ... or, where that is not possible, single blocks, re-planning after every run
        if not out_of_reach:
            refill()
        while running and time.time() < hard_stop and not out_of_reach:
            time.sleep(POLL)
            if reap():
                combine("pha 2")
            if len(running) < slots:
                refill()
    finally:
        for job in list(running):
            job.kill()
    # how many sets of this density fit: smoother than the whole number for comparing settings
    frac = max([lineups().fractional() if shapes else 0.0] + [inst.L * n / w for n, w in whole.items()])
    say(f"[{clock():5.1f}s] kết quả: {best['n']} bộ (từ {best['src']}); số bộ lẻ: {frac:.3f}")
    return best["sol"], best["n"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--time", type=int, default=110, help="total seconds (contest limit: 120 per input)")
    ap.add_argument("--threads", type=int, default=None, help="CPU threads to use (default: all but 2)")
    ap.add_argument("--svg")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # log lines are Vietnamese; Windows consoles default to cp1252
    t0 = time.time()
    inst = load_instance(a.input)
    sol, n = solve(inst, a.time, a.threads, log=lambda m: print(m, flush=True))
    with open(a.output, "w", encoding="utf-8") as f:
        json.dump(sol, f)
    res = check(inst, sol)
    if a.svg:
        with open(a.svg, "w", encoding="utf-8") as f:
            f.write(render_svg(inst, sol, f"n={res['n']}  utilization={res['utilization']:.2%}"))
    print(json.dumps({"n": res["n"], "utilization": round(res["utilization"], 4), "valid": res["valid"],
                      "seconds": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    main()
