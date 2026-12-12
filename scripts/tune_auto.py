"""Screens many of sparrow's internal constants at once, for block packing in about a minute.

Every batch packs one random block (training set, sets per block) with 5 different random settings in
parallel, like phase A. In the space "wide" each constant keeps its default with probability 2/3, else it
takes one of its alternatives; "fine" follows the promising directions further, all values equally likely.
Comparing runs inside a batch removes the difference between blocks, and a linear model over
all batches gives the effect of every alternative with its standard error. Runs append to a log, so the
screening can be stopped and continued at any time.

The space "squeeze" does the same for phase B: every run squeezes a whole strip of n + 1 sets in 5 parallel
windows with random settings; the strips to start from are packed once and kept in out/autotune/starts.

The sets of the benchmark (set_000000, 050, ...) and the held-out sets (025, 075, ...) are never used.
The defaults are those of solver v10: BASE plus sparrow's own constants; in the space "around", solver v11's.

Usage: python scripts/tune_auto.py run --hours 4 [--space wide|fine|combo|around|squeeze]
                                                                         (log: out/autotune/<space>.jsonl)
       python scripts/tune_auto.py report [--space wide]
"""
import argparse
import json
import math
import os
import pickle
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nest import blocks as bk            # noqa: E402
from nest import solve_sparrow as ss     # noqa: E402
from nest import sparrow_bridge as sb    # noqa: E402
from nest.geometry import load_instance  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BASE = ("--expl-patience", "1", "50")
# name -> alternatives to the default; each is the value of the constant of that name, or a dict of constants
WIDE = {
    "expl_share": [0.6, 0.9], "expl_strikes": [2], "expl_iters": [25, 100], "expl_step": [0.0005, 0.003],
    "pool_std": [0.1, 0.5], "large_cut": [0.5, 0.95], "flip": [0.2, 0.5], "progress": [0.95, 0.995],
    "cont": [20, 100], "foc": [10, 50], "cds": [2, 5],
    "gls_max": [1.5, 3.0], "gls_min": [1.1, 1.4], "gls_decay": [0.9, 0.98], "eps": [0.005, 0.02],
    "cd_ok": [1.05, 1.3], "cd_fail": [0.35, 0.65],
    "pre_t0": [0.15, 0.4], "pre_t1": [0.01, 0.05], "pre_r0": [2.5, 10.0], "pre_r1": [0.5, 2.0],
    "snd_t0": [0.005, 0.02], "snd_t1": [0.0005, 0.003], "snd_r0": [0.25, 1.0], "snd_r1": [0.025, 0.15],
    "poles": [{"poles1": 32, "poles2": 10, "poles3": 5}, {"poles1": 100, "poles2": 30, "poles3": 15}],
    "ff": [0.25, 0.75], "c_pat": [{"c_strikes": 1, "c_iters": 50}, {"c_strikes": 10, "c_iters": 100}],
    "c_step0": [0.0002, 0.001], "simpl": [0.0005, 0.002], "conc": [0.005, 0.02],
}
FINE = {
    "eps": [0.005, 0.0025, 0.001], "cont": [20, 5], "pre_r1": [0.5, 0.25], "progress": [0.995, 0.999],
    "poles": [{"poles1": 32, "poles2": 10, "poles3": 5}, {"poles1": 20, "poles2": 7, "poles3": 4},
              {"poles1": 12, "poles2": 5, "poles3": 3}],
    "flip": [0.2], "snd_t0": [0.005, 0.0025], "expl_step": [0.002, 0.004], "cd_fail": [0.35], "cd_ok": [1.3],
    "gls_min": [1.1], "gls_max": [1.5], "uniq": [0.02, 0.1], "c_pat": [{"c_strikes": 1, "c_iters": 50}],
}
# whole combinations of what looked better in both screenings
_FEW = {"expl_step": 0.004, "c_strikes": 1, "c_iters": 50, "cont": 20}
_ALL = {**_FEW, "eps": 0.007, "snd_t0": 0.005, "poles1": 32, "poles2": 10, "poles3": 5, "gls_min": 1.1}
COMBO = {"combo": [_FEW, _ALL]}
# around solver v11's values (the base of this space), mostly past the edges of what was tried
V11 = dict(kv.split("=") for kv in ss.BLOCK_OPTIONS[ss.BLOCK_OPTIONS.index("--tune") + 1].split(","))
AROUND = {
    "expl_step": [0.006, 0.009], "c_pat": [{"c_strikes": 1, "c_iters": 25}, {"c_strikes": 2, "c_iters": 50}],
    "cont": [10, 30], "eps": [0.006, 0.0085], "snd_t0": [0.003], "gls_min": [1.05, 1.15],
    "poles": [{"poles1": 40, "poles2": 12, "poles3": 6}, {"poles1": 24, "poles2": 8, "poles3": 4}],
    "foc": [15, 35], "cds": [2, 4], "pre_r1": [0.5], "expl_iters": [30, 80], "progress": [0.97, 0.99],
    "gls_max": [1.75], "cd_fail": [0.4],
}
SQUEEZE = {
    "eps": [0.005, 0.0025], "cont": [20, 5], "foc": [12, 50], "cds": [2, 5], "pre_r1": [0.5], "snd_t0": [0.005],
    "poles": [{"poles1": 32, "poles2": 10, "poles3": 5}, {"poles1": 20, "poles2": 7, "poles3": 4}],
    "gls_max": [1.5, 3.0], "cd_ok": [1.3], "cd_fail": [0.35], "c_iters": [5, 20, 50],
    "w_step_min": [0.00005, 0.001], "w_up": [1.15, 1.6], "w_down": [0.4, 0.8],
    "w_swap": [0.1, 0.3, 0.6], "w_swap_step": [0.0, 0.003], "w_swap_iters": [20, 150], "w_swap_cut": [0.5, 0.95],
}
SPACES = {"wide": (WIDE, lambda v: 1 / 3), "fine": (FINE, lambda v: len(v) / (len(v) + 1)),
          "combo": (COMBO, lambda v: 2 / 3),
          "around": (AROUND, lambda v: len(v) / (len(v) + 1)),
          "squeeze": (SQUEEZE, lambda v: len(v) / (len(v) + 2))}


