"""Phase B: one whole-strip squeeze with all threads, or several independent squeezes side by side (best one kept)?

The squeeze levels off after ~30 s, but two runs from the same strip end 10-20 mm apart. Every config gets the
same threads and time; config "KxWwT" = K sparrow runs at once, each with W windows of T threads. The strips are
those of scripts/tune_auto.py (out/autotune/starts). Logs to out/autotune/portfolio.jsonl; reports the mean
squeeze per config and the difference to the first one, paired by strip.
Usage: python scripts/tune_squeeze.py run --configs 1x5w4 2x5w2 4x5w1 --rounds 3 [--time 36]
       python scripts/tune_squeeze.py report
"""
import argparse
import collections
import json
import os
import pickle
import random
import re
import statistics
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nest import solve_sparrow as ss     # noqa: E402
from nest import sparrow_bridge as sb    # noqa: E402
from nest.geometry import load_instance  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOG = os.path.join(ROOT, "out", "autotune", "portfolio.jsonl")


def squeeze(inst, goal, warm, config, secs, seed):
    k, w, t = map(int, re.fullmatch(r"(\d+)x(\d+)w(\d+)", config).groups())
    ext = sb.to_ext(inst, goal, sb.separation(0.02), name="whole")
    jobs = [sb.SparrowJob(ext, secs, t, seed + i, warm, windows=w, extra=ss.WHOLE_OPTIONS) for i in range(k)]
    while not all(j.done() for j in jobs):
        time.sleep(0.2)
    widths = [(j.result() or {}).get("strip_width") for j in jobs]
    return min(x for x in widths if x) if any(widths) else None


def run(a):
    rng = random.Random()
    starts = {}
    for f in sorted(os.listdir(os.path.join(ROOT, "out", "autotune", "starts"))):
        s = int(f[:6])
        inst = load_instance(os.path.join(ROOT, "dataset", "train", f"set_{s:06d}.json"))
        with open(os.path.join(ROOT, "out", "autotune", "starts", f), "rb") as fh:
            starts[s] = (inst, *pickle.load(fh))
    for _ in range(a.rounds):
        for s in rng.sample(sorted(starts), len(starts)):
            inst, goal, warm = starts[s]
            for config in rng.sample(a.configs, len(a.configs)):
                w = squeeze(inst, goal, warm, config, a.time, rng.randrange(1, 10 ** 6))
                with open(LOG, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"start": s, "from": warm["strip_width"], "time": a.time, "config": config,
                                        "width": w}) + "\n")


def report(a):
    rows = [json.loads(line) for line in open(LOG, encoding="utf-8")]
    gain = collections.defaultdict(lambda: collections.defaultdict(list))   # config -> start -> squeezes
    for r in rows:
        if r["width"]:
            gain[r["config"]][r["start"]].append(r["from"] - r["width"])
    base = "1x5w4" if "1x5w4" in gain else rows[0]["config"]          # the solver's set-up
    configs = [base] + sorted(c for c in gain if c != base)
    print(f"{len(rows)} runs; mm squeezed in {rows[0]['time']} s, mean over strips; "
          f"difference to {base} paired by strip")
    for c in configs:
        mean = statistics.mean(statistics.mean(v) for v in gain[c].values())
        d = [statistics.mean(v) - statistics.mean(gain[base][s]) for s, v in gain[c].items() if s in gain[base]]
        se = statistics.stdev(d) / len(d) ** 0.5 if len(d) > 1 else 0
        runs = sum(map(len, gain[c].values()))
        print(f"  {c:8s} {mean:6.1f} mm   {statistics.mean(d):+5.1f} ± {se:.1f} mm  ({runs} runs)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "report"])
    ap.add_argument("--configs", nargs="*", default=["1x5w4", "1x10w2", "2x5w2", "4x5w1", "2x10w1"])
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--time", type=int, default=36)
    a = ap.parse_args()
    run(a) if a.what == "run" else report(a)


if __name__ == "__main__":
    main()
