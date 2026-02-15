#!/usr/bin/env python3
"""
Benchmark Fermat and Interpolation methods for RSA-100 long-running tests.

Determines optimal batch/thread configurations and runs comparative tests.
"""

import sys
import csv
import time
import argparse
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import subprocess


def get_system_info() -> Dict:
    """Get system CPU and memory information."""
    info = {}
    try:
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
                info["cpu_logical_2"] = int(lines[2])
                info["memory_total_bytes"] = int(lines[3])
                info["memory_total_gb"] = info["memory_total_bytes"] / (1024**3)
    except Exception:
        pass

    # Fallback
    try:
        import multiprocessing

        if "cpu_logical" not in info:
            info["cpu_logical"] = multiprocessing.cpu_count()
    except Exception:
        pass

    return info


def run_quick_test(n: int, method: str, threads: int, timeout: int = 10) -> Dict:
    """Run a quick test to verify configuration works."""
    sys.path.insert(0, str(Path(__file__).parent))
    from batch_factor import run_batch, load_test_cases

    test_cases = [{"n": n, "f_1": 0, "f_2": 0}]

    if method == "fermat":
        patterns_path = str(
            Path(__file__).parent.parent
            / "fermat_factorization"
            / "data"
            / "mod_row_bin_hex_lookup.csv"
        )
        instances = 2 if threads >= 4 else 1
        threads_per_instance = threads // instances
    else:  # interpolation
        patterns_path = None
        instances = 2 if threads >= 4 else 1
        threads_per_instance = threads // instances

    start_time = time.time()
    try:
        results = run_batch(
            test_cases,
            method,
            instances,
            threads_per_instance,
            timeout=timeout,
            patterns_path=patterns_path,
            log_interval=None,  # No logging for quick tests
        )
        elapsed = time.time() - start_time

        if results and results[0].get("success"):
            return {
                "success": True,
                "time": elapsed,
                "threads": threads,
                "instances": instances,
                "threads_per_instance": threads_per_instance,
            }
        else:
            return {
                "success": False,
                "time": elapsed,
                "threads": threads,
                "error": (
                    results[0].get("error", "Unknown") if results else "No results"
                ),
            }
    except Exception as e:
        return {
            "success": False,
            "time": time.time() - start_time,
            "threads": threads,
            "error": str(e),
        }


def find_optimal_config(n: int, method: str, max_threads: int = 16) -> Dict:
    """Find optimal thread configuration for a method."""
    print(f"\n{'='*80}")
    print(f"Finding Optimal Configuration: {method.upper()}")
    print(f"{'='*80}\n")

    # Based on threading analysis:
    # Fermat: optimal 4-8 threads, max useful 16
    # Interpolation: optimal 2 threads, max useful 4
    if method == "fermat":
        test_threads = [1, 2, 4, 8, 16]
    else:  # interpolation
        test_threads = [1, 2, 4, 8]

    results = []
    for threads in test_threads:
        if threads > max_threads:
            continue

        print(f"Testing {threads} thread(s)...", end=" ", flush=True)
        result = run_quick_test(n, method, threads, timeout=30)
        results.append(result)

        if result["success"]:
            print(f"✓ {result['time']:.4f}s")
        else:
            print(f"✗ {result.get('error', 'Failed')}")

    # Find best configuration
    successful = [r for r in results if r["success"]]
    if not successful:
        return {"optimal": None, "results": results}

    best = min(successful, key=lambda x: x["time"])

    return {
        "optimal": best,
        "results": results,
        "recommendation": {
            "threads": best["threads"],
            "instances": best["instances"],
            "threads_per_instance": best["threads_per_instance"],
        },
    }