def tune_option(space, cfg):
    """cfg (name -> index of the alternative in space) as the value of sparrow's option --tune."""
    values = dict(V11) if space is AROUND else {}
    for name, k in cfg.items():
        v = space[name][k]
        values.update(v if isinstance(v, dict) else {name: v})
    return ",".join(f"{a}={b}" for a, b in values.items())


def run(a):
    space, p_change = SPACES[a.space]
    os.makedirs(os.path.dirname(a.log), exist_ok=True)
    rng = random.Random()
    numbers = [k for k in range(1000) if k % 25]
    end = time.time() + a.hours * 3600
    while time.time() < end:
        s = rng.choice(numbers)
        inst = load_instance(os.path.join(ROOT, "dataset", "train", f"set_{s:06d}.json"))
        cap = int(inst.L * inst.W / inst.set_area)
        m = rng.choice(bk.phase_a_runs(inst, a.slots, cap))
        cfgs = [{n: rng.randrange(len(v)) for n, v in space.items() if rng.random() < p_change(v)}
                for _ in range(a.slots)]
        ext = sb.to_ext(inst, m, sb.separation(0.02), name=f"b{m}")
        jobs = []
        for cfg in cfgs:
            extra = BASE + (("--tune", tune_option(space, cfg)) if cfg or space is AROUND else ())
            jobs.append(sb.SparrowJob(ext, a.time, a.workers, rng.randrange(1, 10 ** 6), extra=extra))
        while not all(j.done() for j in jobs):
            time.sleep(0.2)
        widths = [(r or {}).get("strip_width") for r in (j.result() for j in jobs)]
        with open(a.log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"set": s, "m": m, "time": a.time, "runs": list(zip(cfgs, widths))}) + "\n")


def load_start(s, a):
    """A whole strip of n + 1 sets for training set s, lined up from the blocks of a phase A; cached."""
    path = os.path.join(ROOT, "out", "autotune", "starts", f"{s:06d}.pkl")
    inst = load_instance(os.path.join(ROOT, "dataset", "train", f"set_{s:06d}.json"))
    if not os.path.exists(path):
        sep, cap, best = sb.separation(0.02), int(inst.L * inst.W / inst.set_area), {}
        jobs = [(m, sb.SparrowJob(sb.to_ext(inst, m, sep, name=f"b{m}"), 65, a.workers, k + 1, extra=BASE))
                for k, m in enumerate(bk.phase_a_runs(inst, a.slots, cap))]
        for m, j in jobs:
            j.proc.wait()
            sol = j.result()
            if sol and (m not in best or sol["strip_width"] < best[m]["strip_width"]):
                best[m] = sol
        lu = bk.Lineups([st for m in sorted(best) for st in bk.shapes_of(inst, m, best[m])], inst.L, sep)
        goal = lu.best()[0] + 1
        _, seq = lu.plan(goal)
        warm = sb.to_sparrow_solution(inst, lu.assemble(inst, seq, ss.SEAM_SPREAD), extra_sets=0)
        warm["strip_width"] = lu.length(seq, ss.SEAM_SPREAD)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump((goal, warm), f)
    with open(path, "rb") as f:
        return inst, *pickle.load(f)


