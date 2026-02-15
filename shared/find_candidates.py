#!/usr/bin/env python3
"""
Find good quadratic sequence candidates from the Prime Triangle.

Scans base values and checks if the first N terms are mostly prime or semiprime.
Reports candidates that pass the test, with optional tolerance for composites.

Four sequence types are supported:
  - Vertical Right:   (base+n)² - n       → columns on right edge (ODD bases work best)
  - Vertical Left:    (base+n)² + (n+1)   → columns on left edge (EVEN bases work best)
  - Diagonal Right:   (base+n)² - (2+3n)  → diagonals from right edge (ODD bases)
  - Diagonal Left:    (base+n)² + (1+3n)  → diagonals from left edge (EVEN bases)

Usage:
    python find_candidates.py 1 100                      # Scan vertical left/right (default)
    python find_candidates.py 1 500 -t 2 -n 18          # Allow 2 composites in 18 terms
    python find_candidates.py 1 500 --vertical-right    # Scan vertical right only
    python find_candidates.py 1 500 --vertical-left     # Scan vertical left only
    python find_candidates.py 1 500 --diagonal-right    # Scan diagonal right only
    python find_candidates.py 1 500 --diagonal-left     # Scan diagonal left only
    python find_candidates.py 1 500 --all               # Scan all four types
"""

import argparse
import sys
from sympy import isprime, factorint


def get_number_type(n: int) -> str:
    """Return 'Prime', 'Semiprime*', 'Semiprime', or 'Composite'."""
    if n <= 1:
        return "Neither"

    if isprime(n):
        return "Prime"

    factors = factorint(n)
    num_prime_factors = sum(factors.values())

    if num_prime_factors == 2:
        mod_6 = n % 6
        if mod_6 in (1, 5):
            return "Semiprime*"
        else:
            return "Semiprime"
    else:
        return "Composite"


def get_sequence_value(base: int, n: int, seq_type: str) -> int:
    """Calculate the value for a given sequence type."""
    if seq_type == "right":
        return (base + n) ** 2 - n
    elif seq_type == "left":
        return (base + n) ** 2 + (n + 1)
    elif seq_type == "diagonal_right":
        return (base + n) ** 2 - (2 + 3 * n)
    elif seq_type == "diagonal_left":
        return (base + n) ** 2 + (1 + 3 * n)
    else:
        raise ValueError(f"Unknown sequence type: {seq_type}")


def get_formula_str(base: int, seq_type: str) -> str:
    """Get the formula string for a sequence type."""
    if seq_type == "right":
        return f"({base}+n)²-n"
    elif seq_type == "left":
        return f"({base}+n)²+(n+1)"
    elif seq_type == "diagonal_right":
        return f"({base}+n)²-(2+3n)"
    elif seq_type == "diagonal_left":
        return f"({base}+n)²+(1+3n)"
    else:
        return f"({base}+n)²-?"


def check_sequence(base: int, side: str, num_terms: int, tolerance: int = 0) -> dict:
    """
    Check a sequence and return results.

    Returns dict with:
    - passed: bool (all terms are prime/semiprime within tolerance)
    - primes: count of primes
    - semiprimes: count of semiprimes (mod 6 = 1 or 5)
    - composites: count of composites (3+ factors)
    - composite_positions: list of n values where composites occur
    - first_composite: position of first composite (or None)
    """
    primes = 0
    semiprimes = 0
    composites = 0
    composite_positions = []

    for n in range(num_terms):
        value = get_sequence_value(base, n, side)

        number_type = get_number_type(value)

        if number_type == "Prime":
            primes += 1
        elif number_type in ("Semiprime*", "Semiprime"):
            semiprimes += 1
        else:  # Composite
            composites += 1
            composite_positions.append(n)

            # Early exit if exceeds tolerance
            if composites > tolerance:
                return {
                    "passed": False,
                    "primes": primes,
                    "semiprimes": semiprimes,
                    "composites": composites,
                    "composite_positions": composite_positions,
                    "first_composite": (
                        composite_positions[0] if composite_positions else None
                    ),
                    "checked": n + 1,
                }

    return {
        "passed": True,
        "primes": primes,
        "semiprimes": semiprimes,
        "composites": composites,
        "composite_positions": composite_positions,
        "first_composite": composite_positions[0] if composite_positions else None,
        "checked": num_terms,
    }


