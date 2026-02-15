#!/usr/bin/env python3
"""
Estimate factorization time for RSA numbers using Fermat or Interpolation methods.

Given known factors, estimates:
- Number of iterations/computations needed
- Processing time based on batch configuration
- Outputs estimates in hours/days
"""

import sys
import csv
import argparse
import math
from pathlib import Path
from typing import Dict, Tuple, Optional
from datetime import timedelta


def get_fermat_params(n: int, f_1: int, f_2: int) -> Dict:
    """Calculate Fermat method parameters from known factors.

    For Fermat: n = a² - b² = (a-b)(a+b)
    So: a = (f_1 + f_2) / 2, b = (f_2 - f_1) / 2
    Note: We assume f_1 < f_2 (smaller factor first)

    Args:
        n: The composite number
        f_1: First factor (should be smaller, a - b)
        f_2: Second factor (should be larger, a + b)

    Returns:
        Dictionary with a, b, row, s_index, and estimated checks
    """
    # Ensure f_1 < f_2
    if f_1 > f_2:
        f_1, f_2 = f_2, f_1

    # Calculate a and b
    a = (f_1 + f_2) // 2
    b = (f_2 - f_1) // 2

    # Verify: n = a² - b²
    assert a * a - b * b == n, f"Invalid factors: {f_1} × {f_2} != {n}"

    # Calculate starting row (ceil(sqrt(n)))
    # For very large numbers, use approximation
    if n < 2**200:
        row = math.ceil(math.sqrt(n))
    else:
        # For RSA-100 scale, use Newton's method approximation
        # Start with bit_length approximation
        row = 1 << (n.bit_length() // 2)
        # Refine using Newton's method (limit iterations to avoid timeout)
        max_iter = 100
        iter_count = 0
        # Newton's method: x_new = (x + n/x) / 2
        while iter_count < max_iter:
            row_new = (row + n // row) // 2
            if row_new >= row:
                break
            row = row_new
            iter_count += 1
        # Ensure row² >= n (ceil)
        while row * row < n:
            row += 1
            if iter_count > max_iter * 2:  # Safety limit
                break

    # Calculate s_index (how many squares to check)
    # In Fermat's method: we check squares starting at row²
    # We're looking for a² where a² - n = b²
    # So a² = n + b², which means a >= sqrt(n) = row (approximately)
    # Actually, a should be >= row because we start checking from row²

    # For RSA numbers, a is typically close to sqrt(n) but slightly larger
    # If a < row, it means factors are extremely close (unlikely for RSA)
    # In that case, we'd find it almost immediately (s_index = 0 or 1)

    if a < row:
        # Factors are very close - would be found almost immediately
        # But this is unlikely for RSA numbers, so log a warning
        s_index_raw = 1  # Check at least one square
    else:
        # Normal case: a >= row
        # s_index = (a - row) / 2 (approximately, since we increment by 2)
        # But actually, we check every valid pattern index, not every 2
        # So s_index is more like (a - row) for the pattern indices
        s_index_raw = a - row

    # With pattern filtering, we only check ~1-2 indices per cycle of 8
    # So actual checks ≈ s_index_raw / 4 (conservative estimate)
    # But for very large numbers, pattern filtering is less effective
    # Minimum 1 check (we always check at least the first square)
    estimated_checks = max(1, s_index_raw // 4)

    return {
        "a": a,
        "b": b,
        "row": row,
        "s_index": s_index_raw,
        "estimated_checks": estimated_checks,
    }


def get_interpolation_params(n: int, f_1: int, f_2: int) -> Dict:
    """Calculate Interpolation method parameters from known factors.

    For Interpolation: f_1 = h (height), f_2 = n/h (average row length)

    Args:
        n: The composite number
        f_1: First factor (height)
        f_2: Second factor (average row length)

    Returns:
        Dictionary with initial state and estimated iterations
    """
    # Calculate initial row and gap
    # For very large numbers, use approximation
    if n < 2**200:
        row = math.ceil(math.sqrt(n))
        gap = row * row - n
    else:
        # For RSA-100 scale, approximate: row ≈ sqrt(n)
        # Use bit_length approximation: sqrt(n) ≈ 2^(bit_length/2)
        row = 1 << (n.bit_length() // 2)
        # Adjust to get ceil
        while row * row < n:
            row += 1
        gap = row * row - n

    # Step 1: Remove x = ceil(sqrt(gap)) rows from top
    if gap > 0:
        x = math.ceil(math.sqrt(gap))
    else:
        x = 0

    # Initial trapezoid state
    r_t_start = x + 1
    r_b_start = row
    h_start = row - x
    t_start = r_b_start**2 - (r_t_start - 1) ** 2

    # Target height is f_1
    target_h = f_1

    # Estimate iterations
    # The algorithm needs to adjust from h_start to target_h
    # Each iteration typically adjusts by 1 row
    # Rough estimate: iterations ≈ |h_start - target_h| + |t_start - n| / (average_row_length)

    height_diff = abs(h_start - target_h)
    tiles_diff = abs(t_start - n)

    # Average row length in the trapezoid
    avg_row_length = (
        (2 * r_t_start - 1 + 2 * r_b_start - 1) // 2
        if r_t_start <= r_b_start
        else n // target_h
    )

    # Rough estimate: each iteration adjusts ~1 row or ~avg_row_length tiles
    # Use the larger of height_diff or tiles_diff/avg_row_length
    estimated_iterations = max(
        height_diff * 2,  # Height adjustments (add/remove rows)
        tiles_diff // max(avg_row_length, 1),  # Tile adjustments
    )

    # Add some overhead for convergence
    estimated_iterations = int(estimated_iterations * 1.5)

    return {
        "row": row,
        "gap": gap,
        "x": x,
        "r_t_start": r_t_start,
        "r_b_start": r_b_start,
        "h_start": h_start,
        "t_start": t_start,
        "target_h": target_h,
        "height_diff": height_diff,
        "tiles_diff": tiles_diff,
        "estimated_iterations": estimated_iterations,
    }


def estimate_fermat_time(
    n: int,
    f_1: int,
    f_2: int,
    instances: int = 1,
    threads_per_instance: int = 1,
    checks_per_second: Optional[float] = None,
) -> Dict:
    """Estimate Fermat factorization time.

    Args:
        n: The composite number
        f_1: First factor
        f_2: Second factor
        instances: Number of concurrent instances
        threads_per_instance: Threads per instance
        checks_per_second: Optional measured checks/sec (for calibration)

    Returns:
        Dictionary with time estimates
    """
    params = get_fermat_params(n, f_1, f_2)

    # Estimate checks per second
    # Based on benchmarking and RSA-100 attempts:
    # - Small numbers (< 20 digits): ~1M-10M checks/sec per thread
    # - Medium numbers (20-50 digits): ~100K-1M checks/sec per thread
    # - Large numbers (50-100 digits): ~1K-100K checks/sec per thread
    # - RSA-100 (100 digits): ~100-1000 checks/sec per thread (very slow big int ops)
    if checks_per_second is None:
        # Rough estimate based on number size
        num_digits = len(str(n))
        if num_digits < 10:
            base_checks_per_sec_per_thread = 10_000_000
        elif num_digits < 20:
            base_checks_per_sec_per_thread = 1_000_000
        elif num_digits < 50:
            base_checks_per_sec_per_thread = 100_000
        elif num_digits < 100:
            base_checks_per_sec_per_thread = 10_000
        else:
            # RSA-100+ scale: very slow due to big integer operations
            # Conservative estimate: 100-1000 checks/sec per thread
            base_checks_per_sec_per_thread = 500

        # Adjust for threading (Fermat scales well up to 4-8 threads)
        # Efficiency: 1 thread = 100%, 2 threads = 200%, 4 threads = 400%, 8 threads = 600%
        thread_efficiency = {
            1: 1.0,
            2: 2.0,
            4: 4.0,
            8: 5.5,
            16: 6.0,
        }.get(threads_per_instance, min(threads_per_instance * 0.4, 6.0))

        checks_per_second = (
            base_checks_per_sec_per_thread * thread_efficiency * instances
        )
    else:
        # Use provided calibration
        checks_per_second = checks_per_second * threads_per_instance * instances

    # Total checks needed
    total_checks = params["estimated_checks"]

    # Estimate time
    if checks_per_second > 0:
        estimated_seconds = total_checks / checks_per_second
    else:
        estimated_seconds = float("inf")

    return {
        **params,
        "instances": instances,
        "threads_per_instance": threads_per_instance,
        "total_threads": instances * threads_per_instance,
        "checks_per_second": checks_per_second,
        "total_checks": total_checks,
        "estimated_seconds": estimated_seconds,
        "estimated_hours": estimated_seconds / 3600,
        "estimated_days": estimated_seconds / 86400,
    }


def estimate_interpolation_time(
    n: int,
    f_1: int,
    f_2: int,
    instances: int = 1,
    threads_per_instance: int = 1,
    iterations_per_second: Optional[float] = None,
) -> Dict:
    """Estimate Interpolation factorization time.

    Args:
        n: The composite number
        f_1: First factor (height)
        f_2: Second factor
        instances: Number of concurrent instances
        threads_per_instance: Threads per instance
        iterations_per_second: Optional measured iterations/sec (for calibration)

    Returns:
        Dictionary with time estimates
    """
    params = get_interpolation_params(n, f_1, f_2)

    # Estimate iterations per second
    # Based on benchmarking:
    # - Small numbers (< 20 digits): ~10K-100K iterations/sec per thread
    # - Medium numbers (20-50 digits): ~1K-10K iterations/sec per thread
    # - Large numbers (50-100 digits): ~100-1K iterations/sec per thread
    # - RSA-100 (100 digits): ~10-100 iterations/sec per thread
    if iterations_per_second is None:
        # Rough estimate based on number size
        num_digits = len(str(n))
        if num_digits < 10:
            base_iterations_per_sec_per_thread = 100_000
        elif num_digits < 20:
            base_iterations_per_sec_per_thread = 10_000
        elif num_digits < 50:
            base_iterations_per_sec_per_thread = 1_000
        elif num_digits < 100:
            base_iterations_per_sec_per_thread = 100
        else:
            # RSA-100+ scale: very slow due to big integer operations
            base_iterations_per_sec_per_thread = 50

        # Adjust for threading (Interpolation scales poorly, best at 2 threads)
        # Efficiency: 1 thread = 100%, 2 threads = 185%, 4 threads = 186%
        thread_efficiency = {
            1: 1.0,
            2: 1.85,
            4: 1.86,
            8: 1.82,
            16: 1.89,
        }.get(threads_per_instance, min(1.0 + threads_per_instance * 0.1, 2.0))

        iterations_per_second = (
            base_iterations_per_sec_per_thread * thread_efficiency * instances
        )
    else:
        # Use provided calibration
        iterations_per_second = iterations_per_second * thread_efficiency * instances

    # Total iterations needed
    total_iterations = params["estimated_iterations"]

    # Estimate time
    if iterations_per_second > 0:
        estimated_seconds = total_iterations / iterations_per_second
    else:
        estimated_seconds = float("inf")

    return {
        **params,
        "instances": instances,
        "threads_per_instance": threads_per_instance,
        "total_threads": instances * threads_per_instance,
        "iterations_per_second": iterations_per_second,
        "total_iterations": total_iterations,
        "estimated_seconds": estimated_seconds,
        "estimated_hours": estimated_seconds / 3600,
        "estimated_days": estimated_seconds / 86400,
    }


def format_time(seconds: float) -> str:
    """Format time in a human-readable way."""
    if seconds == float("inf"):
        return "∞ (infeasible)"

    if seconds < 60:
        return f"{seconds:.1f} seconds"
    elif seconds < 3600:
        return f"{seconds/60:.1f} minutes"
    elif seconds < 86400:
        return f"{seconds/3600:.1f} hours"
    else:
        days = seconds / 86400
        hours = (seconds % 86400) / 3600
        if hours < 1:
            return f"{days:.1f} days"
        else:
            return f"{days:.0f} days, {hours:.0f} hours"


def print_estimate(method: str, estimate: Dict, n: int):
    """Print formatted estimate."""
    print(f"\n{'='*80}")
    print(f"{method.upper()} METHOD ESTIMATE")
    print(f"{'='*80}")
    print(f"Number: {n}")
    print(f"Digits: {len(str(n))}")

    if method == "fermat":
        print(f"\nFermat Parameters:")
        print(f"  a = {estimate['a']:,}")
        print(f"  b = {estimate['b']:,}")
        print(f"  Starting row: {estimate['row']:,}")
        print(f"  s_index (squares to check): {estimate['s_index']:,}")
        print(f"  Estimated checks: {estimate['total_checks']:,}")

        print(f"\nConfiguration:")
        print(f"  Instances: {estimate['instances']}")
        print(f"  Threads per instance: {estimate['threads_per_instance']}")
        print(f"  Total threads: {estimate['total_threads']}")
        print(f"  Estimated checks/sec: {estimate['checks_per_second']:.1f}")

        print(f"\nTime Estimate:")
        print(f"  {format_time(estimate['estimated_seconds'])}")
        print(
            f"  ({estimate['estimated_hours']:.2f} hours, {estimate['estimated_days']:.2f} days)"
        )
    else:  # interpolation
        print(f"\nInterpolation Parameters:")
        print(f"  Starting row: {estimate['row']:,}")
        print(f"  Gap: {estimate['gap']:,}")
        print(f"  Initial height: {estimate['h_start']:,}")
        print(f"  Target height: {estimate['target_h']:,}")
        print(f"  Height difference: {estimate['height_diff']:,}")
        print(f"  Tiles difference: {estimate['tiles_diff']:,}")
        print(f"  Estimated iterations: {estimate['total_iterations']:,}")

        print(f"\nConfiguration:")
        print(f"  Instances: {estimate['instances']}")
        print(f"  Threads per instance: {estimate['threads_per_instance']}")
        print(f"  Total threads: {estimate['total_threads']}")
        print(f"  Estimated iterations/sec: {estimate['iterations_per_second']:.1f}")

        print(f"\nTime Estimate:")
        print(f"  {format_time(estimate['estimated_seconds'])}")
        print(
            f"  ({estimate['estimated_hours']:.2f} hours, {estimate['estimated_days']:.2f} days)"
        )


def main():
    import signal

    def timeout_handler(signum, frame):
        raise TimeoutError("Estimation calculation timed out")

    parser = argparse.ArgumentParser(
        description="Estimate factorization time for RSA numbers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Timeout in seconds for estimation calculations (default: 30)",
    )
    parser.add_argument(
        "--input",
        type=str,
        default="fermat_factorization/data/rsa_numbers.csv",
        help="Input CSV file with RSA numbers and factors",
    )
    parser.add_argument(
        "--method",
        type=str,
        choices=["fermat", "interpolation", "both"],
        default="both",
        help="Method to estimate (default: both)",
    )
    parser.add_argument(
        "--instances",
        type=int,
        default=2,
        help="Number of concurrent instances (default: 2)",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=4,
        help="Threads per instance (default: 4 for Fermat, 2 for Interpolation)",
    )
    parser.add_argument(
        "--fermat-threads",
        type=int,
        default=4,
        help="Threads per instance for Fermat (default: 4)",
    )
    parser.add_argument(
        "--interp-threads",
        type=int,
        default=2,
        help="Threads per instance for Interpolation (default: 2)",
    )
    parser.add_argument(
        "--calibrate",
        action="store_true",
        help="Use calibration from actual benchmark results",
    )

    args = parser.parse_args()

    # Set timeout for calculations
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(args.timeout)

    try:
        # Load RSA numbers
        input_path = Path(__file__).parent.parent / args.input
        if not input_path.exists():
            print(f"Error: Input file not found: {input_path}")
            sys.exit(1)

        print(f"Loading RSA numbers from {input_path}...")
        rsa_numbers = []
        with open(input_path, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Skip rows without factors (unknown factorizations)
                if not row.get("f_1") or not row.get("f_2"):
                    continue
                try:
                    rsa_numbers.append(
                        {
                            "name": row.get("name", row.get("rsa", "RSA")),
                            "n": int(row["n"]),
                            "f_1": int(row["f_1"]),
                            "f_2": int(row["f_2"]),
                        }
                    )
                except (ValueError, KeyError) as e:
                    print(f"Warning: Skipping row due to error: {e}")
                    continue

        print(f"Loaded {len(rsa_numbers)} RSA number(s)\n")

        for rsa in rsa_numbers:
            n = rsa["n"]
            f_1 = rsa["f_1"]
            f_2 = rsa["f_2"]
            name = rsa["name"]

            print(f"\n{'='*80}")
            print(f"{name}: {n}")
            print(f"{'='*80}")
            print(f"Factors: {f_1} × {f_2} = {n}")
            print(f"Digits: {len(str(n))}")

            # Calculate a and b for reference (ensure f_1 < f_2)
            if f_1 > f_2:
                f_1, f_2 = f_2, f_1
            a = (f_1 + f_2) // 2
            b = (f_2 - f_1) // 2
            print(f"Fermat form: a={a:,}, b={b:,} (n = a² - b²)")

            if args.method in ["fermat", "both"]:
                estimate = estimate_fermat_time(
                    n,
                    f_1,
                    f_2,
                    instances=args.instances,
                    threads_per_instance=args.fermat_threads,
                )
                print_estimate("fermat", estimate, n)

            if args.method in ["interpolation", "both"]:
                estimate = estimate_interpolation_time(
                    n,
                    f_1,
                    f_2,
                    instances=args.instances,
                    threads_per_instance=args.interp_threads,
                )
                print_estimate("interpolation", estimate, n)

            # Comparison
            if args.method == "both":
                fermat_est = estimate_fermat_time(
                    n,
                    f_1,
                    f_2,
                    instances=args.instances,
                    threads_per_instance=args.fermat_threads,
                )
                interp_est = estimate_interpolation_time(
                    n,
                    f_1,
                    f_2,
                    instances=args.instances,
                    threads_per_instance=args.interp_threads,
                )

                print(f"\n{'='*80}")
                print("COMPARISON")
                print(f"{'='*80}")
                print(f"Fermat:    {format_time(fermat_est['estimated_seconds'])}")
                print(f"Interpolation: {format_time(interp_est['estimated_seconds'])}")

                if fermat_est["estimated_seconds"] < interp_est["estimated_seconds"]:
                    ratio = (
                        interp_est["estimated_seconds"]
                        / fermat_est["estimated_seconds"]
                    )
                    print(f"\nFermat is estimated to be {ratio:.1f}x faster")
                else:
                    ratio = (
                        fermat_est["estimated_seconds"]
                        / interp_est["estimated_seconds"]
                    )
                    print(f"\nInterpolation is estimated to be {ratio:.1f}x faster")

    except TimeoutError:
        print(f"\n⚠️  Estimation calculation timed out after {args.timeout} seconds")
        print("   This may happen for very large numbers. Try increasing --timeout")
        sys.exit(1)
    finally:
        signal.alarm(0)  # Cancel timeout


if __name__ == "__main__":
    main()
