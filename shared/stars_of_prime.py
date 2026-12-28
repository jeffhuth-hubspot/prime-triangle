#!/usr/bin/env python3
"""
Stars of Prime Finder

Finds "Stars of Prime" patterns in the Prime Triangle - hexagonal arrangements
where 6 composite tiles form the center and 6 prime/semiprime points surround them.

A star is the hexagon of 6 triangles meeting at one lattice vertex, plus the 6
triangles across its outer edges. Geometrically P1 must be an UP-pointing triangle
(odd position in its row); on a down-pointing triangle the same formulas do not
describe a hexagon. A star is identified by its top point (P1). The 6 points are:
    S = ceil(sqrt(P1))
    P1 = top point
    P2 = P1 + 2S - 2
    P3 = P1 + 2S + 2
    P4 = P1 + 4S
    P5 = P1 + 4S + 4
    P6 = P1 + 6S + 6

Stars are categorized as:
    - Pure Prime: All 6 points are prime
    - Pure Semiprime: All 6 points are semiprime (mod 6 = 1 or 5)
    - Mixed: Points are a mix of primes and semiprimes (no composites)
    - Partial: Some points are composite

Usage:
    python stars_of_prime.py 100                    # Search up to row 100
    python stars_of_prime.py 500 --pure-only        # Only show pure prime/semiprime stars
    python stars_of_prime.py 1000 --csv output.csv  # Export to CSV

Fast sieve mode (pure-prime stars in ANY row, not just the expected ones):
    python stars_of_prime.py --first 70             # First 70 pure-prime stars
    python stars_of_prime.py --first 70 --residues  # ...plus residue analysis
"""

import argparse
import csv
import math
import os
from collections import Counter
from typing import List, Tuple, Optional
import numpy as np
from sympy import isprime, factorint


def get_number_type(n: int) -> str:
    """Classify a number as Prime, Semiprime*, Semiprime, or Composite."""
    if n < 2:
        return "Composite"
    if isprime(n):
        return "Prime"
    factors = factorint(n)
    total_prime_factors = sum(factors.values())
    if total_prime_factors == 2:
        if n % 6 in (1, 5):
            return "Semiprime*"
        return "Semiprime"
    return "Composite"


def get_row_for_number(n: int) -> int:
    """Get the row number for a given integer in the prime triangle."""
    return math.ceil(math.sqrt(n))


def get_position_in_row(n: int) -> int:
    """Get the position (1-indexed) within a row for a given integer."""
    row = get_row_for_number(n)
    row_start = (row - 1) ** 2 + 1
    return n - row_start + 1


def calculate_star_points(p1: int) -> Tuple[int, int, int, int, int, int]:
    """Calculate all 6 points of a star given the top point P1."""
    s = math.ceil(math.sqrt(p1))
    p2 = p1 + 2 * s - 2
    p3 = p1 + 2 * s + 2
    p4 = p1 + 4 * s
    p5 = p1 + 4 * s + 4
    p6 = p1 + 6 * s + 6
    return (p1, p2, p3, p4, p5, p6)


def analyze_star(p1: int) -> dict:
    """Analyze a star and return its metadata."""
    points = calculate_star_points(p1)
    types = [get_number_type(p) for p in points]

    prime_count = sum(1 for t in types if t == "Prime")
    semi_count = sum(1 for t in types if t in ("Semiprime*", "Semiprime"))
    semi_star_count = sum(1 for t in types if t == "Semiprime*")
    comp_count = sum(1 for t in types if t == "Composite")

    if prime_count == 6:
        category = "Pure Prime"
    elif semi_count == 6:
        category = "Pure Semiprime"
    elif comp_count == 0:
        category = "Mixed"
    else:
        category = "Partial"

    row = get_row_for_number(p1)
    position = get_position_in_row(p1)

    return {
        "p1": points[0],
        "p2": points[1],
        "p3": points[2],
        "p4": points[3],
        "p5": points[4],
        "p6": points[5],
        "t1": types[0],
        "t2": types[1],
        "t3": types[2],
        "t4": types[3],
        "t5": types[4],
        "t6": types[5],
        "row": row,
        "position": position,
        "primes": prime_count,
        "semiprimes": semi_count,
        "semi_stars": semi_star_count,
        "composites": comp_count,
        "category": category,
    }


