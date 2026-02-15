#!/usr/bin/env python3
"""
Benchmark comparison of Fermat and Trapezoid Interpolation factorization methods.

Tests both methods on semiprimes with different factor ratios and sizes.
"""

import csv
import sys
import time
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent / "fermat_factorization"))
sys.path.insert(0, str(Path(__file__).parent.parent / "trapezoid_interpolation"))

try:
    from fermat_factor import fermat_factor, load_mod16_patterns
    from interpolation_factor import interpolate_factors
except ImportError as e:
    print(f"Error importing factorization modules: {e}")
    print("Make sure you're running from the benchmarks directory")
    sys.exit(1)


def benchmark_fermat(
    n: int,
    patterns: dict,
    timeout: float = 60.0,
    num_threads: int = 1,
    verbose: bool = False,
) -> Dict:
    """Benchmark Fermat factorization method.

    Updated to use dynamic max_squares and multithreading support.
    """
    start_time = time.time()

    try:
        # Dynamic max_squares based on number size
        # For benchmarking, use reasonable defaults (timeout will limit if needed)
        num_digits = len(str(n))
        if num_digits > 20:
            max_squares = 1_000_000_000  # Very large numbers
        elif num_digits > 10:
            max_squares = 1_000_000  # Medium numbers
        else:
            max_squares = 10000  # Small numbers

        result = fermat_factor(
            n,
            max_squares=max_squares,
            patterns=patterns,
            verbose=verbose,
            num_threads=num_threads,
        )
        elapsed = time.time() - start_time

        if result and result.get("f_1") and result.get("f_2"):
            return {
                "success": True,
                "time": elapsed,
                "f_1": result["f_1"],
                "f_2": result["f_2"],
                "checks": result.get("checks", 0),
                "s_index": result.get("s_index"),
            }
        else:
            return {
                "success": False,
                "time": elapsed,
                "f_1": None,
                "f_2": None,
                "checks": result.get("checks", 0) if result else 0,
                "s_index": None,
            }
    except Exception as e:
        elapsed = time.time() - start_time
        return {
            "success": False,
            "time": elapsed,
            "error": str(e),
            "f_1": None,
            "f_2": None,
            "checks": 0,
            "s_index": None,
        }


def benchmark_interpolation(
    n: int,
    timeout: float = 60.0,
    num_threads: int = 1,
    verbose: bool = False,
) -> Dict:
    """Benchmark Trapezoid Interpolation factorization method."""
    start_time = time.time()

    try:
        result = interpolate_factors(
            n,
            verbose=verbose,
            timeout=timeout,
            num_threads=num_threads,
        )
        elapsed = time.time() - start_time

        if result:
            f_1, f_2, iterations = result
            return {
                "success": True,
                "time": elapsed,
                "f_1": f_1,
                "f_2": f_2,
                "iterations": iterations,
            }
        else:
            return {
                "success": False,
                "time": elapsed,
                "f_1": None,
                "f_2": None,
                "iterations": 0,
            }
    except Exception as e:
        elapsed = time.time() - start_time
        return {
            "success": False,
            "time": elapsed,
            "error": str(e),
            "f_1": None,
            "f_2": None,
            "iterations": 0,
        }


