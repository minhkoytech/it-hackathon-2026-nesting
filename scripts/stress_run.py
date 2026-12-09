"""Runs the contest command line on every input of a folder like the grader would: a fresh process per input,
wall-clock time including Python start-up, a hard limit, then the checker on the written answer.

Usage: python scripts/stress_run.py [--inputs out/stress/inputs] [--tag stress] [--time 110] [--threads N]
                                    [--limit 120] [--only name ...]
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from nest.checker import check             # noqa: E402
from nest.geometry import load_instance    # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", default=os.path.join(ROOT, "out", "stress", "inputs"))
    ap.add_argument("--tag", default="stress")
    ap.add_argument("--time", type=int, default=110)
    ap.add_argument("--threads", type=int)
    ap.add_argument("--limit", type=float, default=120.0, help="wall-clock limit per input (contest: 120 s)")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    outdir = os.path.join(ROOT, "out", "stress", a.tag)
    os.makedirs(outdir, exist_ok=True)
    names = sorted(f[:-5] for f in os.listdir(a.inputs) if f.endswith(".json"))
    if a.only:
        names = [n for n in names if n in a.only]
    rows = []
    for name in names:
        inp = os.path.join(a.inputs, name + ".json")
        out = os.path.join(outdir, name + ".json")
        if os.path.exists(out):
            os.remove(out)
        cmd = [sys.executable, "-m", "nest.solve_sparrow", inp, "-o", out, "--time", str(a.time)]
        if a.threads:
            cmd += ["--threads", str(a.threads)]
        t0 = time.time()
        status = "ok"
        with open(os.path.join(outdir, name + ".log"), "w", encoding="utf-8") as log:
            try:
                p = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=a.limit + 30,
                                   env={**os.environ, "PYTHONIOENCODING": "utf-8"})
                if p.returncode != 0:
                    status = f"exit {p.returncode}"
            except subprocess.TimeoutExpired:
                status = "killed"
        secs = time.time() - t0
        inst = load_instance(inp)
        n, valid, util = 0, False, 0.0
        if os.path.exists(out):
            try:
                with open(out, encoding="utf-8") as f:
                    res = check(inst, json.load(f))
                n, valid, util = res["n"], res["valid"], res["utilization"]
            except Exception as e:     # noqa: BLE001 - report, keep going
                status += f"; checker: {e}"
        else:
            status += "; no output"
        if secs > a.limit:
            status += f"; over {a.limit:.0f} s"
        ub = inst.L * inst.W / inst.set_area
        row = {"input": name, "pieces_per_set": inst.pieces_per_set, "area_bound": round(ub, 1), "n": n,
               "valid": valid, "utilization": round(util, 4), "seconds": round(secs, 1), "status": status}
        rows.append(row)
        print(f"{name:18s} n={n:5d} / {ub:8.1f}  util={util:6.1%}  {secs:6.1f}s  valid={valid}  {status}", flush=True)
    with open(os.path.join(outdir, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
