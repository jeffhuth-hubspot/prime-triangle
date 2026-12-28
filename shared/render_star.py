#!/usr/bin/env python3
"""
Render the neighbourhood of a star of prime as an SVG, in the Prime Triangle style.

Row r holds the integers (r-1)^2+1 .. r^2.  Odd positions are up-pointing
triangles, even positions are down-pointing.  Colours:
    red   = prime                      blue  = semiprime, 1 or 5 (mod 6)
    green = everything else (composite or other semiprime)

Usage:
    python render_star.py 281                        # prints SVG to stdout
    python render_star.py 27611 -o images/star_02_27611.svg
    python render_star.py 281 --size 100
"""

import argparse
import math
from typing import List

from stars_of_prime import calculate_star_points, get_number_type

COLORS = {"Prime": "#cf2b4a", "Semiprime*": "#a8d6ee"}
GREEN = "#428c30"
STROKE = "#2f3b2a"
SQRT3_2 = math.sqrt(3) / 2


def _row_pos(n: int):
    row = math.ceil(math.sqrt(n))
    return row, n - (row - 1) ** 2


def _center_x(pos: int, row: int, size: float) -> float:
    """Horizontal centre of the triangle at (row, pos); the triangle's row is centred on x=0."""
    return (pos - 1) * size / 2 - (row - 1) * size / 2


def star_svg(p1: int, size: float = 90.0, margin: float = 1.15) -> str:
    """SVG showing rows S..S+3 around the star whose top point is p1."""
    h = size * SQRT3_2
    s, _ = _row_pos(p1)
    points = calculate_star_points(p1)
    xs = [_center_x(_row_pos(p)[1], _row_pos(p)[0], size) for p in points]
    x_lo, x_hi = min(xs) - margin * size, max(xs) + margin * size
    y_lo, y_hi = (s - 1) * h, (s + 3) * h

    polys: List[str] = []
    labels: List[str] = []
    for row in range(s, s + 4):
        for pos in range(1, 2 * row):
            cx = _center_x(pos, row, size)
            if not x_lo <= cx <= x_hi:
                continue
            n = (row - 1) ** 2 + pos
            top, bot = (row - 1) * h, row * h
            if pos % 2 == 1:  # up-pointing: apex at top
                pts = [(cx, top), (cx - size / 2, bot), (cx + size / 2, bot)]
                ty = top + 2 * h / 3
            else:  # down-pointing: flat edge at top
                pts = [(cx - size / 2, top), (cx + size / 2, top), (cx, bot)]
                ty = top + h / 3
            color = COLORS.get(get_number_type(n), GREEN)
            coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            polys.append(f'<polygon points="{coords}" fill="{color}" stroke="{STROKE}" stroke-width="1.5"/>')
            fs = size * (0.24 if len(str(n)) <= 3 else 0.2 if len(str(n)) <= 5 else 0.16)
            labels.append(
                f'<text x="{cx:.1f}" y="{ty:.1f}" font-size="{fs:.1f}" font-weight="bold" '
                f'text-anchor="middle" dominant-baseline="middle">{n}</text>'
            )

    w, hh = x_hi - x_lo, y_hi - y_lo
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x_lo:.1f} {y_lo:.1f} {w:.1f} {hh:.1f}" '
        f'width="{w:.0f}" height="{hh:.0f}" font-family="Helvetica, Arial, sans-serif">\n'
        + "\n".join(polys + labels)
        + "\n</svg>\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Render a star of prime as SVG")
    ap.add_argument("p1", type=int, help="top point P1 of the star")
    ap.add_argument("-o", "--output", help="output .svg file (default: stdout)")
    ap.add_argument("--size", type=float, default=90.0, help="triangle side length in px")
    args = ap.parse_args()
    svg = star_svg(args.p1, args.size)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"wrote {args.output}")
    else:
        print(svg)


if __name__ == "__main__":
    main()
