#!/usr/bin/env python3
"""
Stars of Prime Finder

Finds "Stars of Prime" patterns in the Prime Triangle - hexagonal arrangements
where 6 composite tiles form the center and 6 prime/semiprime points surround them.

A star is identified by its top point (P1). The 6 points are calculated as:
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
"""

import argparse
import csv
import math
from typing import List, Tuple, Optional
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
    """Check if P1 can form a valid star within bounds."""
    points = calculate_star_points(p1)
    return all(1 <= p <= max_n for p in points)


def find_stars_in_expected_positions(num_rows: int) -> List[dict]:
    """
    Find stars at the expected positions based on observed patterns.

    Stars typically occur where:
    - Top point row ends with squares: 121, 289, 529... (11², 17², 23²...)
    - These are (6k+5)² for k = 1, 2, 3, ...
    - Top point positions are: 7, 13, 19, 25, 31... (6k+1 for k = 1, 2, 3, ...)
    """
    max_n = num_rows**2
    stars = []

    k = 1
    while True:
        row = 6 * k + 5  # 11, 17, 23, 29, ...
        if row > num_rows:
            break

        row_start = (row - 1) ** 2 + 1
        row_end = row**2

        pos = 1
        while True:
            position = 6 * pos + 1  # 7, 13, 19, 25, ...
            p1 = row_start + position - 1

            if p1 > row_end:
                break

            if is_valid_star_position(p1, max_n):
                star = analyze_star(p1)
                stars.append(star)

            pos += 1

        k += 1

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
        help="Number of rows to search (max integer = rows²)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Scan all positions (slower, finds more stars)",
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
