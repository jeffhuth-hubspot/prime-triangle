#!/usr/bin/env python3
"""
Profile memory and compute usage for Fermat and Interpolation methods
with varying thread counts to find optimal configuration.
"""

import sys
import time
import argparse
import csv
import tracemalloc
import os
import subprocess
import resource
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent / "fermat_factorization"))
sys.path.insert(0, str(Path(__file__).parent.parent / "trapezoid_interpolation"))

try:
    from fermat_factor import fermat_factor, load_mod16_patterns
    from interpolation_factor import interpolate_factors
except ImportError as e:
    print(f"Error importing factorization modules: {e}")
    sys.exit(1)


def get_system_info() -> Dict:
    """Get system CPU and memory information using system commands."""
    info = {}

    try:
        # Get CPU info (macOS)
        result = subprocess.run(
            [
                "sysctl",
                "-n",
                "hw.ncpu",
                "hw.physicalcpu",
                "hw.logicalcpu",
                "hw.memsize",
            ],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            if len(lines) >= 4:
                info["cpu_logical"] = int(lines[0])
                info["cpu_physical"] = int(lines[1])
                info["memory_total_gb"] = int(lines[3]) / (1024**3)
    except Exception:
        pass

    # Fallback to Python's multiprocessing
    try:
        import multiprocessing

        if "cpu_logical" not in info:
            info["cpu_logical"] = multiprocessing.cpu_count()
    except Exception:
        pass

    return info


def profile_fermat(
    n: int,
    patterns: dict,
    num_threads: int,
    iterations: int = 3,
) -> Dict:
    """Profile Fermat factorization with given thread count."""
    results = []

    for i in range(iterations):
        # Start memory tracking
        tracemalloc.start()
        mem_before = (
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        )  # MB (on macOS/Linux)

        start_time = time.time()
        cpu_start = time.process_time()

        # Run factorization
        result = fermat_factor(n, max_squares=10000, patterns=patterns, verbose=False)

        elapsed = time.time() - start_time
        cpu_elapsed = time.process_time() - cpu_start
        mem_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # MB

        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        # Calculate CPU percent (approximate)
        cpu_percent = (cpu_elapsed / elapsed * 100) if elapsed > 0 else 0

        if result and result.get("f_1"):
            results.append(
                {
                    "time": elapsed,
                    "memory_mb": max(0, mem_after - mem_before),
                    "memory_peak_mb": peak / (1024**2),
                    "cpu_percent": min(100, cpu_percent),
                    "success": True,
                    "checks": result.get("checks", 0),
                }
            )

    if not results:
        return {"success": False}

    # Average results
    avg_time = sum(r["time"] for r in results) / len(results)
    avg_memory = sum(r["memory_mb"] for r in results) / len(results)
    avg_peak = sum(r["memory_peak_mb"] for r in results) / len(results)
    avg_cpu = sum(r["cpu_percent"] for r in results) / len(results)
    avg_checks = sum(r["checks"] for r in results) / len(results)

    return {
        "success": True,
        "time": avg_time,
        "memory_mb": avg_memory,
        "memory_peak_mb": avg_peak,
        "cpu_percent": avg_cpu,
        "checks": avg_checks,
        "throughput": 1.0 / avg_time if avg_time > 0 else 0,
        "memory_efficiency": avg_checks / avg_memory if avg_memory > 0 else 0,
    }


def profile_interpolation(
    n: int,
    num_threads: int,
    iterations: int = 3,
) -> Dict:
    """Profile Interpolation factorization with given thread count."""
    results = []

    for i in range(iterations):
        # Start memory tracking
        tracemalloc.start()
        mem_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # MB

        start_time = time.time()
        cpu_start = time.process_time()

        # Run factorization
        result = interpolate_factors(
            n,
            verbose=False,
            timeout=60.0,
            num_threads=num_threads,
        )

        elapsed = time.time() - start_time
        cpu_elapsed = time.process_time() - cpu_start
        mem_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # MB

        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        # Calculate CPU percent (approximate)
        cpu_percent = (cpu_elapsed / elapsed * 100) if elapsed > 0 else 0

        if result:
            f_1, f_2, iters = result
            results.append(
                {
                    "time": elapsed,
                    "memory_mb": max(0, mem_after - mem_before),
                    "memory_peak_mb": peak / (1024**2),
                    "cpu_percent": min(100, cpu_percent),
                    "success": True,
                    "iterations": iters,
                }
            )

    if not results:
        return {"success": False}

    # Average results
    avg_time = sum(r["time"] for r in results) / len(results)
    avg_memory = sum(r["memory_mb"] for r in results) / len(results)
    avg_peak = sum(r["memory_peak_mb"] for r in results) / len(results)
    avg_cpu = sum(r["cpu_percent"] for r in results) / len(results)
    avg_iterations = sum(r["iterations"] for r in results) / len(results)

    return {
        "success": True,
        "time": avg_time,
        "memory_mb": avg_memory,
        "memory_peak_mb": avg_peak,
        "cpu_percent": avg_cpu,
        "iterations": avg_iterations,
        "throughput": 1.0 / avg_time if avg_time > 0 else 0,
        "memory_efficiency": avg_iterations / avg_memory if avg_memory > 0 else 0,
    }


def find_optimal_threads(
    n: int,
    method: str,
    max_threads: int = 32,
    patterns: dict = None,
) -> List[Dict]:
    """Find optimal thread count by testing various configurations."""
    print(f"\n{'='*80}")
    print(f"Profiling {method} method for n={n}")
    print(f"Testing thread counts from 1 to {max_threads}")
    print(f"{'='*80}\n")

    results = []

    # Test thread counts: 1, 2, 4, 8, 16, 32, etc. up to max_threads
    thread_counts = []
    t = 1
    while t <= max_threads:
        thread_counts.append(t)
        t *= 2
    if max_threads not in thread_counts:
        thread_counts.append(max_threads)

    for num_threads in thread_counts:
        print(f"Testing {num_threads} thread(s)...", end=" ", flush=True)

        try:
            if method == "fermat":
                result = profile_fermat(n, patterns, num_threads, iterations=3)
            else:
                result = profile_interpolation(n, num_threads, iterations=3)

            if result.get("success"):
                result["threads"] = num_threads
                results.append(result)
                print(
                    f"✓ Time: {result['time']:.4f}s, Memory: {result['memory_mb']:.2f}MB, CPU: {result['cpu_percent']:.1f}%"
                )
            else:
                print("✗ Failed")
        except Exception as e:
            print(f"✗ Error: {e}")

    return results


def analyze_scalability(results: List[Dict], method: str) -> Dict:
    """Analyze scalability and find optimal thread count."""
    if not results:
        return {}

    # Find best throughput
    best_throughput = max(results, key=lambda x: x["throughput"])

    # Find best memory efficiency
    best_memory_eff = max(results, key=lambda x: x.get("memory_efficiency", 0))

    # Find point of diminishing returns (where adding threads doesn't help much)
    single_thread = next((r for r in results if r["threads"] == 1), None)
    if single_thread:
        speedup_ratios = [
            {
                "threads": r["threads"],
                "speedup": single_thread["time"] / r["time"] if r["time"] > 0 else 0,
                "efficiency": (
                    (single_thread["time"] / r["time"]) / r["threads"]
                    if r["time"] > 0
                    else 0
                ),
            }
            for r in results
        ]

        # Find where efficiency drops below 50%
        optimal_threads = 1
        for sr in speedup_ratios:
            if sr["efficiency"] >= 0.5:
                optimal_threads = sr["threads"]
            else:
                break
    else:
        optimal_threads = 1
        speedup_ratios = []

    return {
        "best_throughput": best_throughput,
        "best_memory_efficiency": best_memory_eff if results else None,
        "optimal_threads": optimal_threads,
        "speedup_ratios": speedup_ratios,
        "single_thread_time": single_thread["time"] if single_thread else 0,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Profile memory and compute usage for factorization methods"
    )
    parser.add_argument(
        "-n",
        "--number",
        type=int,
        required=True,
        help="Number to factor",
    )
    parser.add_argument(
        "--method",
        type=str,
        choices=["fermat", "interpolation", "both"],
        default="both",
        help="Method to profile",
    )
    parser.add_argument(
        "--max-threads",
        type=int,
        default=32,
        help="Maximum threads to test (default: 32)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output CSV file (default: results/profile_YYYYMMDD_HHMMSS.csv)",
    )

    args = parser.parse_args()

    # Get system info
    system_info = get_system_info()
    if system_info:
        print("System Information:")
        print(
            f"  CPU: {system_info.get('cpu_physical', '?')} physical, {system_info.get('cpu_logical', '?')} logical cores"
        )
        print(
            f"  Memory: {system_info.get('memory_total_gb', 0):.2f} GB total, {system_info.get('memory_available_gb', 0):.2f} GB available"
        )
        print()

    # Load Fermat patterns if needed
    patterns = None
    if args.method in ["fermat", "both"]:
        pattern_path = (
            Path(__file__).parent.parent
            / "fermat_factorization"
            / "data"
            / "mod_row_bin_hex_lookup.csv"
        )
        patterns = load_mod16_patterns(str(pattern_path))

    all_results = {}

    # Profile Fermat
    if args.method in ["fermat", "both"]:
        fermat_results = find_optimal_threads(
            args.number,
            "fermat",
            args.max_threads,
            patterns,
        )
        all_results["fermat"] = fermat_results

        if fermat_results:
            analysis = analyze_scalability(fermat_results, "fermat")
            print(f"\nFermat Analysis:")
            print(f"  Optimal threads: {analysis.get('optimal_threads', '?')}")
            print(
                f"  Best throughput: {analysis['best_throughput']['threads']} threads ({analysis['best_throughput']['throughput']:.2f} ops/s)"
            )
            if analysis.get("best_memory_efficiency"):
                print(
                    f"  Best memory efficiency: {analysis['best_memory_efficiency']['threads']} threads"
                )
            if analysis.get("speedup_ratios"):
                print(f"  Speedup ratios:")
                for sr in analysis["speedup_ratios"]:
                    print(
                        f"    {sr['threads']} threads: {sr['speedup']:.2f}x speedup, {sr['efficiency']*100:.1f}% efficiency"
                    )

    # Profile Interpolation
    if args.method in ["interpolation", "both"]:
        interp_results = find_optimal_threads(
            args.number,
            "interpolation",
            args.max_threads,
        )
        all_results["interpolation"] = interp_results

        if interp_results:
            analysis = analyze_scalability(interp_results, "interpolation")
            print(f"\nInterpolation Analysis:")
            print(f"  Optimal threads: {analysis.get('optimal_threads', '?')}")
            print(
                f"  Best throughput: {analysis['best_throughput']['threads']} threads ({analysis['best_throughput']['throughput']:.2f} ops/s)"
            )
            if analysis.get("best_memory_efficiency"):
                print(
                    f"  Best memory efficiency: {analysis['best_memory_efficiency']['threads']} threads"
                )
            if analysis.get("speedup_ratios"):
                print(f"  Speedup ratios:")
                for sr in analysis["speedup_ratios"]:
                    print(
                        f"    {sr['threads']} threads: {sr['speedup']:.2f}x speedup, {sr['efficiency']*100:.1f}% efficiency"
                    )

    # Save results
    if args.output:
        output_path = Path(__file__).parent / args.output
    else:
        from datetime import datetime

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = Path(__file__).parent / "results" / f"profile_{timestamp}.csv"
        output_path.parent.mkdir(exist_ok=True)

    with open(output_path, "w", newline="") as f:
        fieldnames = [
            "method",
            "threads",
            "time",
            "memory_mb",
            "memory_peak_mb",
            "cpu_percent",
            "throughput",
            "memory_efficiency",
        ]
        if args.method in ["fermat", "both"]:
            fieldnames.extend(["checks"])
        if args.method in ["interpolation", "both"]:
            fieldnames.extend(["iterations"])

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for method, results in all_results.items():
            for result in results:
                row = {
                    "method": method,
                    "threads": result["threads"],
                    "time": result["time"],
                    "memory_mb": result["memory_mb"],
                    "memory_peak_mb": result["memory_peak_mb"],
                    "cpu_percent": result["cpu_percent"],
                    "throughput": result["throughput"],
                    "memory_efficiency": result["memory_efficiency"],
                }
                if "checks" in result:
                    row["checks"] = result["checks"]
                if "iterations" in result:
                    row["iterations"] = result["iterations"]
                writer.writerow(row)

    print(f"\n✓ Results saved to {output_path}")


if __name__ == "__main__":
    main()