def scan_candidates(
    start: int,
    end: int,
    num_terms: int = 12,
    tolerance: int = 0,
    check_right: bool = True,
    check_left: bool = True,
    check_diagonal_right: bool = False,
    check_diagonal_left: bool = False,
) -> list:
    """Scan a range of bases and return candidates that pass."""
    candidates = []

    for base in range(start, end + 1):
        # Check right side (typically odd bases)
        if check_right:
            result = check_sequence(base, "right", num_terms, tolerance)
            if result["passed"]:
                candidates.append(
                    {
                        "base": base,
                        "side": "right",
                        "formula": get_formula_str(base, "right"),
                        **result,
                    }
                )

        # Check left side (typically even bases)
        if check_left:
            result = check_sequence(base, "left", num_terms, tolerance)
            if result["passed"]:
                candidates.append(
                    {
                        "base": base,
                        "side": "left",
                        "formula": get_formula_str(base, "left"),
                        **result,
                    }
                )

        # Check diagonal right side (typically odd bases)
        if check_diagonal_right:
            result = check_sequence(base, "diagonal_right", num_terms, tolerance)
            if result["passed"]:
                candidates.append(
                    {
                        "base": base,
                        "side": "diagonal_right",
                        "formula": get_formula_str(base, "diagonal_right"),
                        **result,
                    }
                )

        # Check diagonal left side (typically even bases)
        if check_diagonal_left:
            result = check_sequence(base, "diagonal_left", num_terms, tolerance)
            if result["passed"]:
                candidates.append(
                    {
                        "base": base,
                        "side": "diagonal_left",
                        "formula": get_formula_str(base, "diagonal_left"),
                        **result,
                    }
                )

    return candidates


def analyze_sequence_1000(base: int, seq_type: str) -> dict:
    """Analyze a sequence for 1000 terms and return statistics."""
    n_terms = 1000
    primes = 0
    semiprimes = 0
    composites = 0

    for n in range(n_terms):
        value = get_sequence_value(base, n, seq_type)
        number_type = get_number_type(value)

        if number_type == "Prime":
            primes += 1
        elif number_type == "Semiprime*":
            semiprimes += 1
        else:
            composites += 1

    return {
        "base": base,
        "formula": get_formula_str(base, seq_type),
        "primes": primes,
        "semiprimes": semiprimes,
        "composites": composites,
        "pct_prime": 100 * primes / n_terms,
        "pct_semi": 100 * semiprimes / n_terms,
        "pct_comp": 100 * composites / n_terms,
        "pct_good": 100 * (primes + semiprimes) / n_terms,
    }


def print_candidates(candidates: list, num_terms: int, tolerance: int):
    """Print candidates in a formatted table."""
    if not candidates:
        print("No candidates found.")
        return

    print(
        f"\nFound {len(candidates)} candidates (first {num_terms} terms, tolerance={tolerance}):"
    )
    print("=" * 95)
    print(
        f"{'Base':>5} | {'Side':<15} | {'Formula':<18} | {'Primes':>6} | {'Semi*':>6} | {'Comp':>5} | Composite at n="
    )
    print("-" * 95)

    for c in sorted(
        candidates, key=lambda x: (-x["primes"], x["composites"], x["base"])
    ):
        comp_str = (
            ",".join(map(str, c["composite_positions"]))
            if c["composite_positions"]
            else "-"
        )
        print(
            f"{c['base']:>5} | {c['side']:<15} | {c['formula']:<18} | {c['primes']:>6} | {c['semiprimes']:>6} | {c['composites']:>5} | {comp_str}"
        )

    print("=" * 95)

    # Summary by side type
    side_types = ["right", "left", "diagonal_right", "diagonal_left"]
    side_names = {
        "right": "Vertical Right",
        "left": "Vertical Left",
        "diagonal_right": "Diagonal Right",
        "diagonal_left": "Diagonal Left",
    }

    print("\nSummary by sequence type:")
    for side in side_types:
        count = sum(1 for c in candidates if c["side"] == side)
        if count > 0:
            odd = sum(1 for c in candidates if c["side"] == side and c["base"] % 2 == 1)
            even = sum(
                1 for c in candidates if c["side"] == side and c["base"] % 2 == 0
            )
            print(
                f"  {side_names[side]:<16}: {count:>3} candidates ({odd} odd, {even} even bases)"
            )


