#!/usr/bin/env python3
"""
Analyze the effectiveness of quick tests for identifying square numbers.

Tests:
1. mod 16 test: n mod 16 ∈ {0, 1, 4, 9}
2. even trailing zeros: binary representation has even number of trailing zeros
3. mod 9 test: n mod 9 ∈ {0, 1, 4, 7}
"""

import math
import argparse
from collections import defaultdict


def count_trailing_zeros(n: int) -> int:
    """Count trailing zeros in binary representation of n."""
    if n == 0:
        return 0
    count = 0
    while (n & 1) == 0:
        count += 1
        n >>= 1
    return count


def is_quadratic_residue_mod10(n: int) -> bool:
    """Check if n mod 10 is a quadratic residue (last digit check)."""
    return (n % 10) in {0, 1, 4, 5, 6, 9}


def is_quadratic_residue_mod16(n: int) -> bool:
    """Check if n mod 16 is a quadratic residue."""
    return (n % 16) in {0, 1, 4, 9}


def is_quadratic_residue_mod9(n: int) -> bool:
    """Check if n mod 9 is a quadratic residue."""
    return (n % 9) in {0, 1, 4, 7}


def has_even_trailing_zeros(n: int) -> bool:
    """Check if n has even number of trailing zeros in binary."""
    return count_trailing_zeros(n) % 2 == 0


def is_perfect_square(n: int) -> bool:
    """Check if n is a perfect square."""
    if n < 0:
        return False
    root = int(math.isqrt(n))
    return root * root == n


