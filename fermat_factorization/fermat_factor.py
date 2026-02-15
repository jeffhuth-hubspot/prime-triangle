#!/usr/bin/env python3
"""
Fermat Factorization using Prime Triangle geometry and mod-16 optimization.

For a semiprime n = f_1 × f_2, if we can find squares a² and b² such that:
    a² - n = b²  (i.e., the distance from n to a² is also a perfect square)

Then: n = a² - b² = (a-b)(a+b), so f_1 = a-b and f_2 = a+b

This uses the Prime Triangle to efficiently iterate through successive squares,
with mod-16/mod-10/mod-9 filters to eliminate non-square distances quickly.
"""

import math
import csv
import argparse
import time
import os
import signal
import sys
import multiprocessing
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
from typing import Optional
from sympy import isprime, factorint

# Set multiprocessing start method to 'spawn' on macOS for better compatibility
# This prevents issues with fork() on macOS and ensures clean process cleanup
if sys.platform == "darwin":
    try:
        multiprocessing.set_start_method("spawn", force=True)
    except RuntimeError:
        # Already set, ignore
        pass


# Quadratic residues for quick square filtering
# Combined, these filter ~99.4% of non-squares before expensive sqrt
MOD16_SQUARES = {0, 1, 4, 9}  # 25% pass - fastest (bitwise AND)
MOD10_SQUARES = {0, 1, 4, 5, 6, 9}  # 60% pass - last digit check
MOD9_SQUARES = {0, 1, 4, 7}  # 44% pass - digit sum
MOD7_SQUARES = {0, 1, 2, 4}  # 57% pass
MOD11_SQUARES = {0, 1, 3, 4, 5, 9}  # 55% pass
MOD13_SQUARES = {0, 1, 3, 4, 9, 10, 12}  # 54% pass

# Mod-6 based refinements (from prime_composite_mod6_analysis.md)
# For N = (a-b)(a+b) = f₁ × f₂:
#   - If mod(N,6)=1: both factors same mod-6 → b≡0(mod 3) → d=b²≡0(mod 9)
#   - If mod(N,6)=5: factors differ in mod-6 → b≢0(mod 3) → d=b²≡{1,4,7}(mod 9)
MOD9_SQUARES_N1 = {0}  # When N ≡ 1 (mod 6): d must be ≡ 0 (mod 9)
MOD9_SQUARES_N5 = {1, 4, 7}  # When N ≡ 5 (mod 6): d must be ≡ 1,4,7 (mod 9)


def is_potential_square(n: int) -> bool:
    """Quick tests to filter out non-squares before expensive sqrt.

    Combined filtering eliminates ~99.4% of non-squares.
    Order: cheapest checks first.
    """
    # Test 1: mod-16 (bitwise AND - fastest)
    if n & 15 not in MOD16_SQUARES:
        return False
    # Test 2: mod-10 (last digit)
    if n % 10 not in MOD10_SQUARES:
        return False
    # Test 3: mod-9
    if n % 9 not in MOD9_SQUARES:
        return False
    # Test 4: mod-7
    if n % 7 not in MOD7_SQUARES:
        return False
    # Test 5: mod-11
    if n % 11 not in MOD11_SQUARES:
        return False
    # Test 6: mod-13
    if n % 13 not in MOD13_SQUARES:
        return False
    return True


