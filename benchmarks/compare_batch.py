#!/usr/bin/env python3
"""
Compare Fermat and Interpolation methods using batch processing.

Runs both methods on the same test cases with optimal thread configurations
and compares results.
"""

import sys
import csv
import argparse
from pathlib import Path
from typing import List, Dict
from batch_factor import run_batch, load_test_cases, save_results, print_summary


def compare_methods(
    test_cases: List[Dict],
    fermat_instances: int,
    fermat_threads: int,
    interp_instances: int,
    interp_threads: int,
    timeout: Optional[float] = None,
    patterns_path: Optional[str] = None,
    log_interval: Optional[float] = None,
) -> Dict:
    """Run both methods and compare results."""
    print(f"\n{'='*80}")
    print("COMPARATIVE BATCH FACTORIZATION")
    print(f"{'='*80}\n")

    # Run Fermat
    print("Running Fermat method...")
    fermat_results = run_batch(
        test_cases,
        "fermat",
        fermat_instances,
        fermat_threads,
        timeout,
        patterns_path,
        log_interval,
    )

    print("\n" + "=" * 80 + "\n")

    # Run Interpolation
    print("Running Interpolation method...")
    interp_results = run_batch(
        test_cases,
        "interpolation",
        interp_instances,
        interp_threads,
        timeout,
        None,  # patterns_path not needed for interpolation
        log_interval,
    )

    # Combine and compare
    return {
        "fermat": fermat_results,
        "interpolation": interp_results,
        "test_cases": test_cases,
    }


def analyze_comparison(comparison: Dict):
    """Analyze and print comparison results."""
    fermat_results = comparison["fermat"]
    interp_results = comparison["interpolation"]

    print(f"\n{'='*80}")
    print("COMPARISON ANALYSIS")
    print(f"{'='*80}\n")

    # Match results by n
    fermat_by_n = {r["n"]: r for r in fermat_results}
    interp_by_n = {r["n"]: r for r in interp_results}

    both_success = []
    fermat_only = []
    interp_only = []
    both_failed = []

    for n in fermat_by_n.keys() | interp_by_n.keys():
        f = fermat_by_n.get(n, {})
        i = interp_by_n.get(n, {})

        f_success = f.get("success", False)
        i_success = i.get("success", False)

        if f_success and i_success:
            both_success.append(n)
        elif f_success:
            fermat_only.append(n)
        elif i_success:
            interp_only.append(n)
        else:
            both_failed.append(n)

    print(f"Results by method:")
    print(f"  Both succeeded: {len(both_success)}")
    print(f"  Fermat only: {len(fermat_only)}")
    print(f"  Interpolation only: {len(interp_only)}")
    print(f"  Both failed: {len(both_failed)}")

    # Compare successful cases
    if both_success:
        print(f"\nPerformance comparison ({len(both_success)} cases):")
        f_times = [fermat_by_n[n]["time"] for n in both_success]
        i_times = [interp_by_n[n]["time"] for n in both_success]

        avg_f = sum(f_times) / len(f_times)
        avg_i = sum(i_times) / len(i_times)

        print(f"  Fermat average: {avg_f:.6f}s")
        print(f"  Interpolation average: {avg_i:.6f}s")

        if avg_f > 0 and avg_i > 0:
            if avg_f < avg_i:
                speedup = avg_i / avg_f
                print(f"  Fermat is {speedup:.2f}x faster")
            else:
                speedup = avg_f / avg_i
                print(f"  Interpolation is {speedup:.2f}x faster")

        # Count winners
        f_wins = sum(
            1 for n in both_success if fermat_by_n[n]["time"] < interp_by_n[n]["time"]
        )
        i_wins = sum(
            1 for n in both_success if interp_by_n[n]["time"] < fermat_by_n[n]["time"]
        )
        ties = len(both_success) - f_wins - i_wins

        print(f"\n  Winners:")
        print(f"    Fermat: {f_wins}")
        print(f"    Interpolation: {i_wins}")
        print(f"    Tie: {ties}")


