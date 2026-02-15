#!/usr/bin/env python3
"""
Compare results from separate batch runs.

Useful for comparing Fermat and Interpolation methods that were run
separately (e.g., overnight runs on RSA-100).
"""

import sys
import csv
import argparse
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime


def load_batch_results(csv_file: str) -> List[Dict]:
    """Load results from a batch CSV file."""
    results = []
    with open(csv_file, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            results.append(
                {
                    "n": int(row["n"]),
                    "method": row["method"],
                    "success": row.get("success", "False").lower() == "true",
                    "time": float(row.get("time", 0)),
                    "f_1": int(row.get("f_1", 0)) if row.get("f_1") else None,
                    "f_2": int(row.get("f_2", 0)) if row.get("f_2") else None,
                    "threads": int(row.get("threads", 0)),
                    "checks": int(row.get("checks", 0)) if row.get("checks") else None,
                    "iterations": (
                        int(row.get("iterations", 0)) if row.get("iterations") else None
                    ),
                    "error": row.get("error", ""),
                }
            )
    return results


def compare_results(
    fermat_file: Optional[str],
    interp_file: Optional[str],
    output_file: Optional[str] = None,
) -> Dict:
    """Compare results from separate batch runs."""
    results = {"fermat": [], "interpolation": []}

    if fermat_file:
        results["fermat"] = load_batch_results(fermat_file)
    if interp_file:
        results["interpolation"] = load_batch_results(interp_file)

    # Match by n
    fermat_by_n = {r["n"]: r for r in results["fermat"]}
    interp_by_n = {r["n"]: r for r in results["interpolation"]}

    all_n = sorted(set(fermat_by_n.keys()) | set(interp_by_n.keys()))

    comparison = []
    for n in all_n:
        f = fermat_by_n.get(n)
        i = interp_by_n.get(n)

        f_success = f.get("success", False) if f else False
        i_success = i.get("success", False) if i else False

        winner = None
        if f_success and i_success:
            if f["time"] < i["time"]:
                winner = "fermat"
            elif i["time"] < f["time"]:
                winner = "interpolation"
            else:
                winner = "tie"
        elif f_success:
            winner = "fermat"
        elif i_success:
            winner = "interpolation"

        comparison.append(
            {
                "n": n,
                "fermat_success": f_success if f else False,
                "fermat_time": f["time"] if f and f_success else None,
                "fermat_f1": f["f_1"] if f and f_success else None,
                "fermat_f2": f["f_2"] if f and f_success else None,
                "fermat_threads": f["threads"] if f else None,
                "fermat_checks": f.get("checks") if f else None,
                "fermat_error": f.get("error", "") if f and not f_success else "",
                "interp_success": i_success if i else False,
                "interp_time": i["time"] if i and i_success else None,
                "interp_f1": i["f_1"] if i and i_success else None,
                "interp_f2": i["f_2"] if i and i_success else None,
                "interp_threads": i["threads"] if i else None,
                "interp_iterations": i.get("iterations") if i else None,
                "interp_error": i.get("error", "") if i and not i_success else "",
                "winner": winner,
            }
        )

    return {
        "comparison": comparison,
        "fermat_results": results["fermat"],
        "interp_results": results["interpolation"],
    }


def print_comparison(comparison_data: Dict):
    """Print comparison analysis."""
    comparison = comparison_data["comparison"]
    fermat_results = comparison_data["fermat_results"]
    interp_results = comparison_data["interp_results"]

    print(f"\n{'='*80}")
    print("COMPARISON OF SEPARATE BATCH RUNS")
    print(f"{'='*80}\n")

    # Summary
    both_success = [
        c for c in comparison if c["fermat_success"] and c["interp_success"]
    ]
    fermat_only = [
        c for c in comparison if c["fermat_success"] and not c["interp_success"]
    ]
    interp_only = [
        c for c in comparison if not c["fermat_success"] and c["interp_success"]
    ]
    both_failed = [
        c for c in comparison if not c["fermat_success"] and not c["interp_success"]
    ]

    print(f"Results Summary:")
    print(f"  Both succeeded: {len(both_success)}")
    print(f"  Fermat only: {len(fermat_only)}")
    print(f"  Interpolation only: {len(interp_only)}")
    print(f"  Both failed: {len(both_failed)}")
    print(f"  Total cases: {len(comparison)}")

    # Performance comparison
    if both_success:
        print(f"\n{'='*80}")
        print("PERFORMANCE COMPARISON (Both Methods Succeeded)")
        print(f"{'='*80}\n")

        f_times = [c["fermat_time"] for c in both_success if c["fermat_time"]]
        i_times = [c["interp_time"] for c in both_success if c["interp_time"]]

        if f_times and i_times:
            avg_f = sum(f_times) / len(f_times)
            avg_i = sum(i_times) / len(i_times)

            print(f"Timing:")
            print(f"  Fermat average: {avg_f:.6f}s")
            print(f"  Interpolation average: {avg_i:.6f}s")

            if avg_f > 0 and avg_i > 0:
                if avg_f < avg_i:
                    speedup = avg_i / avg_f
                    print(f"  → Fermat is {speedup:.2f}x faster")
                else:
                    speedup = avg_f / avg_i
                    print(f"  → Interpolation is {speedup:.2f}x faster")

        # Winners
        f_wins = sum(1 for c in both_success if c["winner"] == "fermat")
        i_wins = sum(1 for c in both_success if c["winner"] == "interpolation")
        ties = sum(1 for c in both_success if c["winner"] == "tie")

        print(f"\nWinners:")
        print(f"  Fermat: {f_wins}")
        print(f"  Interpolation: {i_wins}")
        print(f"  Tie: {ties}")

    # Method-specific stats
    if fermat_results:
        successful_fermat = [r for r in fermat_results if r["success"]]
        if successful_fermat:
            print(f"\n{'='*80}")
            print("FERMAT STATISTICS")
            print(f"{'='*80}\n")
            print(f"  Successful: {len(successful_fermat)}/{len(fermat_results)}")
            if "checks" in successful_fermat[0] and successful_fermat[0].get("checks"):
                total_checks = sum(r.get("checks", 0) for r in successful_fermat)
                print(f"  Total checks: {total_checks:,}")
                print(f"  Mean checks: {total_checks/len(successful_fermat):.1f}")

    if interp_results:
        successful_interp = [r for r in interp_results if r["success"]]
        if successful_interp:
            print(f"\n{'='*80}")
            print("INTERPOLATION STATISTICS")
            print(f"{'='*80}\n")
            print(f"  Successful: {len(successful_interp)}/{len(interp_results)}")
            if "iterations" in successful_interp[0] and successful_interp[0].get(
                "iterations"
            ):
                total_iterations = sum(
                    r.get("iterations", 0) for r in successful_interp
                )
                print(f"  Total iterations: {total_iterations:,}")
                print(
                    f"  Mean iterations: {total_iterations/len(successful_interp):.1f}"
                )

    # Failed cases
    if both_failed:
        print(f"\n{'='*80}")
        print(f"FAILED CASES ({len(both_failed)})")
        print(f"{'='*80}\n")
        for c in both_failed[:10]:
            print(f"  n={c['n']}:")
            if c["fermat_error"]:
                print(f"    Fermat: {c['fermat_error']}")
            if c["interp_error"]:
                print(f"    Interpolation: {c['interp_error']}")
        if len(both_failed) > 10:
            print(f"  ... and {len(both_failed) - 10} more")


def save_comparison(comparison_data: Dict, output_file: str):
    """Save comparison to CSV."""
    comparison = comparison_data["comparison"]

    with open(output_file, "w", newline="") as f:
        fieldnames = [
            "n",
            "fermat_success",
            "fermat_time",
            "fermat_f1",
            "fermat_f2",
            "fermat_threads",
            "fermat_checks",
            "fermat_error",
            "interp_success",
            "interp_time",
            "interp_f1",
            "interp_f2",
            "interp_threads",
            "interp_iterations",
            "interp_error",
            "winner",
        ]

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for c in comparison:
            writer.writerow(c)

    print(f"\n✓ Comparison saved to {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Compare results from separate batch runs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Compare separate Fermat and Interpolation batch results
  python compare_separate_batches.py \
      --fermat results/batch_fermat_20250117_120000.csv \
      --interp results/batch_interpolation_20250117_120000.csv

  # Compare with custom output
  python compare_separate_batches.py \
      --fermat results/fermat_rsa100.csv \
      --interp results/interp_rsa100.csv \
      --output results/rsa100_comparison.csv
        """,
    )
    parser.add_argument(
        "--fermat",
        type=str,
        help="Fermat batch results CSV file",
    )
    parser.add_argument(
        "--interp",
        type=str,
        help="Interpolation batch results CSV file",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output comparison CSV file (default: results/compare_separate_YYYYMMDD_HHMMSS.csv)",
    )

    args = parser.parse_args()

    if not args.fermat and not args.interp:
        print("Error: Must provide at least one of --fermat or --interp")
        parser.print_help()
        sys.exit(1)

    # Check files exist
    if args.fermat:
        fermat_path = Path(__file__).parent / args.fermat
        if not fermat_path.exists():
            print(f"Error: Fermat file not found: {fermat_path}")
            sys.exit(1)
        args.fermat = str(fermat_path)

    if args.interp:
        interp_path = Path(__file__).parent / args.interp
        if not interp_path.exists():
            print(f"Error: Interpolation file not found: {interp_path}")
            sys.exit(1)
        args.interp = str(interp_path)

    # Compare
    comparison_data = compare_results(args.fermat, args.interp)

    # Print analysis
    print_comparison(comparison_data)

    # Save
    if args.output:
        output_path = Path(__file__).parent / args.output
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = (
            Path(__file__).parent / "results" / f"compare_separate_{timestamp}.csv"
        )
        output_path.parent.mkdir(exist_ok=True)

    save_comparison(comparison_data, str(output_path))


if __name__ == "__main__":
    main()
