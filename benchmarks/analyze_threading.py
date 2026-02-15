#!/usr/bin/env python3
"""
Analyze threading profile results and provide recommendations.
"""

import csv
import argparse
from pathlib import Path
from typing import Dict, List


def analyze_profile_results(csv_file: str) -> Dict:
    """Analyze profile results and provide recommendations."""
    results = {"fermat": [], "interpolation": []}

    with open(csv_file, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            method = row["method"]
            results[method].append(
                {
                    "threads": int(row["threads"]),
                    "time": float(row["time"]),
                    "memory_mb": float(row["memory_mb"]),
                    "memory_peak_mb": float(row.get("memory_peak_mb", 0)),
                    "cpu_percent": float(row["cpu_percent"]),
                    "throughput": float(row["throughput"]),
                    "memory_efficiency": float(row.get("memory_efficiency", 0)),
                }
            )

    analysis = {}

    for method, data in results.items():
        if not data:
            continue

        # Sort by threads
        data.sort(key=lambda x: x["threads"])

        single_thread = next((d for d in data if d["threads"] == 1), None)
        if not single_thread:
            continue

        # Calculate metrics
        speedups = []
        for d in data:
            speedup = single_thread["time"] / d["time"] if d["time"] > 0 else 0
            efficiency = speedup / d["threads"] if d["threads"] > 0 else 0
            speedups.append(
                {
                    "threads": d["threads"],
                    "speedup": speedup,
                    "efficiency": efficiency,
                    "time": d["time"],
                    "memory_mb": d["memory_mb"],
                    "throughput": d["throughput"],
                }
            )

        # Find optimal thread count (where efficiency >= 50%)
        optimal = 1
        for s in speedups:
            if s["efficiency"] >= 0.5:
                optimal = s["threads"]
            else:
                break

        # Find best throughput
        best_throughput = max(speedups, key=lambda x: x["throughput"])

        # Calculate memory per thread
        memory_per_thread = []
        for d in data:
            if d["threads"] > 0:
                memory_per_thread.append(
                    {
                        "threads": d["threads"],
                        "memory_per_thread_mb": d["memory_mb"] / d["threads"],
                        "total_memory_mb": d["memory_mb"],
                    }
                )

        analysis[method] = {
            "single_thread_time": single_thread["time"],
            "speedups": speedups,
            "optimal_threads": optimal,
            "best_throughput": best_throughput,
            "memory_per_thread": memory_per_thread,
        }

    return analysis


def print_recommendations(
    analysis: Dict, system_cores: int = 10, system_memory_gb: int = 16
):
    """Print recommendations based on analysis."""
    print(f"\n{'='*80}")
    print("THREADING RECOMMENDATIONS")
    print(f"{'='*80}\n")

    print(f"System: {system_cores} cores, {system_memory_gb} GB RAM\n")

    for method, data in analysis.items():
        print(f"{method.upper()} METHOD:")
        print(f"  Single-threaded time: {data['single_thread_time']:.6f}s")
        print(f"  Optimal threads (50%+ efficiency): {data['optimal_threads']}")
        print(
            f"  Best throughput: {data['best_throughput']['threads']} threads ({data['best_throughput']['throughput']:.2f} ops/s)"
        )

        # Memory analysis
        if data["memory_per_thread"]:
            avg_memory_per_thread = sum(
                m["memory_per_thread_mb"] for m in data["memory_per_thread"]
            ) / len(data["memory_per_thread"])

            print(f"  Average memory per thread: {avg_memory_per_thread:.2f} MB")

            # Calculate max threads based on memory
            available_memory_mb = system_memory_gb * 1024 * 0.7  # Use 70% of RAM
            max_threads_by_memory = (
                int(available_memory_mb / avg_memory_per_thread)
                if avg_memory_per_thread > 0
                else float("inf")
            )
            print(
                f"  Max threads by memory (70% RAM): {min(max_threads_by_memory, 1000)}"
            )

        # Recommended thread count
        recommended = min(
            data["optimal_threads"],
            system_cores * 2,  # Don't exceed 2x physical cores
            data["best_throughput"]["threads"],
        )
        print(f"  RECOMMENDED: {recommended} threads")

        # Show scalability
        print(f"\n  Scalability:")
        for s in data["speedups"][:8]:  # Show first 8
            print(
                f"    {s['threads']:2d} threads: {s['speedup']:.2f}x speedup, {s['efficiency']*100:5.1f}% efficiency, {s['time']:.6f}s"
            )

        print()

    # Compare methods
    if "fermat" in analysis and "interpolation" in analysis:
        print("COMPARISON:")
        f_optimal = analysis["fermat"]["optimal_threads"]
        i_optimal = analysis["interpolation"]["optimal_threads"]
        f_throughput = analysis["fermat"]["best_throughput"]["throughput"]
        i_throughput = analysis["interpolation"]["best_throughput"]["throughput"]

        print(f"  Fermat optimal: {f_optimal} threads, {f_throughput:.2f} ops/s")
        print(f"  Interpolation optimal: {i_optimal} threads, {i_throughput:.2f} ops/s")

        if f_throughput > 0:
            ratio = i_throughput / f_throughput
            print(
                f"  Interpolation is {ratio:.2f}x {'faster' if ratio > 1 else 'slower'} than Fermat"
            )

        # Memory comparison
        if (
            analysis["fermat"]["memory_per_thread"]
            and analysis["interpolation"]["memory_per_thread"]
        ):
            f_mem = sum(
                m["memory_per_thread_mb"]
                for m in analysis["fermat"]["memory_per_thread"]
            ) / len(analysis["fermat"]["memory_per_thread"])
            i_mem = sum(
                m["memory_per_thread_mb"]
                for m in analysis["interpolation"]["memory_per_thread"]
            ) / len(analysis["interpolation"]["memory_per_thread"])
            print(
                f"  Memory per thread: Fermat {f_mem:.2f} MB, Interpolation {i_mem:.2f} MB"
            )
            if f_mem > 0:
                print(
                    f"  Interpolation uses {i_mem/f_mem:.2f}x {'more' if i_mem > f_mem else 'less'} memory per thread"
                )


def main():
    parser = argparse.ArgumentParser(description="Analyze threading profile results")
    parser.add_argument(
        "csv_file",
        type=str,
        help="Profile results CSV file",
    )
    parser.add_argument(
        "--cores",
        type=int,
        default=10,
        help="Number of CPU cores (default: 10)",
    )
    parser.add_argument(
        "--memory",
        type=int,
        default=16,
        help="Total memory in GB (default: 16)",
    )

    args = parser.parse_args()

    csv_path = Path(args.csv_file)
    if not csv_path.exists():
        print(f"Error: File not found: {csv_path}")
        return

    analysis = analyze_profile_results(str(csv_path))
    print_recommendations(analysis, args.cores, args.memory)


if __name__ == "__main__":
    main()