def analyze_filters(max_n: int, verbose: bool = False):
    """Analyze the effectiveness of square number filters."""

    # Track results for each combination of tests
    results = {
        "mod10": {"pass": 0, "true_pos": 0, "false_pos": 0},
        "mod16": {"pass": 0, "true_pos": 0, "false_pos": 0},
        "trailing": {"pass": 0, "true_pos": 0, "false_pos": 0},
        "mod9": {"pass": 0, "true_pos": 0, "false_pos": 0},
        "mod10+mod9": {"pass": 0, "true_pos": 0, "false_pos": 0},
        "mod10+mod16": {"pass": 0, "true_pos": 0, "false_pos": 0},
        "mod16+mod9": {"pass": 0, "true_pos": 0, "false_pos": 0},
        "mod10+mod16+mod9": {"pass": 0, "true_pos": 0, "false_pos": 0},
        "all_four": {"pass": 0, "true_pos": 0, "false_pos": 0},
    }

    total_squares = 0
    false_positives_list = []

    for n in range(1, max_n + 1):
        is_square = is_perfect_square(n)
        if is_square:
            total_squares += 1

        # Individual tests
        pass_mod10 = is_quadratic_residue_mod10(n)
        pass_mod16 = is_quadratic_residue_mod16(n)
        pass_trailing = has_even_trailing_zeros(n)
        pass_mod9 = is_quadratic_residue_mod9(n)

        # Update individual test results
        for test_name, passed in [
            ("mod10", pass_mod10),
            ("mod16", pass_mod16),
            ("trailing", pass_trailing),
            ("mod9", pass_mod9),
        ]:
            if passed:
                results[test_name]["pass"] += 1
                if is_square:
                    results[test_name]["true_pos"] += 1
                else:
                    results[test_name]["false_pos"] += 1

        # Combination tests
        combinations = [
            ("mod10+mod9", pass_mod10 and pass_mod9),
            ("mod10+mod16", pass_mod10 and pass_mod16),
            ("mod16+mod9", pass_mod16 and pass_mod9),
            ("mod10+mod16+mod9", pass_mod10 and pass_mod16 and pass_mod9),
            ("all_four", pass_mod10 and pass_mod16 and pass_trailing and pass_mod9),
        ]

        for test_name, passed in combinations:
            if passed:
                results[test_name]["pass"] += 1
                if is_square:
                    results[test_name]["true_pos"] += 1
                else:
                    results[test_name]["false_pos"] += 1
                    if test_name == "all_four" and len(false_positives_list) < 50:
                        false_positives_list.append(n)

    # Print results
    print(f"\n{'='*70}")
    print(f"SQUARE NUMBER FILTER ANALYSIS (n = 1 to {max_n:,})")
    print(f"{'='*70}")
    print(f"\nTotal numbers tested: {max_n:,}")
    print(f"Actual perfect squares: {total_squares:,}")
    print(f"Square density: {total_squares/max_n*100:.4f}%")

    print(f"\n{'-'*70}")
    print(
        f"{'Test':<20} {'Pass':<12} {'True+':<10} {'False+':<10} {'Precision':<10} {'Filter%':<10}"
    )
    print(f"{'-'*70}")

    for test_name in [
        "mod10",
        "mod16",
        "trailing",
        "mod9",
        "mod10+mod9",
        "mod10+mod16",
        "mod16+mod9",
        "mod10+mod16+mod9",
        "all_four",
    ]:
        r = results[test_name]
        precision = r["true_pos"] / r["pass"] * 100 if r["pass"] > 0 else 0
        filter_pct = (1 - r["pass"] / max_n) * 100
        print(
            f"{test_name:<20} {r['pass']:<12,} {r['true_pos']:<10,} {r['false_pos']:<10,} {precision:<10.2f}% {filter_pct:<10.2f}%"
        )

    print(f"\n{'-'*70}")
    print("INTERPRETATION:")
    print(f"{'-'*70}")

    best = results["mod10+mod16+mod9"]
    print(f"\nUsing mod10 + mod16 + mod9 (recommended):")
    print(
        f"  • {best['pass']:,} numbers pass ({best['pass']/max_n*100:.2f}% of all numbers)"
    )
    print(
        f"  • {best['true_pos']:,} are actual squares (100% recall - no squares missed)"
    )
    print(f"  • {best['false_pos']:,} are false positives")
    print(
        f"  • Precision: {best['true_pos']/best['pass']*100:.2f}% of passing numbers are squares"
    )
    print(
        f"  • Filter power: eliminates {(1-best['pass']/max_n)*100:.2f}% of non-squares"
    )

    # Theoretical vs actual
    print(f"\n{'-'*70}")
    print("THEORETICAL vs ACTUAL:")
    print(f"{'-'*70}")

    # mod10 = mod2 × mod5, residues: 6/10 = 60%
    # mod16 passes 4/16=25%, mod9 passes 4/9≈44.4%
    # But mod10 and mod16 share mod2, so not fully independent
    theoretical_mod10 = 6 / 10
    theoretical_mod16 = 4 / 16
    theoretical_mod9 = 4 / 9
    theoretical_trailing = 0.5

    # mod10 provides mod5 info (3/5), mod16 provides mod16 info
    # mod5 and mod16 are coprime, mod9 is coprime to both
    # Truly independent: mod5 × mod16 × mod9 = (3/5) × (4/16) × (4/9)
    theoretical_independent = (3 / 5) * (4 / 16) * (4 / 9)

    print(f"\nTheoretical pass rates:")
    print(
        f"  • mod10 (last digit): {theoretical_mod10*100:.2f}% (provides mod2 + mod5)"
    )
    print(f"  • mod16: {theoretical_mod16*100:.2f}%")
    print(f"  • mod9: {theoretical_mod9*100:.2f}%")
    print(f"  • trailing zeros: {theoretical_trailing*100:.2f}% (redundant with mod16)")
    print(
        f"\nIndependent combination (mod5 × mod16 × mod9): {theoretical_independent*100:.2f}%"
    )

    actual_combined = best["pass"] / max_n
    print(f"Actual pass rate: {actual_combined*100:.2f}%")

    print(f"\n{'-'*70}")
    print("RECOMMENDED FAST-CHECK ORDER:")
    print(f"{'-'*70}")
    print(
        """
1. mod10 (last digit) - FASTEST: single digit lookup
   n % 10 in {0, 1, 4, 5, 6, 9}  →  filters 40%

2. mod9 (digit sum) - FAST: sum digits, check residue
   (sum of digits) % 9 in {0, 1, 4, 7}  →  filters additional ~38%

3. mod16 - FAST: bitwise AND
   n & 15 in {0, 1, 4, 9}  →  filters additional ~10%

Combined: filters ~93% of non-squares before expensive sqrt!"""
    )

    if verbose and false_positives_list:
        print(f"\n{'-'*70}")
        print(
            f"FIRST {len(false_positives_list)} FALSE POSITIVES (pass all tests but not squares):"
        )
        print(f"{'-'*70}")
        for i, fp in enumerate(false_positives_list):
            root_approx = math.sqrt(fp)
            lower = int(root_approx)
            print(
                f"  {fp:>8} (between {lower}²={lower**2} and {lower+1}²={(lower+1)**2})"
            )
            if (i + 1) % 10 == 0:
                print()


def main():
    parser = argparse.ArgumentParser(
        description="Analyze effectiveness of quick tests for identifying square numbers"
    )
    parser.add_argument(
        "-n",
        "--max-n",
        type=int,
        default=1_000_000,
        help="Maximum number to test (default: 1,000,000)",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Show false positives"
    )

    args = parser.parse_args()
    analyze_filters(args.max_n, args.verbose)


if __name__ == "__main__":
    main()