def main():
    parser = argparse.ArgumentParser(
        description="Find good quadratic sequence candidates from Prime Triangle",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Sequence Types:
  Vertical Right:   (base+n)² - n       → columns on right edge (ODD bases best)
  Vertical Left:    (base+n)² + (n+1)   → columns on left edge (EVEN bases best)
  Diagonal Right:   (base+n)² - (2+3n)  → diagonals from right edge (ODD bases)
  Diagonal Left:    (base+n)² + (1+3n)  → diagonals from left edge (EVEN bases)

Examples:
  python find_candidates.py 1 100                      # Vertical left/right (default)
  python find_candidates.py 1 500 -t 2 -n 18          # 18 terms, allow 2 composites
  python find_candidates.py 1 500 --vertical-right    # Vertical right only
  python find_candidates.py 1 500 --vertical-left     # Vertical left only
  python find_candidates.py 1 500 --diagonal-right    # Diagonal right only
  python find_candidates.py 1 500 --diagonal-left     # Diagonal left only
  python find_candidates.py 1 500 --all               # All four sequence types
        """,
    )

    parser.add_argument("start", type=int, help="Starting base value")

    parser.add_argument("end", type=int, help="Ending base value (inclusive)")

    parser.add_argument(
        "-n",
        "--terms",
        type=int,
        default=12,
        help="Number of terms to check (default: 12)",
    )

    parser.add_argument(
        "-t",
        "--tolerance",
        type=int,
        default=0,
        help="Number of composites allowed (default: 0 = strict)",
    )

    parser.add_argument(
        "--vertical-right",
        "-vr",
        action="store_true",
        help="Check vertical right: (base+n)²-n",
    )

    parser.add_argument(
        "--vertical-left",
        "-vl",
        action="store_true",
        help="Check vertical left: (base+n)²+(n+1)",
    )

    parser.add_argument(
        "--diagonal-right",
        "-dr",
        action="store_true",
        help="Check diagonal right: (base+n)²-(2+3n)",
    )

    parser.add_argument(
        "--diagonal-left",
        "-dl",
        action="store_true",
        help="Check diagonal left: (base+n)²+(1+3n)",
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Check all four sequence types",
    )

    args = parser.parse_args()

    if args.start < 1:
        print("Error: Start must be at least 1", file=sys.stderr)
        sys.exit(1)

    if args.end < args.start:
        print("Error: End must be >= start", file=sys.stderr)
        sys.exit(1)

    # Determine which sequence types to check
    any_specified = (
        args.vertical_right
        or args.vertical_left
        or args.diagonal_right
        or args.diagonal_left
        or args.all
    )

    if args.all:
        check_right = check_left = check_diag_right = check_diag_left = True
    elif any_specified:
        check_right = args.vertical_right
        check_left = args.vertical_left
        check_diag_right = args.diagonal_right
        check_diag_left = args.diagonal_left
    else:
        # Default: vertical left and right only
        check_right = check_left = True
        check_diag_right = check_diag_left = False

    print(f"Scanning bases {args.start} to {args.end}...")
    print(f"Checking first {args.terms} terms, tolerance={args.tolerance}")
    sides = []
    if check_right:
        sides.append("vertical right")
    if check_left:
        sides.append("vertical left")
    if check_diag_right:
        sides.append("diagonal right")
    if check_diag_left:
        sides.append("diagonal left")
    print(f"Checking: {', '.join(sides)}")

    candidates = scan_candidates(
        args.start,
        args.end,
        args.terms,
        args.tolerance,
        check_right,
        check_left,
        check_diag_right,
        check_diag_left,
    )

    print_candidates(candidates, args.terms, args.tolerance)


if __name__ == "__main__":
    main()