def is_valid_star_position(p1: int, max_n: int) -> bool:
    """Check if P1 can form a valid star: up-pointing (odd position) and in bounds."""
    if get_position_in_row(p1) % 2 == 0:
        return False
    points = calculate_star_points(p1)
    return all(1 <= p <= max_n for p in points)


def find_stars_in_expected_positions(num_rows: int) -> List[dict]:
    """
    Find stars at the positions allowed by the mod 6 rules.

    Stars occur only in rows 6k+5 (11, 17, 23, ...) at positions 6j+1
    (1, 7, 13, ...). P1 must be an up-pointing triangle (odd position), which is
    what makes the 6 center tiles a true hexagon around a vertex.
    """
    max_n = num_rows**2
    stars = []

    row = 11
    while row <= num_rows:
        row_start = (row - 1) ** 2 + 1
        row_end = row**2
        position = 1
        while True:
            p1 = row_start + position - 1
            if p1 > row_end:
                break
            if is_valid_star_position(p1, max_n):
                stars.append(analyze_star(p1))
            position += 6
        row += 6

    return stars


def find_all_stars(num_rows: int, min_quality: int = 0) -> List[dict]:
    """
    Find all potential stars by scanning all positions.

    Args:
        num_rows: Maximum row number to search
        min_quality: Minimum number of prime+semiprime points (0-6)
    """
    max_n = num_rows**2
    stars = []

    for p1 in range(2, max_n + 1):
        if not is_valid_star_position(p1, max_n):
            continue

        star = analyze_star(p1)
        quality = star["primes"] + star["semiprimes"]

        if quality >= min_quality:
            stars.append(star)

    return stars


def _sieve(n: int) -> np.ndarray:
    """Boolean prime sieve for 0..n."""
    s = np.ones(n + 1, dtype=bool)
    s[:2] = False
    s[4::2] = False
    for i in range(3, math.isqrt(n) + 1, 2):
        if s[i]:
            s[i * i :: 2 * i] = False
    return s