def newton_isqrt(n: int) -> int:
    """Integer square root using Newton's method.

    Faster than sympy.integer_nthroot for very large numbers.
    Returns floor(sqrt(n)).
    """
    if n < 0:
        raise ValueError("Square root of negative number")
    if n == 0:
        return 0

    # Initial guess: 2^((bit_length + 1) // 2)
    x = 1 << ((n.bit_length() + 1) >> 1)

    # Newton-Raphson iteration: x = (x + n/x) / 2
    while True:
        x1 = (x + n // x) >> 1
        if x1 >= x:
            return x
        x = x1


def is_perfect_square(n: int) -> tuple[bool, int]:
    """Check if n is a perfect square, return (is_square, root).
    Uses Newton's method for arbitrary precision - faster than sympy.
    """
    if n < 0:
        return False, 0
    if n < 2**63:  # Use fast math.isqrt for small numbers
        root = math.isqrt(n)
        if root * root == n:
            return True, root
        return False, 0
    else:  # Use Newton's method for large numbers
        root = newton_isqrt(n)
        if root * root == n:
            return True, root
        return False, 0


def get_row(n: int) -> int:
    """Get row number in Prime Triangle (row r ends with r²).
    Uses integer arithmetic for arbitrary precision.
    """
    if n < 2**63:
        return math.ceil(math.sqrt(n))
    # For large numbers, use Newton's integer sqrt
    root = newton_isqrt(n)
    if root * root == n:
        return root
    return root + 1


def get_position(n: int) -> int:
    """Get 1-indexed position in row."""
    row = get_row(n)
    row_start = (row - 1) ** 2 + 1
    return n - row_start + 1


def get_dist_to_square(n: int) -> int:
    """Distance to next perfect square (end of row in Prime Triangle)."""
    row = get_row(n)
    return row**2 - n


def get_lookup_key(n: int, row: int) -> str:
    """Generate lookup key for mod-16 pattern: m4-m8-m16,rm8"""
    m4 = n % 4
    m8 = n % 8
    m16 = n % 16
    rm8 = row % 8
    return f"{m4}-{m8}-{m16},{rm8}"


def load_mod16_patterns(csv_path: str = "data/mod_row_bin_hex_lookup.csv") -> dict:
    """Load the mod-16 pattern lookup table."""
    patterns = {}
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = row["key"].strip('"')
                binary = row["binary"]
                patterns[key] = binary
    except FileNotFoundError:
        return {}
    return patterns


def load_rsa_numbers(csv_path: str = "data/rsa_numbers.csv") -> list[dict]:
    """Load RSA challenge numbers from CSV."""
    numbers = []
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                entry = {
                    "name": row["rsa"],
                    "year": row["year"],
                    "prize": row["prize"],
                    "n": int(row["n"]),
                    "f_1": int(row["f_1"]) if row.get("f_1") else None,
                    "f_2": int(row["f_2"]) if row.get("f_2") else None,
                    "digits": len(row["n"]),
                }
                numbers.append(entry)
    except FileNotFoundError:
        return []
    return numbers


def list_rsa_numbers(csv_path: str = "data/rsa_numbers.csv"):
    """List available RSA numbers."""
    numbers = load_rsa_numbers(csv_path)
    if not numbers:
        print("No RSA numbers found. Check rsa_numbers.csv")
        return

    print(f"\n{'='*70}")
    print("RSA CHALLENGE NUMBERS")
    print(f"{'='*70}")
    print(f"{'Name':<12} {'Digits':>6} {'Year':>6} {'Prize':>10} {'Status':<12}")
    print(f"{'-'*70}")

    for num in numbers:
        status = "Factored" if num["f_1"] else "Unfactored"
        print(
            f"{num['name']:<12} {num['digits']:>6} {num['year']:>6} {num['prize']:>10} {status:<12}"
        )

    print(f"\nUse --rsa RSA-100 to attempt factoring a specific number")


def get_valid_square_indices(binary_pattern: str) -> list[int]:
    """
    Convert 8-bit binary pattern to list of valid square indices (0-7).
    Pattern repeats every 8 squares.
    Binary '1' at position i means s_(i+1) passes mod-16 test.
    """
    indices = []
    for i, bit in enumerate(binary_pattern):
        if bit == "1":
            indices.append(i)
    return indices


def fermat_factor(
    n: int,
    max_squares: int = 64,
    patterns: Optional[dict] = None,
    verbose: bool = False,
) -> dict:
    """
    Factor n using Fermat's method with Prime Triangle optimization.

    Returns dict with:
        n, row, position, dist_to_square, binary_pattern,
        s_index (which s_i found the square),
        b (sqrt of distance), a (sqrt of the square),
        f_1, f_2 (factors)
    """
    row = get_row(n)
    position = get_position(n)
    dist = get_dist_to_square(n)

    # Upper bound: if smallest factor is 3, then a ≤ (n/3 + 3)/2 = n/6 + 1.5
    # So max s_index ≈ n/6 - row. But cap at max_squares for practical reasons.
    upper_bound = min(max_squares, max(64, n // 6 - row + 10))

    result = {
        "n": n,
        "row": row,
        "position": position,
        "dist_to_square": dist,
        "binary_pattern": None,
        "s_index": None,
        "b": None,
        "a": None,
        "f_1": None,
        "f_2": None,
        "checks": 0,
        "method": None,
    }

    # Get the mod-16 pattern
    key = get_lookup_key(n, row)
    binary_pattern = patterns.get(key, "11111111") if patterns else "11111111"
    result["binary_pattern"] = binary_pattern

    valid_indices = get_valid_square_indices(binary_pattern)

    # Mod-6 based optimization
    n_mod_6 = n % 6
    if n_mod_6 == 1:
        mod9_valid = MOD9_SQUARES_N1  # {0}
    elif n_mod_6 == 5:
        mod9_valid = MOD9_SQUARES_N5  # {1, 4, 7}
    else:
        mod9_valid = MOD9_SQUARES

    if verbose:
        print(f"\nn={n}, row={row}, dist_to_square={dist}, key={key}")
        print(f"Binary pattern: {binary_pattern}, valid indices: {valid_indices}")
        print(f"N mod 6 = {n_mod_6}, mod9 residues: {mod9_valid}")

    # Calculate successive squares and their distances from n
    # s_1 = row², s_2 = (row+1)², etc.
    # Distance d_i = s_i - n

    checks = 0
    for s_idx in range(1, upper_bound + 1):
        # Check if this index passes mod-16 pattern (0-indexed in pattern)
        pattern_idx = (s_idx - 1) % 8
        if pattern_idx not in valid_indices:
            continue

        # Calculate the square s_i = (row + s_idx - 1)²
        a = row + s_idx - 1

        # Mod-3 check on 'a' based on N mod 6 (before expensive operations)
        a_mod_3 = a % 3
        if n_mod_6 == 1 and a_mod_3 == 0:
            continue  # Skip: for N≡1(mod 6), a must not be divisible by 3
        if n_mod_6 == 5 and a_mod_3 != 0:
            continue  # Skip: for N≡5(mod 6), a must be divisible by 3

        s_i = a * a
        d_i = s_i - n  # Distance from n to this square

        checks += 1

        # Quick filters
        if d_i & 15 not in MOD16_SQUARES:
            if verbose:
                print(f"  s_{s_idx}: a={a}, s={s_i}, d={d_i} - failed mod-16")
            continue
        if d_i % 10 not in MOD10_SQUARES:
            if verbose:
                print(f"  s_{s_idx}: a={a}, s={s_i}, d={d_i} - failed mod-10")
            continue
        if d_i % 9 not in mod9_valid:
            if verbose:
                print(
                    f"  s_{s_idx}: a={a}, s={s_i}, d={d_i} - failed mod-9 (need {mod9_valid})"
                )
            continue
        if d_i % 7 not in MOD7_SQUARES:
            if verbose:
                print(f"  s_{s_idx}: a={a}, s={s_i}, d={d_i} - failed mod-7")
            continue
        if d_i % 11 not in MOD11_SQUARES:
            if verbose:
                print(f"  s_{s_idx}: a={a}, s={s_i}, d={d_i} - failed mod-11")
            continue
        if d_i % 13 not in MOD13_SQUARES:
            if verbose:
                print(f"  s_{s_idx}: a={a}, s={s_i}, d={d_i} - failed mod-13")
            continue

        # Expensive check: is d_i actually a perfect square?
        is_sq, b = is_perfect_square(d_i)

        if verbose:
            print(f"  s_{s_idx}: a={a}, s={s_i}, d={d_i}, sqrt check: {is_sq}, b={b}")

        if is_sq:
            f_1 = a - b
            f_2 = a + b

            # Verify
            if f_1 * f_2 == n:
                result["s_index"] = s_idx
                result["b"] = b
                result["a"] = a
                result["f_1"] = f_1
                result["f_2"] = f_2
                result["checks"] = checks
                result["method"] = "fermat"
                return result

    result["checks"] = checks
    return result


def classify_number(n: int) -> str:
    """Classify n as Prime, Semiprime*, Semiprime, or Composite."""
    if isprime(n):
        return "Prime"
    factors = factorint(n)
    total = sum(factors.values())
    if total == 2:
        if n % 6 in (1, 5):
            return "Semiprime*"
        return "Semiprime"
    return "Composite"


def analyze_range(start: int, end: int, patterns: dict, verbose: bool = False):
    """Analyze factorization for semiprimes in range."""
    print(f"\n{'='*80}")
    print(f"FERMAT FACTORIZATION ANALYSIS (n = {start} to {end})")
    print(f"{'='*80}")

    results = []
    processed = 0

    for n in range(start, end + 1):
        # Only process numbers where n mod 6 in {1, 5}
        if n % 6 not in (1, 5):
            continue

        # Skip primes
        if isprime(n):
            continue

        processed += 1
        result = fermat_factor(n, max_squares=1024, patterns=patterns, verbose=verbose)
        results.append(result)

    # Print results table
    print(f"\n{'-'*90}")
    print(
        f"{'n':>8} {'row':>5} {'dist':>5} {'pattern':>10} {'s_i':>5} {'a':>6} {'b':>5} {'f_1':>6} {'f_2':>6} {'chks':>5}"
    )
    print(f"{'-'*90}")

    for r in results:
        s_idx = str(r["s_index"]) if r["s_index"] else "-"
        a_val = str(r["a"]) if r["a"] else "-"
        b_val = str(r["b"]) if r["b"] is not None else "-"
        f1_val = str(r["f_1"]) if r["f_1"] else "-"
        f2_val = str(r["f_2"]) if r["f_2"] else "-"

        print(
            f"{r['n']:>8} {r['row']:>5} {r['dist_to_square']:>5} {r['binary_pattern']:>10} "
            f"{s_idx:>5} {a_val:>6} {b_val:>5} {f1_val:>6} {f2_val:>6} {r['checks']:>5}"
        )

    # Summary statistics
    factored = [r for r in results if r["f_1"] is not None]
    not_factored = [r for r in results if r["f_1"] is None]
    avg_checks = sum(r["checks"] for r in factored) / len(factored) if factored else 0

    print(f"\n{'-'*90}")
    print(f"Summary:")
    print(f"  Total composites analyzed: {len(results)}")
    print(f"  Successfully factored: {len(factored)}")
    print(f"  Not factored (exceeded limit): {len(not_factored)}")
    print(f"  Average checks per factorization: {avg_checks:.2f}")

    if not_factored and len(not_factored) <= 10:
        print(f"  Not factored: {[r['n'] for r in not_factored]}")

    return results


def demo_single(n: int, patterns: dict):
    """Demo factorization of a single number."""
    print(f"\n{'='*60}")
    print(f"FACTORING n = {n}")
    print(f"{'='*60}")

    # Basic info
    row = get_row(n)
    pos = get_position(n)
    dist = get_dist_to_square(n)

    print(f"\nPrime Triangle Position:")
    print(f"  Row: {row} (ends at {row}²={row**2})")
    print(f"  Position in row: {pos}")
    print(f"  Distance to square (gap): {dist}")

    # Classification
    classification = classify_number(n)
    print(f"\nClassification: {classification}")

    if classification == "Prime":
        print("  Cannot factor a prime!")
        return

    # Actual factors for verification
    factors = factorint(n)
    actual_factors = []
    for p, exp in factors.items():
        actual_factors.extend([p] * exp)
    print(f"  Actual factors: {' × '.join(map(str, actual_factors))}")

    # Fermat factorization
    print(f"\nFermat Factorization:")
    result = fermat_factor(n, max_squares=256, patterns=patterns, verbose=True)

    if result["f_1"]:
        print(f"\n✓ SUCCESS!")
        print(
            f"  Found at s_{result['s_index']}: {result['a']}² - {n} = {result['b']}²"
        )
        print(
            f"  {result['a']}² - {result['b']}² = ({result['a']}-{result['b']})({result['a']}+{result['b']})"
        )
        print(
            f"  = {result['f_1']} × {result['f_2']} = {result['f_1'] * result['f_2']}"
        )
        print(f"  Checks performed: {result['checks']}")
    else:
        print(f"\n✗ Could not factor within {256} squares (checked {result['checks']})")


def _fermat_search_pattern(
    n: int, row: int, pattern_index: int, max_iterations: int
) -> Optional[dict]:
    """
    Search for factors using a specific pattern index.
    Checks s_idx values where (s_idx - 1) % 8 == pattern_index.

    Returns: dict with result if found, None otherwise
    """
    checks = 0
    for i in range(max_iterations):
        # s_idx where (s_idx - 1) % 8 == pattern_index
        s_idx = pattern_index + 1 + i * 8

        a = row + s_idx - 1
        s_i = a * a
        d_i = s_i - n

        checks += 1

        # Quick filters (order: cheapest first, ~99.4% filtered)
        if d_i & 15 not in MOD16_SQUARES:
            continue
        if d_i % 10 not in MOD10_SQUARES:
            continue
        if d_i % 9 not in MOD9_SQUARES:
            continue
        if d_i % 7 not in MOD7_SQUARES:
            continue
        if d_i % 11 not in MOD11_SQUARES:
            continue
        if d_i % 13 not in MOD13_SQUARES:
            continue

        # Expensive check (only ~0.6% of candidates reach here)
        is_sq, b = is_perfect_square(d_i)

        if is_sq:
            f_1 = a - b
            f_2 = a + b
            if f_1 * f_2 == n:
                return {
                    "pattern_index": pattern_index,
                    "s_idx": s_idx,
                    "a": a,
                    "b": b,
                    "f_1": f_1,
                    "f_2": f_2,
                    "checks": checks,
                }

    return {"pattern_index": pattern_index, "checks": checks}  # No result found


def _find_nearest_valid_a(target_a: int, row: int, valid_indices: list[int]) -> int:
    """
    Find the nearest 'a' value >= target_a that aligns with a valid pattern index.

    For a given 'a', the pattern index is: (a - row) % 8
    We need to find the next 'a' where this pattern index is in valid_indices.
    """
    # Calculate the pattern index for target_a
    pattern_idx = (target_a - row) % 8

    # If target_a already aligns with a valid pattern, return it
    if pattern_idx in valid_indices:
        return target_a

    # Otherwise, find the next valid 'a' by checking the next 8 possible values
    for offset in range(1, 9):
        candidate_a = target_a + offset
        candidate_pattern = (candidate_a - row) % 8
        if candidate_pattern in valid_indices:
            return candidate_a

    # Should never reach here, but return target_a + 8 as fallback
    return target_a + 8


def _fermat_search_range(
    n: int,
    row: int,
    valid_indices: list[int],
    a_start: int,
    a_max: int,
    thread_id: Optional[int] = None,
    instance_id: Optional[int] = None,
    status_dict: Optional[dict] = None,
    log_interval: Optional[int] = None,
) -> Optional[dict]:
    """
    Search for factors within a range of 'a' values (far right squares).

    Each thread checks all valid pattern indices, but only within its assigned
    'a' range. This ensures threads don't overlap in the search space.

    Uses mod-6 analysis to further filter candidates:
    - If N ≡ 1 (mod 6): a must not be divisible by 3, d must be ≡ 0 (mod 9)
    - If N ≡ 5 (mod 6): a must be divisible by 3, d must be ≡ {1,4,7} (mod 9)

    Args:
        a_start: Starting 'a' value for this thread (aligned to valid pattern)
        a_max: Maximum 'a' value (exclusive) - thread stops when a >= a_max
        thread_id: Thread identifier for status tracking
        status_dict: Shared dictionary for status updates
        log_interval: Status update interval in seconds
    """
    checks = 0
    a_count = 0  # Count of a values (squares) processed
    current_a = None
    start_time = time.time()
    last_log_time = start_time

    # Mod-6 based optimization
    n_mod_6 = n % 6
    if n_mod_6 == 1:
        mod9_valid = MOD9_SQUARES_N1  # {0}
    elif n_mod_6 == 5:
        mod9_valid = MOD9_SQUARES_N5  # {1, 4, 7}
    else:
        # For other cases (shouldn't happen for semiprimes), use generic
        mod9_valid = MOD9_SQUARES

    # Start from a_start, checking all valid pattern indices
    # For each 'a', check if it aligns with a valid pattern index
    a = a_start

    # Check initial bounds: if a_start >= a_max, thread has no work to do
    if a >= a_max:
        if instance_id is not None and thread_id is not None:
            instance_str = f"[Instance {instance_id}]"
            print(
                f"{instance_str}   Thread {thread_id} skipped: a_start ({a_start}) >= a_max ({a_max}) - thread will exit immediately!",
                flush=True,
            )
            # Update status_dict so thread appears in logs
            if status_dict is not None:
                status_dict[thread_id] = {
                    "a": a_start,
                    "a_count": 0,
                    "checks": 0,
                    "elapsed": 0,
                }
        return {"a_start": a_start, "checks": 0, "a_count": 0}

    while a < a_max:
        # Check if this 'a' aligns with a valid pattern index
        pattern_idx = (a - row) % 8

        if pattern_idx in valid_indices:
            # Track a values (squares) processed
            if a != current_a:
                a_count += 1
                current_a = a

            # Periodic status update
            if (
                status_dict is not None
                and log_interval is not None
                and thread_id is not None
            ):
                current_time = time.time()
                if current_time - last_log_time >= log_interval:
                    status_dict[thread_id] = {
                        "a": current_a,
                        "a_count": a_count,
                        "checks": checks,
                        "elapsed": current_time - start_time,
                    }
                    last_log_time = current_time

            # Mod-3 check on 'a' based on N mod 6 (before expensive operations)
            a_mod_3 = a % 3
            if n_mod_6 == 1 and a_mod_3 == 0:
                a += 1
                continue  # Skip: for N≡1(mod 6), a must not be divisible by 3
            if n_mod_6 == 5 and a_mod_3 != 0:
                a += 1
                continue  # Skip: for N≡5(mod 6), a must be divisible by 3

            s_i = a * a
            d_i = s_i - n

            checks += 1

            # Quick filters (order: cheapest first)
            if d_i & 15 not in MOD16_SQUARES:
                a += 1
                continue
            if d_i % 10 not in MOD10_SQUARES:
                a += 1
                continue
            # Refined mod-9 check based on N mod 6
            if d_i % 9 not in mod9_valid:
                a += 1
                continue
            if d_i % 7 not in MOD7_SQUARES:
                a += 1
                continue
            if d_i % 11 not in MOD11_SQUARES:
                a += 1
                continue
            if d_i % 13 not in MOD13_SQUARES:
                a += 1
                continue

            # Expensive check
            is_sq, b = is_perfect_square(d_i)

            if is_sq:
                f_1 = a - b
                f_2 = a + b
                if f_1 * f_2 == n:
                    s_idx = a - row + 1
                    return {
                        "a_start": a_start,
                        "s_idx": s_idx,
                        "a": a,
                        "b": b,
                        "f_1": f_1,
                        "f_2": f_2,
                        "checks": checks,
                        "a_count": a_count,
                    }

        # Move to next 'a' value
        a += 1

    return {"a_start": a_start, "checks": checks, "a_count": a_count}


def try_rsa_factor(
    name: str,
    max_time: int = 60,
    patterns: Optional[dict] = None,
    num_threads: int = 1,
    log_interval: int = 300,
):
    """Attempt to factor an RSA number with timeout, progress, and optional parallelism."""
    numbers = load_rsa_numbers()

    # Find the requested number
    target = None
    for num in numbers:
        if num["name"].lower() == name.lower():
            target = num
            break

    if not target:
        print(
            f"RSA number '{name}' not found. Use --list-rsa to see available numbers."
        )
        return

    n = target["n"]
    print(f"\n{'='*70}")
    print(f"ATTEMPTING TO FACTOR {target['name']}")
    print(f"{'='*70}")
    print(f"Digits: {target['digits']}")
    print(f"Year factored: {target['year']}")
    print(f"Prize: {target['prize']}")

    if target["f_1"]:
        print(f"\n⚠️  This number has already been factored!")
        print(f"Known factors: {target['f_1']} × {target['f_2']}")

    print(f"\nn = {n}")

    # Get row info
    row = get_row(n)
    gap = get_dist_to_square(n)
    print(f"\nRow: {row} ({len(str(row))} digits)")
    print(f"Gap: {gap}")

    print(f"\n⚠️  RSA numbers are specifically designed to resist factorization!")
    print(
        f"The factors are large primes that are far apart, making Fermat's method slow."
    )

    # Get pattern
    key = get_lookup_key(n, row)
    binary_pattern = patterns.get(key, "11111111") if patterns else "11111111"
    valid_indices = get_valid_square_indices(binary_pattern)

    # Mod-6 based optimization info
    n_mod_6 = n % 6
    if n_mod_6 == 1:
        mod6_info = "N≡1(mod 6): factors same residue, a≢0(mod 3), d≡0(mod 9)"
    elif n_mod_6 == 5:
        mod6_info = "N≡5(mod 6): factors differ, a≡0(mod 3), d≡{1,4,7}(mod 9)"
    else:
        mod6_info = f"N≡{n_mod_6}(mod 6): using generic checks"

    print(f"\nMod-16 pattern: {binary_pattern}")
    print(f"Valid indices: {valid_indices} (of each 8)")
    print(f"Mod-6 optimization: {mod6_info}")

    # Determine actual number of threads to use
    # With range-based parallelism, we can use more threads than valid indices
    actual_threads = min(num_threads, 8)
    print(f"Using {actual_threads} thread(s) for {len(valid_indices)} valid indices")
    print(f"Timeout: {max_time} seconds")

    if actual_threads == 1:
        # Single-threaded mode (original logic)
        _run_single_threaded(n, row, valid_indices, max_time, log_interval)
    else:
        # Multi-threaded mode using range-based parallelism
        _run_multi_threaded(
            n, row, valid_indices, max_time, actual_threads, log_interval, None
        )


def _run_single_threaded(
    n: int, row: int, valid_indices: list[int], max_time: int, log_interval: int = 300
):
    """Single-threaded Fermat factorization with periodic logging."""
    print(f"\nAttempting Fermat factorization (single-threaded)...")
    print(f"Status updates every {log_interval} seconds")

    start_time = time.time()
    checks = 0
    last_report = start_time
    report_count = 0

    # Mod-6 based optimization
    n_mod_6 = n % 6
    if n_mod_6 == 1:
        mod9_valid = MOD9_SQUARES_N1  # {0}
    elif n_mod_6 == 5:
        mod9_valid = MOD9_SQUARES_N5  # {1, 4, 7}
    else:
        mod9_valid = MOD9_SQUARES

    s_idx = 0
    while True:
        s_idx += 1

        elapsed = time.time() - start_time
        if elapsed > max_time:
            checks_m = checks / 1_000_000
            rate_m = checks_m / elapsed if elapsed > 0 else 0
            print(
                f"\n⏱️  Timeout: {elapsed:.2f}s | Checks: {checks_m:.2f}M | Rate: {rate_m:.2f}M/s"
            )
            break

        # Periodic status logging
        if time.time() - last_report >= log_interval:
            report_count += 1
            checks_m = checks / 1_000_000
            rate_m = checks_m / elapsed if elapsed > 0 else 0
            elapsed_mins = elapsed / 60
            remaining_mins = (max_time - elapsed) / 60
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"\n📊 [{timestamp}] Status Update #{report_count}", flush=True)
            print(
                f"   Elapsed: {elapsed_mins:.1f} min | Remaining: {remaining_mins:.1f} min",
                flush=True,
            )
            print(f"   Checks: {checks_m:.2f}M | Rate: {rate_m:.2f}M/s", flush=True)
            print(f"   Current s_idx: {s_idx:,}", flush=True)
            last_report = time.time()

        pattern_idx = (s_idx - 1) % 8
        if pattern_idx not in valid_indices:
            continue

        a = row + s_idx - 1

        # Mod-3 check on 'a' based on N mod 6 (before expensive operations)
        a_mod_3 = a % 3
        if n_mod_6 == 1 and a_mod_3 == 0:
            continue  # Skip: for N≡1(mod 6), a must not be divisible by 3
        if n_mod_6 == 5 and a_mod_3 != 0:
            continue  # Skip: for N≡5(mod 6), a must be divisible by 3

        s_i = a * a
        d_i = s_i - n

        checks += 1

        # Quick filters (order: cheapest first)
        if d_i & 15 not in MOD16_SQUARES:
            continue
        if d_i % 10 not in MOD10_SQUARES:
            continue
        # Refined mod-9 check based on N mod 6
        if d_i % 9 not in mod9_valid:
            continue
        if d_i % 7 not in MOD7_SQUARES:
            continue
        if d_i % 11 not in MOD11_SQUARES:
            continue
        if d_i % 13 not in MOD13_SQUARES:
            continue

        # Expensive check
        is_sq, b = is_perfect_square(d_i)

        if is_sq:
            f_1 = a - b
            f_2 = a + b
            if f_1 * f_2 == n:
                elapsed = time.time() - start_time
                checks_m = checks / 1_000_000
                rate_m = checks_m / elapsed if elapsed > 0 else 0
                print(f"\n🎉 SUCCESS!")
                print(f"Found at s_{s_idx}: {a}² - n = {b}²")
                print(f"Factors: {f_1} × {f_2}")
                print(
                    f"Time: {elapsed:.2f}s | Checks: {checks_m:.2f}M | Rate: {rate_m:.2f}M/s"
                )
                return

    print(f"\nCould not factor within time limit.")
    print(f"This is expected for RSA numbers - they require specialized algorithms.")


def _run_multi_threaded(
    n: int,
    row: int,
    valid_indices: list[int],
    max_time: int,
    num_threads: int,
    log_interval: int = 300,
    instance_id: Optional[int] = None,
    a_min: Optional[int] = None,
    a_max: Optional[int] = None,
):
    """Multi-threaded Fermat factorization using divide-and-conquer by 'a' ranges.

    Divides the search space into ranges of 'a' values (far right squares in Prime Triangle).
    Similar to Interpolation's divide-and-conquer strategy:
    - Lower bound: row (the row containing n, where far right tile is row²)
    - Upper bound: approximately ceil(n/5) (similar to Interpolation's h=5 limit)
    - Range is divided by (num_threads - 1) to get evenly spaced starting 'a' values
    - Each thread checks all valid pattern indices within its assigned 'a' range

    This ensures threads don't overlap in the search space.
    """
    print(f"\nAttempting Fermat factorization ({num_threads} processes)...")
    print(f"Status updates every {log_interval} seconds")
    print(f"Timeout: {max_time} seconds ({max_time / 60:.1f} minutes)")

    start_time = time.time()

    # Shared status dictionary for thread status updates
    from multiprocessing import Manager

    manager = Manager()
    status_dict = manager.dict()

    # Calculate 'a' range bounds
    # If a_min and a_max are provided, use them (for instance-specific ranges)
    # Otherwise, calculate the full range (for single instance or backward compatibility)
    if a_min is None:
        # Lower bound: row (the row containing n, where far right tile is row²)
        a_min = row

    if a_max is None:
        # Upper bound: approximately ceil(n/5) - similar to Interpolation's h=5 limit
        # At h=5, the middle row length l_m ≈ n/5, so r_m ≈ (l_m + 1)/2
        # The far right square 'a' at this point would be approximately ceil(n/5)
        # For safety, we use a slightly larger bound
        if n < 2**63:
            a_max_approx = math.ceil(n / 5)
        else:
            # For very large numbers, use integer division
            a_max_approx = (n + 4) // 5  # Equivalent to ceil(n/5) for integers

        # Ensure a_max is at least a_min + some reasonable range
        if a_max_approx <= a_min:
            a_max_approx = a_min + 1000  # Fallback: small range

        a_max = a_max_approx

    # Calculate the range and divide by (num_threads - 1) to get evenly spaced starting points
    # Thread 0 starts at a_min, Thread (num_threads-1) ends at a_max
    a_range = a_max - a_min
    if a_range <= 0 or num_threads <= 1:
        # Range is too small or only one thread - use single starting point
        a_starts = [a_min] * num_threads
        a_maxes = [a_max] * num_threads
    else:
        # Calculate starting increment: divide total range by (num_threads - 1)
        # For 8 threads: increment = (a_max - a_min) / 7
        # Thread 0: a_min
        # Thread 1: a_min + 1 * increment
        # Thread 2: a_min + 2 * increment
        # ...
        # Thread 7: a_min + 7 * increment = a_max
        starting_increment = a_range / (num_threads - 1)

        a_starts = []
        a_maxes = []
        for thread_id in range(num_threads):
            if thread_id == 0:
                # Thread 0: starts at a_min
                target_a = a_min
            elif thread_id == num_threads - 1:
                # Last thread: start slightly before a_max to give it a search space
                # Use (num_threads - 1) * increment, which would be a_max
                # But subtract a small fraction of the increment to ensure a < a_max
                target_a = a_min + ((num_threads - 1) * starting_increment)
                # Subtract 1% of the increment to ensure we're strictly less than a_max
                target_a = int(round(target_a - (starting_increment * 0.01)))
            else:
                # Middle threads: a = a_min + (thread_id * starting_increment)
                target_a = a_min + (thread_id * starting_increment)
                target_a = int(round(target_a))

            # Align target_a to a valid pattern index
            aligned_a = _find_nearest_valid_a(target_a, row, valid_indices)
            a_starts.append(aligned_a)

            # Calculate a_max for this thread (next thread's starting a, or a_max for last thread)
            if thread_id == num_threads - 1:
                # Last thread: use global a_max
                # But if aligned_a >= a_max, we need to adjust
                if aligned_a >= a_max:
                    # Thread has no valid range - set a_max to aligned_a + 1 to allow at least one check
                    # (though it will likely exit immediately)
                    thread_a_max = aligned_a + 1
                else:
                    thread_a_max = a_max
                a_maxes.append(thread_a_max)
            else:
                # Use next thread's starting a as the stopping point
                if thread_id + 1 == num_threads - 1:
                    next_target_a = a_max
                else:
                    next_target_a = a_min + ((thread_id + 1) * starting_increment)
                    next_target_a = int(round(next_target_a))
                next_aligned_a = _find_nearest_valid_a(
                    next_target_a, row, valid_indices
                )
                # Ensure a_max > a_start (at least 1 value to check)
                # If next_aligned_a <= aligned_a, we need to adjust
                if next_aligned_a <= aligned_a:
                    thread_a_max = aligned_a + 1
                else:
                    thread_a_max = next_aligned_a
                a_maxes.append(thread_a_max)

    print(f"\nDivide-and-conquer 'a' ranges:")
    print(f"  Total range: a_min={a_min} to a_max={a_max} (range={a_range})")
    for thread_id in range(num_threads):
        # Calculate global thread ID for display (instance_id is 1-indexed: 1, 2, ...)
        global_thread_id = (
            ((instance_id - 1) * num_threads) + thread_id
            if instance_id is not None
            else thread_id
        )
        print(
            f"  Thread {global_thread_id}: a_start={a_starts[thread_id]} to a_max={a_maxes[thread_id]}"
        )

    total_checks = 0
    report_count = 0
    last_log_time = start_time

    # Submit threads once and keep them running until timeout
    executor = ProcessPoolExecutor(max_workers=num_threads)
    futures = {}
    try:
        # Submit one task per thread, each covering its assigned 'a' range
        # Offset thread_id by (instance_id - 1) * num_threads so Instance 1 uses 0-3, Instance 2 uses 4-7
        # (instance_id is 1-indexed: 1, 2, ...)
        for thread_id in range(num_threads):
            # Calculate global thread ID: offset by (instance_id - 1) * num_threads
            global_thread_id = (
                ((instance_id - 1) * num_threads) + thread_id
                if instance_id is not None
                else thread_id
            )

            future = executor.submit(
                _fermat_search_range,
                n,
                row,
                valid_indices,
                a_starts[thread_id],
                a_maxes[thread_id],
                global_thread_id,  # Global thread ID for logging (0-3 for Instance 1, 4-7 for Instance 2)
                instance_id,  # Instance ID for logging
                status_dict,  # Shared status dictionary
                log_interval,  # Log interval
            )
            futures[future] = global_thread_id

        # Poll for results and status updates until timeout
        while True:
            current_time = time.time()
            elapsed = current_time - start_time

            if elapsed >= max_time:
                # Timeout reached - cancel all remaining futures before breaking
                for future in list(futures.keys()):
                    if not future.done():
                        try:
                            future.cancel()
                        except Exception:
                            pass
                break

            # Check for completed futures (with short timeout to allow periodic status checks)
            completed_futures = []
            for future in list(futures.keys()):
                if future.done():
                    completed_futures.append(future)

            # Process completed futures
            for future in completed_futures:
                try:
                    result = future.result()
                    thread_id = futures.pop(future)

                    if "f_1" in result:
                        # Found factors!
                        elapsed = time.time() - start_time
                        # Cancel remaining futures
                        for f in futures:
                            if not f.done():
                                f.cancel()

                        print(f"\n🎉 SUCCESS!", flush=True)
                        print(
                            f"Found at s_{result['s_idx']}: {result['a']}² - n = {result['b']}²",
                            flush=True,
                        )
                        print(f"Factors: {result['f_1']} × {result['f_2']}", flush=True)
                        checks_m = total_checks / 1_000_000
                        rate_m = checks_m / elapsed if elapsed > 0 else 0
                        print(
                            f"Time: {elapsed:.2f}s | Checks: {checks_m:.2f}M | Rate: {rate_m:.2f}M/s",
                            flush=True,
                        )
                        executor.shutdown(wait=False, cancel_futures=True)
                        return
                    else:
                        # Thread completed its range (reached a_max) or was skipped
                        total_checks += result.get("checks", 0)
                        # If thread completed immediately (checks=0), it was likely skipped
                        # Status_dict should already be updated by the thread
                except Exception as e:
                    print(f"Worker error: {e}", flush=True)

            # Log progress at log_interval
            if current_time - last_log_time >= log_interval:
                report_count += 1
                elapsed_mins = elapsed / 60
                remaining_mins = (max_time - elapsed) / 60
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                # Calculate total checks from status_dict
                current_total_checks = sum(
                    status.get("checks", 0) for status in status_dict.values()
                )
                checks_m = current_total_checks / 1_000_000
                rate_m = checks_m / elapsed if elapsed > 0 else 0

                print(f"\n📊 [{timestamp}] Status Update #{report_count}", flush=True)
                print(
                    f"   Elapsed: {elapsed_mins:.1f} min | Remaining: {remaining_mins:.1f} min",
                    flush=True,
                )
                print(
                    f"   Total checks: {checks_m:.2f}M | Rate: {rate_m:.2f}M/s",
                    flush=True,
                )

                # Log per-thread status - show instances in order (1, then 2), threads in order within each
                if status_dict:
                    # Group threads by instance for ordered display
                    instance_threads = {}
                    for tid in sorted(status_dict.keys()):
                        # Determine which instance this thread belongs to
                        if instance_id is not None:
                            # We're in a specific instance, so all threads belong to this instance
                            inst = instance_id
                        else:
                            # Infer instance from thread ID (assuming 4 threads per instance)
                            inst = (tid // num_threads) + 1 if num_threads > 0 else 1
                        if inst not in instance_threads:
                            instance_threads[inst] = []
                        instance_threads[inst].append(tid)

                    # Print in instance order (1, then 2), threads in order within each
                    for inst in sorted(instance_threads.keys()):
                        instance_str = f"Instance {inst}"
                        for tid in sorted(instance_threads[inst]):
                            status = status_dict[tid]
                            # Standardized naming for comparison with Interpolation:
                            # position = current 'a' value (position in search space)
                            # position_cycles = count of distinct 'a' values processed
                            # iterations = total checks/iterations performed
                            position = status.get("a", "N/A")
                            position_cycles = status.get("a_count", 0)
                            iterations = status.get("checks", 0)
                            print(
                                f"   {instance_str} | Thread {tid} | position={position} | "
                                f"position_cycles={position_cycles:,} | iterations={iterations:,}",
                                flush=True,
                            )

                last_log_time = current_time

            # Sleep briefly to avoid busy-waiting
            time.sleep(0.1)

    finally:
        # Cancel all remaining futures before shutdown
        if executor:
            # Cancel all running futures first
            if futures:
                for future in list(futures.keys()):
                    if not future.done():
                        try:
                            future.cancel()
                        except Exception:
                            pass
            # Shutdown executor - use wait=False to avoid blocking
            # The processes will be cleaned up by the OS when the main process exits
            try:
                executor.shutdown(wait=False, cancel_futures=True)
            except Exception:
                pass
            # For ProcessPoolExecutor, we need to ensure processes are terminated
            # Interpolation uses ThreadPoolExecutor which terminates faster
            # Collect process PIDs before shutdown for reliable cleanup
            process_pids_to_kill = []
            try:
                if hasattr(executor, "_processes"):
                    for process in executor._processes.values():
                        if (
                            process.is_alive()
                            and hasattr(process, "pid")
                            and process.pid
                        ):
                            process_pids_to_kill.append(process.pid)
            except Exception:
                pass

            # Give processes a brief moment to terminate gracefully after shutdown
            time.sleep(0.2)

            # Force kill processes by PID if they're still running
            # This is more reliable than relying on ProcessPoolExecutor's cleanup
            for pid in process_pids_to_kill:
                try:
                    # Check if process is still alive (signal 0 just checks existence)
                    os.kill(pid, 0)
                    # Process exists, send SIGTERM for graceful termination
                    os.kill(pid, signal.SIGTERM)
                except (ProcessLookupError, OSError):
                    # Process already dead, ignore
                    pass
                except Exception:
                    pass

            # Brief wait for SIGTERM to take effect
            time.sleep(0.1)

            # Force kill any remaining processes with SIGKILL
            for pid in process_pids_to_kill:
                try:
                    os.kill(pid, 0)  # Check if still alive
                    os.kill(pid, signal.SIGKILL)
                except (ProcessLookupError, OSError):
                    # Process already dead, ignore
                    pass
                except Exception:
                    pass

            # Clear executor reference
            executor = None

        # Shutdown the Manager to clean up shared resources
        # This is critical to prevent hangs from multiprocessing cleanup
        try:
            manager.shutdown()
        except Exception:
            pass

    elapsed = time.time() - start_time
    # Get final checks count from status_dict (more accurate than total_checks)
    final_total_checks = sum(status.get("checks", 0) for status in status_dict.values())
    if final_total_checks == 0:
        # Fallback to total_checks if status_dict is empty
        final_total_checks = total_checks
    checks_m = final_total_checks / 1_000_000
    rate_m = checks_m / elapsed if elapsed > 0 else 0
    print(
        f"\n⏱️  Completed: {elapsed:.2f}s | Checks: {checks_m:.2f}M | Rate: {rate_m:.2f}M/s",
        flush=True,
    )

    # Print final thread summary with progress metrics (simplified: only positions covered, progress%, est_completion in years)
    if status_dict and len(a_starts) > 0 and len(a_maxes) > 0:
        print(f"\n📊 Final Thread Summary:", flush=True)
        # Group threads by instance for ordered display
        # Instance 1: threads 0-3, Instance 2: threads 4-7
        instance_threads = {}
        for tid in sorted(status_dict.keys()):
            # Determine which instance this thread belongs to
            if instance_id is not None:
                # We're in a specific instance, so all threads belong to this instance
                inst = instance_id
            else:
                # Infer instance from thread ID (assuming 4 threads per instance)
                inst = (tid // num_threads) + 1 if num_threads > 0 else 1
            if inst not in instance_threads:
                instance_threads[inst] = []
            instance_threads[inst].append(tid)

        # Print in instance order (1, then 2)
        for inst in sorted(instance_threads.keys()):
            instance_str = f"Instance {inst}"
            for tid in sorted(instance_threads[inst]):
                status = status_dict[tid]
                position = status.get("a", "N/A")

                # Calculate progress metrics
                position_covered = 0
                percent_covered = 0.0
                est_years_str = "N/A"

                if position != "N/A" and isinstance(position, int):
                    # Find the thread's original range
                    thread_idx = tid % num_threads if instance_id is not None else tid
                    if thread_idx < len(a_starts) and thread_idx < len(a_maxes):
                        a_start = a_starts[thread_idx]
                        a_max = a_maxes[thread_idx]
                        position_range = a_max - a_start
                        if position_range > 0:
                            position_covered = position - a_start
                            percent_covered = (position_covered / position_range) * 100

                            # Estimate time to complete based on progress rate (years only)
                            if elapsed > 0 and position_covered > 0:
                                # Rate: positions per second
                                position_rate = position_covered / elapsed
                                remaining_positions = position_range - position_covered
                                if position_rate > 0:
                                    est_seconds = remaining_positions / position_rate
                                    est_days = est_seconds / 86400
                                    est_years = est_days / 365.25
                                    est_years_str = f"{est_years:.2f} years"

                print(
                    f"   {instance_str} | Thread {tid} | positions_covered={position_covered:,} | "
                    f"progress={percent_covered:.8f}% | est_completion={est_years_str}",
                    flush=True,
                )

    print(f"\nCould not factor within iteration limit.", flush=True)
    print(
        f"This is expected for RSA numbers - they require specialized algorithms.",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Fermat Factorization using Prime Triangle optimization"
    )
    parser.add_argument(
        "-n",
        "--number",
        type=str,  # Changed to str to support very large numbers
        help="Single number to factor",
    )
    parser.add_argument(
        "--start", type=int, default=25, help="Start of range to analyze"
    )
    parser.add_argument("--end", type=int, default=500, help="End of range to analyze")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Show detailed output"
    )
    parser.add_argument(
        "--csv",
        type=str,
        default="data/mod_row_bin_hex_lookup.csv",
        help="Path to mod-16 pattern lookup CSV",
    )
    parser.add_argument(
        "--list-rsa", action="store_true", help="List available RSA challenge numbers"
    )
    parser.add_argument(
        "--rsa", type=str, help="Attempt to factor an RSA number (e.g., RSA-100)"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="Timeout in seconds for RSA factoring attempts",
    )
    parser.add_argument(
        "-t",
        "--threads",
        type=int,
        default=1,
        choices=[1, 2, 4, 8, 16, 32],
        help="Number of parallel processes (1, 2, 4, 8, 16, or 32, default: 1). Recommended: 4-8 for optimal performance.",
    )
    parser.add_argument(
        "--log-interval",
        type=int,
        default=300,
        help="Status log interval in seconds (default: 300 = 5 minutes)",
    )

    args = parser.parse_args()

    # Load patterns
    patterns = load_mod16_patterns(args.csv)
    if patterns:
        print(f"Loaded {len(patterns)} mod-16 patterns from {args.csv}")
    else:
        print("Warning: Could not load patterns, using default (all squares)")

    if args.list_rsa:
        list_rsa_numbers()
    elif args.rsa:
        try_rsa_factor(
            args.rsa, args.timeout, patterns, args.threads, args.log_interval
        )
    elif args.number:
        # Convert string to int (supports very large numbers)
        n = int(args.number)
        demo_single(n, patterns)
    else:
        analyze_range(args.start, args.end, patterns, args.verbose)


if __name__ == "__main__":
    main()
