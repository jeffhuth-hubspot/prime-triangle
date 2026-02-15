#!/usr/bin/env python3
"""
Generate quadratic sequences from the Prime Triangle and classify each result.

Four sequence types are supported:

  VERTICAL (columns parallel to edges):
  - Right:  (base + n)² - n       → columns on right edge (e.g., base=41)
  - Left:   (base + n)² + (n+1)   → columns on left edge (e.g., base=110)

  DIAGONAL (sequences cutting across the triangle):
  - Diagonal Right: (base + n)² - (2 + 3n)  → diagonals from right (e.g., base=15)
  - Diagonal Left:  (base + n)² + (1 + 3n)  → diagonals from left (e.g., base=36)

Usage:
    python quadratic_sequence.py 41 100                      # Vertical right (default)
    python quadratic_sequence.py 110 100 --vertical-left     # Vertical left
    python quadratic_sequence.py 15 100 --diagonal-right     # Diagonal right
    python quadratic_sequence.py 36 100 --diagonal-left      # Diagonal left
    python quadratic_sequence.py 41 1000 -o output.csv       # Export to CSV
"""

import argparse
import csv
import sys
from sympy import isprime, factorint


def get_number_type(n: int) -> tuple[str, int, str]:
    """
    Classify a number and return (type, num_prime_factors, factorization_str).

    Types:
    - "Prime": n is prime
    - "Semiprime*": n is semiprime (2 prime factors) AND n mod 6 = 1 or 5
    - "Semiprime": n is semiprime but n mod 6 != 1 and != 5
    - "Composite": n has more than 2 prime factors
    """
    if n <= 1:
        return ("Neither", 0, str(n))

    if isprime(n):
        return ("Prime", 1, str(n))

    factors = factorint(n)
    num_prime_factors = sum(factors.values())

    factor_parts = []
    for prime, exp in sorted(factors.items()):
        if exp == 1:
            factor_parts.append(str(prime))
        else:
            factor_parts.append(f"{prime}^{exp}")
    factorization = " × ".join(factor_parts)

    if num_prime_factors == 2:
        mod_6 = n % 6
        if mod_6 in (1, 5):
            return ("Semiprime*", num_prime_factors, factorization)
        else:
            return ("Semiprime", num_prime_factors, factorization)
    else:
        return ("Composite", num_prime_factors, factorization)


def generate_sequence(base: int, num_terms: int, side: str = "right") -> list[dict]:
    """
    Generate the quadratic sequence.

    Sequence types:
    - "right":          (base + n)² - n         Vertical right
    - "left":           (base + n)² + (n + 1)   Vertical left
    - "diagonal_right": (base + n)² - (2 + 3n)  Diagonal right
    - "diagonal_left":  (base + n)² + (1 + 3n)  Diagonal left
    """
    results = []

    for n in range(num_terms):
        if side == "right":
            value = (base + n) ** 2 - n
            formula = f"({base}+{n})²-{n}" if n > 0 else f"{base}²"
        elif side == "left":
            offset = n + 1
            value = (base + n) ** 2 + offset
            formula = f"({base}+{n})²+{offset}" if n > 0 else f"{base}²+1"
        elif side == "diagonal_right":
            offset = 2 + 3 * n
            value = (base + n) ** 2 - offset
            formula = f"({base}+{n})²-{offset}" if n > 0 else f"{base}²-2"
        elif side == "diagonal_left":
            offset = 1 + 3 * n
            value = (base + n) ** 2 + offset
            formula = f"({base}+{n})²+{offset}" if n > 0 else f"{base}²+1"
        else:
            raise ValueError(f"Unknown side: {side}")

        number_type, num_factors, factorization = get_number_type(value)

        results.append(
            {
                "n": n,
                "formula": formula,
                "value": value,
                "mod_6": value % 6,
                "type": number_type,
                "num_prime_factors": num_factors,
                "factorization": factorization,
            }
        )

    return results