def create_rsa100_test_plan() -> Dict:
    """Create optimal test plan for RSA-100 based on system and analysis."""
    system_info = get_system_info()
    cpu_cores = system_info.get("cpu_logical", 10)
    memory_gb = system_info.get("memory_total_gb", 16)

    print(f"\n{'='*80}")
    print("RSA-100 TEST PLAN")
    print(f"{'='*80}\n")
    print(f"System: {cpu_cores} logical cores, {memory_gb:.1f} GB RAM\n")

    # Based on threading analysis
    plan = {
        "fermat": {
            "recommended": {
                "instances": 2,
                "threads_per_instance": 4,
                "total_threads": 8,
                "rationale": "Optimal balance: 2 instances × 4 threads = 8 total (within 10 cores)",
            },
            "maximum": {
                "instances": 2,
                "threads_per_instance": 8,
                "total_threads": 16,
                "rationale": "Maximum throughput: 2 instances × 8 threads = 16 total (uses hyperthreading)",
            },
        },
        "interpolation": {
            "recommended": {
                "instances": 2,
                "threads_per_instance": 4,
                "total_threads": 8,
                "rationale": "Optimal for Interpolation (with caching): 2 instances × 4 threads = 8 total (best throughput, 68.9% efficiency)",
            },
            "efficiency": {
                "instances": 2,
                "threads_per_instance": 2,
                "total_threads": 4,
                "rationale": "Best efficiency: 2 instances × 2 threads = 4 total (137.4% efficiency - super-linear speedup!)",
            },
            "maximum": {
                "instances": 2,
                "threads_per_instance": 8,
                "total_threads": 16,
                "rationale": "Maximum: 2 instances × 8 threads = 16 total (uses hyperthreading, but efficiency drops to 32.8%)",
            },
        },
        "concurrent": {
            "recommended": {
                "fermat_instances": 1,
                "fermat_threads": 4,
                "interp_instances": 1,
                "interp_threads": 2,
                "total_threads": 6,
                "rationale": "Run separately for best performance (see RSA100_GUIDE.md)",
            },
        },
    }

    # Adjust based on actual system
    if cpu_cores < 10:
        # Reduce for smaller systems
        plan["fermat"]["recommended"]["total_threads"] = min(8, cpu_cores)
        plan["fermat"]["recommended"]["threads_per_instance"] = (
            plan["fermat"]["recommended"]["total_threads"] // 2
        )

    print("RECOMMENDED CONFIGURATIONS:\n")

    print("FERMAT METHOD:")
    print(
        f"  Recommended: {plan['fermat']['recommended']['instances']} instances × "
        f"{plan['fermat']['recommended']['threads_per_instance']} threads = "
        f"{plan['fermat']['recommended']['total_threads']} total"
    )
    print(f"    {plan['fermat']['recommended']['rationale']}")
    print(
        f"  Maximum: {plan['fermat']['maximum']['instances']} instances × "
        f"{plan['fermat']['maximum']['threads_per_instance']} threads = "
        f"{plan['fermat']['maximum']['total_threads']} total"
    )
    print(f"    {plan['fermat']['maximum']['rationale']}")

    print("\nINTERPOLATION METHOD (with caching optimizations):")
    print(
        f"  Recommended: {plan['interpolation']['recommended']['instances']} instances × "
        f"{plan['interpolation']['recommended']['threads_per_instance']} threads = "
        f"{plan['interpolation']['recommended']['total_threads']} total"
    )
    print(f"    {plan['interpolation']['recommended']['rationale']}")
    print(
        f"  Efficiency-focused: {plan['interpolation']['efficiency']['instances']} instances × "
        f"{plan['interpolation']['efficiency']['threads_per_instance']} threads = "
        f"{plan['interpolation']['efficiency']['total_threads']} total"
    )
    print(f"    {plan['interpolation']['efficiency']['rationale']}")
    print(
        f"  Maximum: {plan['interpolation']['maximum']['instances']} instances × "
        f"{plan['interpolation']['maximum']['threads_per_instance']} threads = "
        f"{plan['interpolation']['maximum']['total_threads']} total"
    )
    print(f"    {plan['interpolation']['maximum']['rationale']}")

    print("\n" + "=" * 80)
    print("RECOMMENDATION: Run methods separately for RSA-100")
    print("=" * 80)
    print("  • Better resource isolation")
    print("  • Full CPU/memory dedication per method")
    print("  • Easier monitoring and restart")
    print("  • Use compare_separate_batches.py to compare results")

    return plan


