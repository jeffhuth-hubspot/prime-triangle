#!/usr/bin/env python3
"""
Generate semiprime test data for benchmarking.

Creates CSV files with semiprimes of different sizes and factor ratios.
Focuses on semiprimes where n mod 6 = 1 or 5.
"""

import csv
import math
import argparse
from sympy import isprime, nextprime
from typing import List, Tuple


def generate_primes_in_range(start: int, end: int) -> List[int]:
    """Generate all primes in a given range."""
    primes = []
    p = start if isprime(start) else nextprime(start)
    while p <= end:
        primes.append(p)
        p = nextprime(p)
    return primes


def generate_semiprimes(
    min_size: int,
    max_size: int,
    factor_ratios: List[float],
    count_per_ratio: int = 10,
) -> List[dict]:
    """
    Generate semiprimes with specified factor ratios.

    Args:
        min_size: Minimum value of n
        max_size: Maximum value of n
        factor_ratios: List of ratios f_2/f_1 (e.g., [1.0, 2.0, 5.0, 10.0])
        count_per_ratio: Number of semiprimes to generate per ratio

    Returns:
        List of dicts with n, f_1, f_2, ratio, n_mod_6
    """
    semiprimes = []

    # Generate primes in the range
    # For ratio r = f_2/f_1, if n ≈ max_size, then f_1 ≈ sqrt(max_size/r)
    min_prime = max(3, int(math.sqrt(min_size)))
    max_prime = int(math.sqrt(max_size * max(factor_ratios)))

    print(f"Generating primes in range [{min_prime}, {max_prime}]...")
    primes = generate_primes_in_range(min_prime, max_prime)
    print(f"Found {len(primes)} primes")

    for ratio in factor_ratios:
        print(f"\nGenerating semiprimes with ratio ≈ {ratio}...")
        generated = 0

        for f1 in primes:
            # Calculate target f2 based on ratio
            target_f2 = int(f1 * ratio)
            if target_f2 < f1:
                continue

            # Find nearest prime to target_f2
            f2_candidate = target_f2 if isprime(target_f2) else nextprime(target_f2)

            # Check if f2 is in our prime list (or generate it)
            if f2_candidate > max_prime:
                f2_candidate = nextprime(max_prime)
                if f2_candidate > max_prime * 2:
                    break

            n = f1 * f2_candidate

            # Check constraints
            if n < min_size or n > max_size:
                continue

            # Only include if n mod 6 = 1 or 5
            n_mod_6 = n % 6
            if n_mod_6 not in {1, 5}:
                continue

            # Calculate actual ratio
            actual_ratio = f2_candidate / f1

            semiprimes.append(
                {
                    "n": n,
                    "f_1": f1,
                    "f_2": f2_candidate,
                    "ratio": actual_ratio,
                    "n_mod_6": n_mod_6,
                    "digits": len(str(n)),
                }
            )

            generated += 1
            if generated >= count_per_ratio:
                break

        print(f"  Generated {generated} semiprimes")

    return semiprimes


def generate_from_prime_list(
    prime_list: List[int],
    factor_ratios: List[float],
    count_per_ratio: int = 10,
    min_n: int = None,
    max_n: int = None,
) -> List[dict]:
    """
    Generate semiprimes from a provided list of primes.

    Args:
        prime_list: List of prime numbers
        factor_ratios: List of ratios f_2/f_1
        count_per_ratio: Number of semiprimes per ratio
        min_n: Minimum value of n (optional)
        max_n: Maximum value of n (optional)
    """
    semiprimes = []

    for ratio in factor_ratios:
        print(f"\nGenerating semiprimes with ratio ≈ {ratio}...")
        generated = 0

        for i, f1 in enumerate(prime_list):
            # Find f2 candidates
            target_f2 = int(f1 * ratio)

            # Search for f2 in prime list
            for j in range(i, len(prime_list)):
                f2 = prime_list[j]

                if f2 < target_f2 * 0.8:  # Allow some flexibility
                    continue
                if f2 > target_f2 * 1.5:
                    break

                n = f1 * f2

                # Check constraints
                if min_n and n < min_n:
                    continue
                if max_n and n > max_n:
                    break

                # Only include if n mod 6 = 1 or 5
                n_mod_6 = n % 6
                if n_mod_6 not in {1, 5}:
                    continue

                actual_ratio = f2 / f1

                semiprimes.append(
                    {
                        "n": n,
                        "f_1": f1,
                        "f_2": f2,
                        "ratio": actual_ratio,
                        "n_mod_6": n_mod_6,
                        "digits": len(str(n)),
                    }
                )

                generated += 1
                if generated >= count_per_ratio:
                    break

            if generated >= count_per_ratio:
                break

        print(f"  Generated {generated} semiprimes")

    return semiprimes


def main():
    parser = argparse.ArgumentParser(
        description="Generate semiprime test data for benchmarking"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/semiprimes.csv",
        help="Output CSV file path",
    )
    parser.add_argument(
        "--min-size",
        type=int,
        default=100,
        help="Minimum semiprime value",
    )
    parser.add_argument(
        "--max-size",
        type=int,
        default=1000000,
        help="Maximum semiprime value",
    )
    parser.add_argument(
        "--ratios",
        type=float,
        nargs="+",
        default=[1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0],
        help="Factor ratios to generate (f_2/f_1)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=20,
        help="Number of semiprimes per ratio",
    )
    parser.add_argument(
        "--prime-file",
        type=str,
        default=None,
        help="CSV file with prime numbers (one per line or comma-separated)",
    )

    args = parser.parse_args()

    if args.prime_file:
        # Load primes from file
        print(f"Loading primes from {args.prime_file}...")
        primes = []
        with open(args.prime_file, "r") as f:
            for line in f:
                # Handle both formats: one per line or comma-separated
                for num_str in line.strip().split(","):
                    if num_str.strip():
                        try:
                            p = int(num_str.strip())
                            if isprime(p):
                                primes.append(p)
                        except ValueError:
                            pass

        print(f"Loaded {len(primes)} primes")
        semiprimes = generate_from_prime_list(
            primes,
            args.ratios,
            args.count,
            args.min_size,
            args.max_size,
        )
    else:
        # Generate primes on the fly
        semiprimes = generate_semiprimes(
            args.min_size,
            args.max_size,
            args.ratios,
            args.count,
        )

    # Sort by n
    semiprimes.sort(key=lambda x: x["n"])

    # Write to CSV
    print(f"\nWriting {len(semiprimes)} semiprimes to {args.output}...")
    with open(args.output, "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["n", "f_1", "f_2", "ratio", "n_mod_6", "digits"],
        )
        writer.writeheader()
        writer.writerows(semiprimes)

    print(f"✓ Generated {len(semiprimes)} semiprimes")
    print(f"  - n mod 6 = 1: {sum(1 for s in semiprimes if s['n_mod_6'] == 1)}")
    print(f"  - n mod 6 = 5: {sum(1 for s in semiprimes if s['n_mod_6'] == 5)}")

    # Print statistics
    if semiprimes:
        ratios = [s["ratio"] for s in semiprimes]
        print(f"  - Ratio range: {min(ratios):.2f} - {max(ratios):.2f}")
        print(
            f"  - n range: {min(s['n'] for s in semiprimes)} - {max(s['n'] for s in semiprimes)}"
        )


if __name__ == "__main__":
    main()