def print_results(results: list[dict], base: int, side: str):
    """Print results to console in a formatted table."""
    formulas = {
        "right": (f"({base} + n)² - n", "Vertical Right (columns on right edge)"),
        "left": (f"({base} + n)² + (n+1)", "Vertical Left (columns on left edge)"),
        "diagonal_right": (
            f"({base} + n)² - (2+3n)",
            "Diagonal Right (diagonals from right)",
        ),
        "diagonal_left": (
            f"({base} + n)² + (1+3n)",
            "Diagonal Left (diagonals from left)",
        ),
    }
    formula_desc, side_desc = formulas.get(side, (f"({base} + n)² - ?", "Unknown"))

    print(f"\nQuadratic Sequence: {formula_desc}")
    print(f"{side_desc}")
    print("=" * 80)
    print(f"{'n':>4} | {'Value':>10} | {'mod 6':>5} | {'Type':<12} | Factorization")
    print("-" * 80)

    type_counts = {
        "Prime": 0,
        "Semiprime*": 0,
        "Semiprime": 0,
        "Composite": 0,
        "Neither": 0,
    }

    for r in results:
        print(
            f"{r['n']:>4} | {r['value']:>10} | {r['mod_6']:>5} | {r['type']:<12} | {r['factorization']}"
        )
        type_counts[r["type"]] = type_counts.get(r["type"], 0) + 1

    print("=" * 80)
    total = len(results)
    prime_pct = 100 * type_counts["Prime"] / total
    semi_pct = 100 * type_counts["Semiprime*"] / total
    good_pct = prime_pct + semi_pct

    print(f"\nSummary ({total} terms):")
    print(f"  Primes:                    {type_counts['Prime']:>4} ({prime_pct:.1f}%)")
    print(
        f"  Semiprimes (mod 6=1 or 5): {type_counts['Semiprime*']:>4} ({semi_pct:.1f}%)"
    )
    print(f"  Semiprimes (other):        {type_counts['Semiprime']:>4}")
    print(f"  Composites:                {type_counts['Composite']:>4}")
    print(
        f"  Prime + Semiprime*:        {type_counts['Prime'] + type_counts['Semiprime*']:>4} ({good_pct:.1f}%)"
    )


def export_csv(results: list[dict], filename: str):
    """Export results to a CSV file."""
    with open(filename, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "n",
            "formula",
            "value",
            "mod_6",
            "type",
            "num_prime_factors",
            "factorization",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    print(f"Exported {len(results)} terms to {filename}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate quadratic sequences from Prime Triangle columns",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Sequence Types:
  Vertical Right (default): (base+n)² - n       → columns on right edge
  Vertical Left:            (base+n)² + (n+1)   → columns on left edge
  Diagonal Right:           (base+n)² - (2+3n)  → diagonals from right
  Diagonal Left:            (base+n)² + (1+3n)  → diagonals from left

Best Known Bases:
  Vertical Right:  41  (97.3% prime+semiprime)
  Vertical Left:   110 (94.0% prime+semiprime)
  Diagonal Right:  15  (97.4% prime+semiprime)
  Diagonal Left:   36  (94.7% prime+semiprime)

Examples:
  python quadratic_sequence.py 41 100                      # Vertical right (default)
  python quadratic_sequence.py 110 100 --vertical-left     # Vertical left
  python quadratic_sequence.py 15 100 --diagonal-right     # Diagonal right
  python quadratic_sequence.py 36 100 --diagonal-left      # Diagonal left
  python quadratic_sequence.py 41 1000 -o results.csv      # Export to CSV

Type Legend:
  Prime      - The number is prime
  Semiprime* - Has exactly 2 prime factors AND (n mod 6) = 1 or 5
  Semiprime  - Has exactly 2 prime factors but (n mod 6) != 1 and != 5
  Composite  - Has more than 2 prime factors
        """,
    )

    parser.add_argument(
        "base", type=int, help="Base value for the sequence (starting square root)"
    )

    parser.add_argument(
        "terms", type=int, help="Number of terms to generate (n = 0 to terms-1)"
    )

    parser.add_argument(
        "--vertical-left",
        "-vl",
        action="store_true",
        help="Vertical left: (base+n)² + (n+1)",
    )

    parser.add_argument(
        "--diagonal-right",
        "-dr",
        action="store_true",
        help="Diagonal right: (base+n)² - (2+3n)",
    )

    parser.add_argument(
        "--diagonal-left",
        "-dl",
        action="store_true",
        help="Diagonal left: (base+n)² + (1+3n)",
    )

    parser.add_argument(
        "--vertical-right",
        "-vr",
        action="store_true",
        help="Vertical right: (base+n)² - n (default)",
    )

    parser.add_argument(
        "-o", "--output", type=str, default=None, help="Output CSV filename (optional)"
    )

    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Suppress console output (only export to CSV)",
    )

    args = parser.parse_args()

    if args.terms < 1:
        print("Error: Number of terms must be at least 1", file=sys.stderr)
        sys.exit(1)

    # Determine sequence type
    if args.diagonal_right:
        side = "diagonal_right"
    elif args.diagonal_left:
        side = "diagonal_left"
    elif args.vertical_left:
        side = "left"
    else:
        side = "right"

    results = generate_sequence(args.base, args.terms, side)

    if not args.quiet:
        print_results(results, args.base, side)

    if args.output:
        export_csv(results, args.output)


if __name__ == "__main__":
    main()