def run_benchmark(
    test_cases: List[Dict],
    timeout: float = 60.0,
    fermat_threads: int = 1,
    interpolation_threads: int = 1,
    use_batch: bool = False,
    verbose: bool = False,
) -> List[Dict]:
    """Run benchmarks on a list of test cases.

    Args:
        test_cases: List of test cases with 'n' field
        timeout: Timeout per test case in seconds
        fermat_threads: Number of threads for Fermat method
        interpolation_threads: Number of threads for Interpolation method
        use_batch: If True, use batch_factor.py for better isolation
        verbose: Verbose output
    """

    # Load Fermat patterns
    pattern_path = (
        Path(__file__).parent.parent
        / "fermat_factorization"
        / "data"
        / "mod_row_bin_hex_lookup.csv"
    )
    patterns = load_mod16_patterns(str(pattern_path))
    if not patterns:
        print("Warning: Could not load mod-16 patterns, using defaults")

    results = []

    print(f"\n{'='*80}")
    print(f"Benchmarking {len(test_cases)} semiprimes")
    print(
        f"Timeout: {timeout}s | Fermat threads: {fermat_threads} | Interpolation threads: {interpolation_threads}"
    )
    if use_batch:
        print("Using batch processing for better isolation")
    print(f"{'='*80}\n")

    for i, test_case in enumerate(test_cases, 1):
        n = test_case["n"]
        f_1_expected = test_case["f_1"]
        f_2_expected = test_case["f_2"]
        ratio = test_case["ratio"]
        n_mod_6 = test_case["n_mod_6"]
        digits = test_case.get("digits", len(str(n)))

        print(
            f"[{i}/{len(test_cases)}] n={n} (digits={digits}, ratio={ratio:.2f}, mod6={n_mod_6})"
        )

        # Benchmark Fermat
        print("  Fermat: ", end="", flush=True)
        fermat_result = benchmark_fermat(n, patterns, timeout, fermat_threads, verbose)

        if fermat_result["success"]:
            print(
                f"✓ {fermat_result['time']:.3f}s (checks: {fermat_result['checks']:,}, s_idx: {fermat_result['s_index']})"
            )
            # Verify correctness
            if fermat_result["f_1"] * fermat_result["f_2"] != n:
                print(f"    ERROR: Incorrect factorization!")
                fermat_result["success"] = False
        else:
            print(f"✗ {fermat_result['time']:.3f}s")
            if "error" in fermat_result:
                print(f"    Error: {fermat_result['error']}")

        # Benchmark Interpolation
        print("  Interpolation: ", end="", flush=True)
        interp_result = benchmark_interpolation(
            n, timeout, interpolation_threads, verbose
        )

        if interp_result["success"]:
            print(
                f"✓ {interp_result['time']:.3f}s (iterations: {interp_result['iterations']:,})"
            )
            # Verify correctness
            if interp_result["f_1"] * interp_result["f_2"] != n:
                print(f"    ERROR: Incorrect factorization!")
                interp_result["success"] = False
        else:
            print(f"✗ {interp_result['time']:.3f}s")
            if "error" in interp_result:
                print(f"    Error: {interp_result['error']}")

        # Determine winner
        winner = None
        if fermat_result["success"] and interp_result["success"]:
            if fermat_result["time"] < interp_result["time"]:
                winner = "Fermat"
            elif interp_result["time"] < fermat_result["time"]:
                winner = "Interpolation"
            else:
                winner = "Tie"
        elif fermat_result["success"]:
            winner = "Fermat"
        elif interp_result["success"]:
            winner = "Interpolation"

        if winner:
            print(f"  Winner: {winner}")

        # Store result
        results.append(
            {
                "n": n,
                "f_1": f_1_expected,
                "f_2": f_2_expected,
                "ratio": ratio,
                "n_mod_6": n_mod_6,
                "digits": digits,
                "fermat_success": fermat_result["success"],
                "fermat_time": fermat_result["time"],
                "fermat_checks": fermat_result.get("checks", 0),
                "fermat_s_index": fermat_result.get("s_index"),
                "interp_success": interp_result["success"],
                "interp_time": interp_result["time"],
                "interp_iterations": interp_result.get("iterations", 0),
                "winner": winner,
            }
        )

        print()

    return results


