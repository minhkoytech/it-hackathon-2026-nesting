"""Draws a solver layout as the faint marker behind the web demo's header (web/static/marker.svg).

    python scripts/hero_marker.py out/smoke_v10.json

The outlines are simplified by 3 mm (invisible at header size) and rounded to whole mm to keep the file small;
pieces take one of three sage fills by set, so neighbouring sets read apart.
"""
import json
import sys

from shapely.geometry import Polygon

FILLS = ["#dde2dc", "#c9d2c6", "#b7c2b4"]


def main(src, dst="web/static/marker.svg", L=6000, W=1500, tol=3.0):
    placements = json.load(open(src, encoding="utf-8"))["placements"]
    groups = {f: [] for f in FILLS}
    for p in placements:
        if "vertices" in p:
            poly = Polygon(p["vertices"]).simplify(tol, preserve_topology=True)
            pts = [(round(x), round(W - y)) for x, y in poly.exterior.coords[:-1]]     # y up in the problem, down in SVG
            d = "M" + "L".join(f"{x} {y}" for x, y in pts) + "Z"
        else:
            (x, y), r = p["center"], p.get("radius", 10)
            d = f"M{round(x - r)} {round(W - y)}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"
        groups[FILLS[p["set_id"] % len(FILLS)]].append(d)
    body = "".join(f'<path fill="{f}" d="{"".join(ds)}"/>' for f, ds in groups.items() if ds)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {L} {W}" preserveAspectRatio="xMidYMid slice">'
           f'<g stroke="#7f8b80" stroke-width="4" stroke-linejoin="round">{body}</g></svg>\n')
    open(dst, "w", encoding="utf-8").write(svg)
    print(f"{dst}: {len(placements)} pieces, {len(svg) // 1024} KB")


if __name__ == "__main__":
    main(*sys.argv[1:2])
