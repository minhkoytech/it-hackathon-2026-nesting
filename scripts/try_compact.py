"""Experiment: can the (n+1)-set line-up be made to fit the fabric after v8 gives up?

Runs the v8 solver on some sets and keeps every block it packed. Then, on the same blocks (no seed noise):
  a) line-up from the shortest block of each size (what v8 does);
  b) line-up that may mix several blocks of the same size (other seeds seam together differently);
  c) b, then every piece slid left on its own as far as it goes (left-to-right compaction).
Prints by how many mm the (n+1)-set line-up overshoots the fabric in each case.

Usage: python scripts/try_compact.py set_000000 set_000700 ... [--time 110] [--keep 0.02]
"""
import argparse
import math
import os
import sys
import time

import numpy as np
import shapely
from shapely.geometry import Point, Polygon

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nest import blocks as bk                  # noqa: E402
from nest import sparrow_bridge as sb          # noqa: E402
from nest.checker import check                 # noqa: E402
from nest.geometry import load_instance        # noqa: E402
from nest.solve_sparrow import solve           # noqa: E402

CLEAR = 1.01     # mm kept between pieces while compacting (rule: >= 1 mm)


def compact(inst, sol, passes=2, reach=80.0):
    """Slides every piece left, in order of its left end, until it comes CLEAR mm from another piece or
    the fabric edge. Returns (new solution, length before, length after)."""
    pls = [dict(p) for p in sol["placements"]]
    radius = {pt.id: pt.radius for pt in inst.pieces}
    geoms, rads = [], []
    for p in pls:
        if "center" in p:
            geoms.append(Point(p["center"]))
            rads.append(radius[p["piece_id"]])
        else:
            geoms.append(Polygon(p["vertices"]))
            rads.append(0.0)
    geoms = np.array(geoms, dtype=object)
    rads = np.array(rads)
    b = shapely.bounds(geoms) + np.c_[-rads, -rads, rads, rads]
    before = b[:, 2].max()
    for _ in range(passes):
        for i in np.argsort(b[:, 0]):
            near = np.where((b[:, 1] < b[i, 3] + CLEAR) & (b[:, 3] > b[i, 1] - CLEAR)
                            & (b[:, 2] > b[i, 0] - reach) & (b[:, 0] < b[i, 2] + CLEAR))[0]
            near = near[near != i]
            d = 0.0
            for _ in range(60):
                g = shapely.affinity.translate(geoms[i], -d, 0) if d else geoms[i]
                gap = b[i, 0] - d                                  # room to the fabric's left edge
                if near.size:
                    gap = min(gap + CLEAR, float((shapely.distance(g, geoms[near]) - rads[i] - rads[near]).min()))
                    step = gap - CLEAR
                else:
                    step = gap
                if step < 1e-3:
                    break
                d += step
            if d > 0:
                geoms[i] = shapely.affinity.translate(geoms[i], -d, 0)
                b[i, 0] -= d
                b[i, 2] -= d
    for p, g in zip(pls, geoms):
        if "center" in p:
            p["center"] = [g.x, g.y]
        else:
            p["vertices"] = [list(c) for c in list(g.exterior.coords)[:-1]]
    return {"placements": pls}, before, b[:, 2].max()


def states_from(inst, trace, keep):
    """Block states of every size: the shortest block, plus others within `keep` of it (at most 6)."""
    by_m = {}
    for m, w, sol in trace:
        by_m.setdefault(m, []).append((w, sol))
    best, more = [], []
    for m, lst in by_m.items():
        lst.sort(key=lambda t: t[0])
        best += bk.shapes_of(inst, m, lst[0][1])
        for w, sol in lst[1:6]:
            if w <= lst[0][0] * (1 + keep):
                more += bk.shapes_of(inst, m, sol)
    return best, best + more


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sets", nargs="+")
    ap.add_argument("--time", type=int, default=110)
    ap.add_argument("--keep", type=float, default=0.02)
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sep = sb.separation()
    for name in a.sets:
        inst = load_instance(os.path.join("dataset", "train", f"{name}.json"))
        trace = []
        _, n = solve(inst, a.time, trace=trace)
        best, mixed = states_from(inst, trace, a.keep)
        goal = n + 1
        lu_a = bk.Lineups(best, inst.L, sep)
        lu_b = bk.Lineups(mixed, inst.L, sep)
        over_a, _ = lu_a.plan(goal)
        over_b, seq_b = lu_b.plan(goal)
        n_b, _ = lu_b.best()
        t = time.time()
        sol_b = lu_b.assemble(inst, seq_b)
        sol_c, before, after = compact(inst, sol_b)
        dt = time.time() - t
        over_c = after - inst.L
        line = (f"{name}: n={n} (mixed line-up {n_b}), {len(trace)} blocks; {goal} sets overshoot: "
                f"a {over_a:.1f} mm, b {over_b:.1f} mm, c {over_c:.1f} mm (compaction {before - after:.1f} mm, {dt:.1f} s)")
        if over_c <= 0:
            res = check(inst, sol_c)
            line += f"; checker {res['valid']} n={res['n']}"
        print(line, flush=True)


if __name__ == "__main__":
    main()