def save_results(results: List[Dict], output_file: str):
    """Save benchmark results to CSV."""
    with open(output_file, "w", newline="") as f:
        fieldnames = [
            "n",
            "f_1",
            "f_2",
            "ratio",
            "n_mod_6",
            "digits",
            "fermat_success",
            "fermat_time",
            "fermat_checks",
            "fermat_s_index",
            "interp_success",
            "interp_time",
            "interp_iterations",
            "winner",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\n✓ Results saved to {output_file}")


def print_summary(results: List[Dict]):
    """Print summary statistics."""
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}\n")

    total = len(results)
    fermat_success = sum(1 for r in results if r["fermat_success"])
    interp_success = sum(1 for r in results if r["interp_success"])

    print(f"Total test cases: {total}")
    print(f"Fermat success: {fermat_success}/{total} ({100*fermat_success/total:.1f}%)")
    print(
        f"Interpolation success: {interp_success}/{total} ({100*interp_success/total:.1f}%)"
    )

    # Compare successful cases
    both_success = [r for r in results if r["fermat_success"] and r["interp_success"]]

    if both_success:
        print(f"\nBoth methods succeeded: {len(both_success)} cases")

        fermat_times = [r["fermat_time"] for r in both_success]
        interp_times = [r["interp_time"] for r in both_success]

        print(f"\nFermat (successful cases):")
        print(f"  Mean time: {sum(fermat_times)/len(fermat_times):.3f}s")
        print(f"  Min time: {min(fermat_times):.3f}s")
        print(f"  Max time: {max(fermat_times):.3f}s")
        print(f"  Total checks: {sum(r['fermat_checks'] for r in both_success):,}")

        print(f"\nInterpolation (successful cases):")
        print(f"  Mean time: {sum(interp_times)/len(interp_times):.3f}s")
        print(f"  Min time: {min(interp_times):.3f}s")
        print(f"  Max time: {max(interp_times):.3f}s")
        print(
            f"  Total iterations: {sum(r['interp_iterations'] for r in both_success):,}"
        )

        # Count winners
        fermat_wins = sum(1 for r in both_success if r["winner"] == "Fermat")
        interp_wins = sum(1 for r in both_success if r["winner"] == "Interpolation")
        ties = sum(1 for r in both_success if r["winner"] == "Tie")

        print(f"\nWinners:")
        print(f"  Fermat: {fermat_wins}")
        print(f"  Interpolation: {interp_wins}")
        print(f"  Tie: {ties}")

        # Speedup analysis
        speedups = []
        for r in both_success:
            if r["interp_time"] > 0:
                speedup = r["fermat_time"] / r["interp_time"]
                speedups.append((r["n"], speedup))

        if speedups:
            speedups.sort(key=lambda x: x[1])
            print(
                f"\nLargest Fermat speedup: {speedups[-1][1]:.2f}x (n={speedups[-1][0]})"
            )
            speedups.sort(key=lambda x: 1 / x[1])
            print(
                f"Largest Interpolation speedup: {speedups[-1][1]:.2f}x (n={speedups[-1][0]})"
            )


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark Fermat vs Trapezoid Interpolation factorization"
    )
    parser.add_argument(
        "--input",
        type=str,
        default="data/semiprimes.csv",
        help="Input CSV file with test cases",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output CSV file for results (default: results/benchmark_YYYYMMDD_HHMMSS.csv)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="Timeout per test case in seconds (default: 60)",
    )
    parser.add_argument(
        "--fermat-threads",
        type=int,
        default=1,
        choices=[1, 2, 4, 8, 16, 32],
        help="Number of threads for Fermat method (default: 1, recommended: 4-8)",
    )
    parser.add_argument(
        "--interp-threads",
        type=int,
        default=1,
        choices=[1, 2, 4, 8, 16],
        help="Number of threads for Interpolation method (default: 1, recommended: 2)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Verbose output",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of test cases (for quick testing)",
    )

    args = parser.parse_args()

    # Load test cases
    input_path = Path(__file__).parent / args.input
    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}")
        print("Run generate_test_data.py first to create test data")
        sys.exit(1)

    print(f"Loading test cases from {input_path}...")
    test_cases = []
    with open(input_path, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            test_cases.append(
                {
                    "n": int(row["n"]),
                    "f_1": int(row["f_1"]),
                    "f_2": int(row["f_2"]),
                    "ratio": float(row["ratio"]),
                    "n_mod_6": int(row["n_mod_6"]),
                    "digits": int(row.get("digits", len(row["n"]))),
                }
            )

    if args.limit:
        test_cases = test_cases[: args.limit]
        print(f"Limited to {len(test_cases)} test cases")

    # Run benchmarks
    results = run_benchmark(
        test_cases,
        timeout=args.timeout,
        fermat_threads=args.fermat_threads,
        interpolation_threads=args.interp_threads,
        verbose=args.verbose,
    )

    # Save results
    if args.output:
        output_path = Path(__file__).parent / args.output
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = Path(__file__).parent / "results" / f"benchmark_{timestamp}.csv"
        output_path.parent.mkdir(exist_ok=True)

    save_results(results, str(output_path))

    # Print summary
    print_summary(results)


if __name__ == "__main__":
    main()