def run_squeeze(a):
    space, p_change = SPACES[a.space]
    os.makedirs(os.path.dirname(a.log), exist_ok=True)
    rng = random.Random()
    numbers = random.Random(1).sample([k for k in range(1000) if k % 25], a.starts)
    starts = {s: load_start(s, a) for s in numbers}
    end = time.time() + a.hours * 3600
    while time.time() < end:
        for s in rng.sample(numbers, len(numbers)):
            inst, goal, warm = starts[s]
            cfg = {n: rng.randrange(len(v)) for n, v in space.items() if rng.random() < p_change(v)}
            job = sb.SparrowJob(sb.to_ext(inst, goal, sb.separation(0.02), name="whole"), a.time, a.workers,
                                rng.randrange(1, 10 ** 6), warm, windows=a.slots,
                                extra=("--tune", tune_option(space, cfg)) if cfg else ())
            job.proc.wait()
            w = (job.result() or {}).get("strip_width")
            with open(a.log, "a", encoding="utf-8") as f:
                f.write(json.dumps({"start": s, "from": warm["strip_width"], "time": a.time, "runs": [[cfg, w]]})
                        + "\n")
            if time.time() > end:
                break


def report(a):
    import numpy as np
    space = SPACES[a.space][0]
    names = [(n, k) for n, v in space.items() for k in range(len(v))]
    col = {nk: i for i, nk in enumerate(names)}
    X, y, failed, batches = [], [], 0, {}
    for i, line in enumerate(open(a.log, encoding="utf-8")):
        d = json.loads(line)
        batches.setdefault(d.get("start", f"line {i}"), []).extend(d["runs"])    # runs that can be compared
    for runs in batches.values():
        rows, ys = [], []
        for cfg, w in runs:
            if not w:
                failed += 1
                continue
            r = np.zeros(len(names))
            for n, k in cfg.items():
                r[col[n, k]] = 1
            rows.append(r)
            ys.append(w if a.space == "squeeze" else 100 * math.log(w))
        if len(rows) > 1:                            # inside a batch only: subtract the batch means
            rows, ys = np.array(rows), np.array(ys)
            X.append(rows - rows.mean(0))
            y.append(ys - ys.mean())
    batches = len(X)
    X, y = np.vstack(X), np.concatenate(y)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ beta
    dof = len(y) - batches - len(names)
    if dof <= 0:
        sys.exit(f"{batches} batches: not enough runs yet")
    s2 = float(res @ res) / dof
    unit = "mm" if a.space == "squeeze" else "%"
    se = np.sqrt(np.diag(np.linalg.pinv(X.T @ X)) * s2)
    print(f"{batches} batches, {len(y)} runs, {failed} failed; residual {math.sqrt(s2):.2f} {unit} per run")
    print(f"effect on the length in {unit} (negative = shorter = better), most significant first")
    for i in sorted(range(len(names)), key=lambda i: beta[i] / se[i]):
        n, k = names[i]
        print(f"  {n:12s} {str(space[n][k]):45s} {beta[i]:+.2f} ± {se[i]:.2f}   t = {beta[i] / se[i]:+.1f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "report"])
    ap.add_argument("--hours", type=float, default=4)
    ap.add_argument("--space", choices=list(SPACES), default="wide")
    ap.add_argument("--log", help="default: out/autotune/<space>.jsonl")
    ap.add_argument("--time", type=int, help="seconds per run (default 55, squeeze 36)")
    ap.add_argument("--starts", type=int, default=20, help="squeeze: number of strips")
    ap.add_argument("--slots", type=int, default=5)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    a.time = a.time or (36 if a.space == "squeeze" else 55)
    a.log = a.log or os.path.join(ROOT, "out", "autotune", a.space + ".jsonl")
    if a.what == "report":
        report(a)
    elif a.space == "squeeze":
        run_squeeze(a)
    else:
        run(a)


if __name__ == "__main__":
    main()