def generate_rsa100_commands(plan: Dict, timeout_hours: int = 8) -> str:
    """Generate shell commands for RSA-100 testing."""
    timeout_seconds = timeout_hours * 3600
    rsa100 = 1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139

    fermat_rec = plan["fermat"]["recommended"]
    interp_rec = plan["interpolation"]["recommended"]

    commands = f"""
# RSA-100 Factorization Commands
# Timeout: {timeout_hours} hours ({timeout_seconds} seconds)
# Log interval: 5 minutes (300 seconds)

RSA100={rsa100}
TIMEOUT={timeout_seconds}
LOG_INTERVAL=300

# FERMAT METHOD (Recommended Configuration)
python batch_factor.py --method fermat \\
    --numbers $RSA100 \\
    --instances {fermat_rec['instances']} \\
    --threads {fermat_rec['threads_per_instance']} \\
    --timeout $TIMEOUT \\
    --log-interval $LOG_INTERVAL \\
    --output results/fermat_rsa100_recommended.csv

# INTERPOLATION METHOD (Recommended Configuration)
python batch_factor.py --method interpolation \\
    --numbers $RSA100 \\
    --instances {interp_rec['instances']} \\
    --threads {interp_rec['threads_per_instance']} \\
    --timeout $TIMEOUT \\
    --log-interval $LOG_INTERVAL \\
    --output results/interpolation_rsa100_recommended.csv

# COMPARE RESULTS
python compare_separate_batches.py \\
    --fermat results/fermat_rsa100_recommended.csv \\
    --interp results/interpolation_rsa100_recommended.csv \\
    --output results/rsa100_comparison.csv

# OR USE AUTOMATED SCRIPT
./run_rsa100.sh
"""

    return commands


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark and determine optimal configurations for RSA-100",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--test-number",
        type=int,
        default=995,
        help="Test number for quick configuration testing (default: 995)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=8,
        help="Timeout in hours for RSA-100 runs (default: 8)",
    )
    parser.add_argument(
        "--generate-commands",
        action="store_true",
        help="Generate shell commands for RSA-100 testing",
    )
    parser.add_argument(
        "--find-optimal",
        action="store_true",
        help="Find optimal thread configurations (quick test)",
    )

    args = parser.parse_args()

    # Get system info
    system_info = get_system_info()
    print("System Information:")
    print(
        f"  CPU: {system_info.get('cpu_physical', '?')} physical, "
        f"{system_info.get('cpu_logical', '?')} logical cores"
    )
    print(f"  Memory: {system_info.get('memory_total_gb', 0):.2f} GB")
    print()

    # Create test plan
    plan = create_rsa100_test_plan()

    # Find optimal configurations if requested
    if args.find_optimal:
        print("\n" + "=" * 80)
        print("FINDING OPTIMAL CONFIGURATIONS")
        print("=" * 80)

        # Test Fermat
        fermat_optimal = find_optimal_config(args.test_number, "fermat")
        if fermat_optimal.get("optimal"):
            print(f"\n✓ Fermat optimal: {fermat_optimal['optimal']['threads']} threads")
            print(
                f"  Configuration: {fermat_optimal['optimal']['instances']} instances × "
                f"{fermat_optimal['optimal']['threads_per_instance']} threads"
            )

        # Test Interpolation
        interp_optimal = find_optimal_config(args.test_number, "interpolation")
        if interp_optimal.get("optimal"):
            print(
                f"\n✓ Interpolation optimal: {interp_optimal['optimal']['threads']} threads"
            )
            print(
                f"  Configuration: {interp_optimal['optimal']['instances']} instances × "
                f"{interp_optimal['optimal']['threads_per_instance']} threads"
            )

    # Generate commands
    if args.generate_commands:
        commands = generate_rsa100_commands(plan, args.timeout)
        output_file = Path(__file__).parent / "results" / "rsa100_commands.sh"
        output_file.parent.mkdir(exist_ok=True)

        with open(output_file, "w") as f:
            f.write("#!/bin/bash\n")
            f.write("# Generated RSA-100 test commands\n")
            f.write(f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(commands)

        # Make executable
        output_file.chmod(0o755)

        print(f"\n✓ Commands saved to {output_file}")
        print("\nGenerated commands:")
        print(commands)

    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print("\nFor RSA-100 long-running tests:")
    print("  1. Run methods separately (better isolation)")
    print("  2. Use recommended configurations above")
    print("  3. Set timeout: 4-8 hours")
    print("  4. Use log-interval: 5 minutes (300 seconds)")
    print("  5. Compare results with compare_separate_batches.py")
    print("\nSee RSA100_GUIDE.md for detailed instructions.")


if __name__ == "__main__":
    main()