def _stars_in_segment(lo: int, hi: int) -> List[Tuple[int, int, int]]:
    """Pure-prime stars with lo <= P1 <= hi (segmented sieve, low memory)."""
    margin = 6 * math.isqrt(hi) + 20
    top = hi + margin
    seg = np.ones(top - lo + 1, dtype=bool)
    for q in np.nonzero(_sieve(math.isqrt(top) + 1))[0]:
        q = int(q)
        start = max(q * q, ((lo + q - 1) // q) * q)
        seg[start - lo :: q] = False
    for small in range(lo, min(2, top + 1)):  # 0 and 1 are not prime
        seg[small - lo] = False

    p1 = np.nonzero(seg[: hi - lo + 1])[0].astype(np.int64) + lo
    p1 = p1[p1 > 2]
    s = np.ceil(np.sqrt(p1.astype(np.float64))).astype(np.int64)
    s = np.where((s - 1) ** 2 >= p1, s - 1, s)  # fix float rounding
    s = np.where(s * s < p1, s + 1, s)
    ok = np.ones(len(p1), dtype=bool)
    for off in (2 * s - 2, 2 * s + 2, 4 * s, 4 * s + 4, 6 * s + 6):
        ok &= seg[p1 + off - lo]
    p1, s = p1[ok], s[ok]
    pos = p1 - (s - 1) ** 2
    odd = pos % 2 == 1  # P1 must be an up-pointing triangle
    return [(int(a), int(b), int(c)) for a, b, c in zip(p1[odd], s[odd], pos[odd])]


SEGMENT_SIZE = 20_000_000


def sieve_pure_prime_stars(max_p1: int) -> List[Tuple[int, int, int]]:
    """
    Find every pure-prime star whose top point P1 <= max_p1, in ANY row.

    Returns a list of (p1, row, position). Segmented numpy sieve: ~10^9
    integers (rows up to ~30,000) take about a minute.
    """
    found: List[Tuple[int, int, int]] = []
    lo = 0
    while lo <= max_p1:
        hi = min(lo + SEGMENT_SIZE - 1, max_p1)
        found.extend(_stars_in_segment(lo, hi))
        lo = hi + 1
    return found


def first_pure_prime_stars(count: int) -> List[Tuple[int, int, int]]:
    """Return the first `count` pure-prime stars, sieving segment by segment."""
    found: List[Tuple[int, int, int]] = []
    lo = 0
    while len(found) < count:
        hi = lo + SEGMENT_SIZE - 1
        found.extend(_stars_in_segment(lo, hi))
        lo = hi + 1
    return found[:count]


DEFAULT_OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.txt")


def calculate_center_tiles(p1: int) -> Tuple[int, int, int, int, int, int]:
    """The 6 center (hexagon) tiles of a star: 3 in row S+1, then 3 in row S+2."""
    s = math.ceil(math.sqrt(p1))
    return (
        p1 + 2 * s - 1,
        p1 + 2 * s,
        p1 + 2 * s + 1,
        p1 + 4 * s + 1,
        p1 + 4 * s + 2,
        p1 + 4 * s + 3,
    )


def prime_factors(n: int) -> List[int]:
    """Distinct prime factors of n, ascending."""
    return sorted(factorint(n))


def write_stars_file(stars: List[Tuple[int, int, int]], filename: str) -> None:
    """Write pure-prime stars (any row) to a tab-separated text file."""
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"# First {len(stars)} pure-prime stars of prime (all 6 points prime)\n")
        f.write("# Columns (tab-separated):\n")
        f.write("#   n         star number, in order of P1\n")
        f.write("#   P1        top point of the star (a prime)\n")
        f.write("#   row       row of the triangle containing P1 (S = ceil(sqrt(P1)))\n")
        f.write("#   pos       1-indexed position of P1 within its row\n")
        f.write("#   class     (row mod 6, pos mod 6): always (5,1)\n")
        f.write("#   points    6 prime points: P1, P1+2S-2, P1+2S+2, P1+4S, P1+4S+4, P1+6S+6\n")
        f.write("#   center    6 hexagon tiles as [value,[distinct prime factors]]:\n")
        f.write("#             3 tiles in row S+1 then 3 in row S+2, left to right\n")
        f.write("#   pos5      hexagon positions (1-3 top row, 4-6 bottom row) whose tile has factor 5\n")
        f.write("#   pos7      hexagon positions whose tile has factor 7 (empty list = none)\n")
        for i, (p1, row, pos) in enumerate(stars, 1):
            pts = calculate_star_points(p1)
            center = calculate_center_tiles(p1)
            cf = [[c, prime_factors(c)] for c in center]
            f.write(
                f"{i}\t{p1}\t{row}\t{pos}\t({row % 6},{pos % 6})\t"
                + str(list(pts)).replace(" ", "")
                + "\t"
                + str(cf).replace(" ", "")
                + "\t"
                + str([i for i, (_, fs) in enumerate(cf, 1) if 5 in fs]).replace(" ", "")
                + "\t"
                + str([i for i, (_, fs) in enumerate(cf, 1) if 7 in fs]).replace(" ", "")
                + "\n"
            )
    print(f"Wrote {len(stars)} stars to {filename}")


def print_residue_analysis(stars: List[Tuple[int, int, int]]) -> None:
    """Show which (row, position) residue classes pure-prime stars fall in."""
    print("Residue classes of found stars:")
    for m in (6, 30):
        c = Counter((r % m, pos % m) for _, r, pos in stars)
        print(f"  (row mod {m}, position mod {m}) -> count")
        for k, v in sorted(c.items()):
            print(f"    {k}: {v}")
    print(f"  P1 mod 6: {dict(Counter(p % 6 for p, _, _ in stars))}")
    print(f"  row mod 3: {dict(Counter(r % 3 for _, r, _ in stars))}")


def print_star(star: dict, show_details: bool = True) -> None:
    """Print a single star's information."""
    cat_markers = {
        "Pure Prime": "⭐",
        "Pure Semiprime": "✦",
        "Mixed": "◆",
        "Partial": "○",
    }
    marker = cat_markers.get(star["category"], "")

    print(
        f"{marker} Star at P1={star['p1']} (Row {star['row']}, Pos {star['position']})"
    )

    if show_details:
        points = [star[f"p{i}"] for i in range(1, 7)]
        types = [star[f"t{i}"] for i in range(1, 7)]

        print(f"   Points: {points}")
        print(f"   Types:  {types}")
        print(
            f"   Summary: {star['primes']}P + {star['semiprimes']}S + {star['composites']}C = {star['category']}"
        )
        print()


def print_summary(stars: List[dict]) -> None:
    """Print summary statistics."""
    if not stars:
        print("No stars found.")
        return

    pure_prime = [s for s in stars if s["category"] == "Pure Prime"]
    pure_semi = [s for s in stars if s["category"] == "Pure Semiprime"]
    mixed = [s for s in stars if s["category"] == "Mixed"]
    partial = [s for s in stars if s["category"] == "Partial"]

    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total stars found: {len(stars)}")
    print(f"  ⭐ Pure Prime:     {len(pure_prime)}")
    print(f"  ✦  Pure Semiprime: {len(pure_semi)}")
    print(f"  ◆  Mixed:          {len(mixed)}")
    print(f"  ○  Partial:        {len(partial)}")

    if pure_prime:
        print(f"\nPure Prime stars at: {[s['p1'] for s in pure_prime]}")

    if pure_semi:
        print(f"\nPure Semiprime stars at: {[s['p1'] for s in pure_semi[:20]]}")
        if len(pure_semi) > 20:
            print(f"   ... and {len(pure_semi) - 20} more")


def export_csv(stars: List[dict], filename: str) -> None:
    """Export stars to CSV file."""
    if not stars:
        print("No stars to export.")
        return

    fieldnames = [
        "p1",
        "row",
        "position",
        "category",
        "primes",
        "semiprimes",
        "composites",
        "p2",
        "p3",
        "p4",
        "p5",
        "p6",
        "t1",
        "t2",
        "t3",
        "t4",
        "t5",
        "t6",
    ]

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for star in stars:
            row = {k: star.get(k, "") for k in fieldnames}
            writer.writerow(row)

    print(f"Exported {len(stars)} stars to {filename}")


def main():
    parser = argparse.ArgumentParser(
        description="Find Stars of Prime patterns in the Prime Triangle"
    )
    parser.add_argument(
        "rows",
        type=int,
        nargs="?",
        help="Number of rows to search (max integer = rows²)",
    )
    parser.add_argument(
        "--first",
        type=int,
        metavar="N",
        help="Sieve mode: find the first N pure-prime stars in any row",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_OUTPUT,
        help="With --first: output file (default: output.txt next to this script)",
    )
    parser.add_argument(
        "--residues",
        action="store_true",
        help="With --first: print residue-class analysis",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Scan all (odd) positions (slower; includes stars outside the mod 6 class)",
    )
    parser.add_argument(
        "--pure-only",
        action="store_true",
        help="Only show Pure Prime and Pure Semiprime stars",
    )
    parser.add_argument(
        "--mixed",
        action="store_true",
        help="Show Mixed stars (no composites) in addition to pure",
    )
    parser.add_argument(
        "--min-quality",
        type=int,
        default=5,
        help="Minimum prime+semiprime points (default: 5)",
    )
    parser.add_argument(
        "-o",
        "--csv",
        type=str,
        help="Export results to CSV file",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Only show summary, not individual stars",
    )

    args = parser.parse_args()

    if args.first:
        stars = first_pure_prime_stars(args.first)
        print(f"First {len(stars)} pure-prime stars (any row):")
        print(f"{'#':>3} {'P1':>12} {'row':>6} {'pos':>6}  row%6 pos%6")
        for i, (p, r, pos) in enumerate(stars, 1):
            print(f"{i:>3} {p:>12} {r:>6} {pos:>6}  {r % 6:>5} {pos % 6:>5}")
        if args.residues:
            print()
            print_residue_analysis(stars)
        write_stars_file(stars, args.output)
        return

    if args.rows is None:
        parser.error("rows is required unless --first is given")

    print(
        f"Searching for Stars of Prime up to row {args.rows} ({args.rows**2} integers)..."
    )
    print()

    if args.all:
        stars = find_all_stars(args.rows, min_quality=args.min_quality)
    else:
        stars = find_stars_in_expected_positions(args.rows)

    if args.pure_only:
        stars = [s for s in stars if s["category"] in ("Pure Prime", "Pure Semiprime")]
    elif args.mixed:
        stars = [
            s
            for s in stars
            if s["category"] in ("Pure Prime", "Pure Semiprime", "Mixed")
        ]

    stars.sort(key=lambda s: s["p1"])

    if not args.quiet:
        for star in stars:
            print_star(star, show_details=True)

    print_summary(stars)

    if args.csv:
        export_csv(stars, args.csv)


if __name__ == "__main__":
    main()