def save_comparison(comparison: Dict, output_dir: str):
    """Save comparison results to separate CSV files."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    from datetime import datetime

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Save Fermat results
    fermat_file = output_path / f"compare_fermat_{timestamp}.csv"
    save_results(comparison["fermat"], str(fermat_file))

    # Save Interpolation results
    interp_file = output_path / f"compare_interpolation_{timestamp}.csv"
    save_results(comparison["interpolation"], str(interp_file))

    # Save combined comparison
    combined_file = output_path / f"compare_combined_{timestamp}.csv"
    with open(combined_file, "w", newline="") as f:
        fieldnames = [
            "n",
            "fermat_success",
            "fermat_time",
            "fermat_f1",
            "fermat_f2",
            "fermat_threads",
            "interp_success",
            "interp_time",
            "interp_f1",
            "interp_f2",
            "interp_threads",
            "winner",
        ]

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        fermat_by_n = {r["n"]: r for r in comparison["fermat"]}
        interp_by_n = {r["n"]: r for r in comparison["interpolation"]}

        for n in sorted(set(fermat_by_n.keys()) | set(interp_by_n.keys())):
            f = fermat_by_n.get(n, {})
            i = interp_by_n.get(n, {})

            winner = None
            if f.get("success") and i.get("success"):
                if f["time"] < i["time"]:
                    winner = "fermat"
                elif i["time"] < f["time"]:
                    winner = "interpolation"
                else:
                    winner = "tie"
            elif f.get("success"):
                winner = "fermat"
            elif i.get("success"):
                winner = "interpolation"

            writer.writerow(
                {
                    "n": n,
                    "fermat_success": f.get("success", False),
                    "fermat_time": f.get("time", 0),
                    "fermat_f1": f.get("f_1", ""),
                    "fermat_f2": f.get("f_2", ""),
                    "fermat_threads": f.get("threads", 0),
                    "interp_success": i.get("success", False),
                    "interp_time": i.get("time", 0),
                    "interp_f1": i.get("f_1", ""),
                    "interp_f2": i.get("f_2", ""),
                    "interp_threads": i.get("threads", 0),
                    "winner": winner,
                }
            )

    print(f"\n✓ Comparison results saved:")
    print(f"  Fermat: {fermat_file}")
    print(f"  Interpolation: {interp_file}")
    print(f"  Combined: {combined_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Compare Fermat and Interpolation methods using batch processing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Compare with optimal thread counts (4 Fermat instances @ 4 threads, 2 Interpolation @ 2 threads)
  python compare_batch.py --input data/semiprimes.csv --fermat-instances 4 --fermat-threads 4 --interp-instances 2 --interp-threads 2

  # Quick test with specific numbers
  python compare_batch.py --numbers 209 899 995 --fermat-instances 2 --fermat-threads 4 --interp-instances 2 --interp-threads 2
        """,
    )
    parser.add_argument(
        "--input",
        type=str,
        help="Input CSV file with test cases",
    )
    parser.add_argument(
        "--numbers",
        type=int,
        nargs="+",
        help="Specific numbers to factor",
    )
    parser.add_argument(
        "--fermat-instances",
        type=int,
        default=2,
        help="Number of Fermat instances (default: 2)",
    )
    parser.add_argument(
        "--fermat-threads",
        type=int,
        default=4,
        help="Threads per Fermat instance (default: 4)",
    )
    parser.add_argument(
        "--interp-instances",
        type=int,
        default=2,
        help="Number of Interpolation instances (default: 2)",
    )
    parser.add_argument(
        "--interp-threads",
        type=int,
        default=2,
        help="Threads per Interpolation instance (default: 2)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=None,
        help="Timeout per test case in seconds",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="results",
        help="Output directory for results (default: results)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of test cases to process (for quick testing)",
    )
    parser.add_argument(
        "--log-interval",
        type=float,
        default=None,
        help="Status log interval in seconds for batch progress (default: no batch-level logging)",
    )

    args = parser.parse_args()

    # Load test cases
    test_cases = []
    if args.input:
        input_path = Path(__file__).parent / args.input
        if not input_path.exists():
            print(f"Error: Input file not found: {input_path}")
            sys.exit(1)
        test_cases = load_test_cases(str(input_path))
    elif args.numbers:
        test_cases = [{"n": n, "f_1": 0, "f_2": 0} for n in args.numbers]
    else:
        print("Error: Must provide either --input or --numbers")
        parser.print_help()
        sys.exit(1)

    if not test_cases:
        print("Error: No test cases to process")
        sys.exit(1)

    # Apply limit if specified
    if args.limit and len(test_cases) > args.limit:
        test_cases = test_cases[: args.limit]
        print(f"Limited to {len(test_cases)} test cases")

    # Set patterns path
    patterns_path = str(
        Path(__file__).parent.parent
        / "fermat_factorization"
        / "data"
        / "mod_row_bin_hex_lookup.csv"
    )

    # Run comparison
    comparison = compare_methods(
        test_cases,
        args.fermat_instances,
        args.fermat_threads,
        args.interp_instances,
        args.interp_threads,
        args.timeout,
        patterns_path,
        args.log_interval,
    )

    # Analyze
    analyze_comparison(comparison)

    # Save results
    save_comparison(comparison, args.output_dir)

    # Print individual summaries
    print(f"\n{'='*80}")
    print("FERMAT SUMMARY")
    print(f"{'='*80}")
    print_summary(comparison["fermat"])

    print(f"\n{'='*80}")
    print("INTERPOLATION SUMMARY")
    print(f"{'='*80}")
    print_summary(comparison["interpolation"])


if __name__ == "__main__":
    main()
