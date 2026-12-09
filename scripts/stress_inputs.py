"""Writes unusual but legal inputs (within the limits of the problem statement) to test the solver's robustness.

The test sets of the final "use other outlines or other value ranges" than the 1000 training sets, and a test that
crashes, is invalid or runs over 2 minutes scores the whole fabric as waste. Limits from the statement: up to 30
piece types and 40 pieces per set, 3-256 vertices per polygon, circles with an integer radius >= 1.

Usage: python scripts/stress_inputs.py [--out out/stress/inputs]
"""
import argparse
import json
import math
import os
import random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def star(rng, k, r, shift=True, wobble=0.4):
    """Simple polygon with k vertices: strictly increasing angles around the origin, counter-clockwise."""
    angles = sorted(rng.uniform(0, 2 * math.pi) for _ in range(k))
    for i in range(1, k):                       # keep angles strictly increasing
        angles[i] = max(angles[i], angles[i - 1] + 1e-4)
    radii = [r * (1 - wobble * rng.random()) for _ in angles]     # one radius per vertex: stays on its ray
    pts = [(q * math.cos(a), q * math.sin(a)) for q, a in zip(radii, angles)]
    if shift:
        mx, my = min(p[0] for p in pts), min(p[1] for p in pts)
        pts = [(x - mx, y - my) for x, y in pts]
    return [[round(x, 6), round(y, 6)] for x, y in pts]


def rect(w, h):
    return [[0, 0], [w, 0], [w, h], [0, h]]


def poly(pid, q, v):
    return {"id": pid, "quantity": q, "vertices": v}


def circle(pid, q, r):
    return {"id": pid, "quantity": q, "radius": r}


def train(name):
    with open(os.path.join(ROOT, "dataset", "train", name + ".json"), encoding="utf-8") as f:
        return json.load(f)["pieces"]


def scaled(pieces, k):
    """The same outlines k times bigger: training shapes in another size range."""
    return [poly(p["id"], p["quantity"], [[round(x * k, 6), round(y * k, 6)] for x, y in p["vertices"]])
            for p in pieces]


def cases(rng):
    pants = train("set_000000")
    yield "statement_example", [poly("R1", 2, rect(60, 80)), circle("C1", 1, 50)]
    yield "scale040_000250", scaled(train("set_000250"), 0.4)
    yield "scale060_000000", scaled(train("set_000000"), 0.6)
    yield "scale050_000150", scaled(train("set_000150"), 0.5)
    yield "scale150_000300", scaled(train("set_000300"), 1.5)
    yield "scale250_000700", scaled(train("set_000700"), 2.5)
    yield "scale400_000000", scaled(pants, 4.0)
    yield "circles", [circle("C1", 2, 30), circle("C2", 2, 60), circle("C3", 1, 90), circle("C4", 1, 150)]
    yield "pants_circles", pants + [circle("C1", 2, 40), circle("C2", 1, 80)]
    yield "v256_negative", [poly(f"S{i}", 1, star(rng, 256, rng.uniform(60, 160), shift=False)) for i in range(8)]
    yield "max40_types30", [poly(f"P{i}", 2 if i < 10 else 1, star(rng, rng.randint(5, 30), rng.uniform(30, 150)))
                            for i in range(30)]
    yield "huge_one_set", [poly("BIG", 1, rect(5000, 1400)), poly("SQ", 1, rect(50, 50))]
    yield "too_large", [poly("LONG", 1, rect(6300, 20)), poly("SQ", 1, rect(10, 10))]
    yield "small_set_7500", [poly("SQ", 1, rect(40, 40)), poly("TRI", 1, [[0, 0], [40, 0], [0, 40]])]
    yield "one_circle_7000", [circle("C", 1, 20)]
    yield "thin_slivers", [poly("S1", 2, rect(1000, 3)), poly("S2", 1, rect(3000, 5)),
                           poly("A", 1, star(rng, 12, 120)), poly("B", 2, star(rng, 8, 80))]
    yield "collinear", [poly("R", 1, [[0, 0], [150, 0], [300, 0], [300, 100], [300, 200], [150, 200], [0, 200],
                                      [0, 100]]),
                        poly("L", 2, [[0, 0], [100, 0], [200, 0], [200, 100], [100, 100], [100, 200], [50, 200],
                                      [0, 200]]),
                        poly("T", 1, [[0, 0], [60, 0], [120, 0], [0, 90]])]
    yield "big_pieces", [poly(f"B{i}", 1, star(rng, rng.randint(20, 60), rng.uniform(500, 690), wobble=0.25))
                         for i in range(3)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "stress", "inputs"))
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rng = random.Random(a.seed)
    for name, pieces in cases(rng):
        with open(os.path.join(a.out, name + ".json"), "w", encoding="utf-8") as f:
            json.dump({"L": 6000, "W": 1500, "pieces": pieces}, f)
        print(name, len(pieces), "loại,", sum(p["quantity"] for p in pieces), "mảnh/bộ")


if __name__ == "__main__":
    main()
