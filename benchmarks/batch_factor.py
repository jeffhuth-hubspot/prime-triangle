#!/usr/bin/env python3
"""
Batch factorization tool - run multiple factorization instances concurrently.

Allows running multiple Fermat or Interpolation instances in parallel,
with proper process isolation and result aggregation.
"""

import sys
import csv
import time
import argparse
import subprocess
import threading
import re
import os
import signal
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
import json
from multiprocessing import Queue
import multiprocessing

# Set multiprocessing start method to 'spawn' on macOS for better compatibility
# This prevents issues with fork() on macOS and ensures clean process cleanup
if sys.platform == "darwin":
    try:
        multiprocessing.set_start_method("spawn", force=True)
    except RuntimeError:
        # Already set, ignore
        pass

# Global variable to track executor for signal handling
_executor_ref = None
_interrupted = False


def _signal_handler(signum, frame):
    """Handle interrupt signals gracefully."""
    global _interrupted, _executor_ref
    _interrupted = True
    print("\n\n⚠️  Interrupt received. Cleaning up processes...", flush=True)
    
    # Trigger cleanup of executor if it exists
    if _executor_ref is not None:
        try:
            _executor_ref.shutdown(wait=False, cancel_futures=True)
        except Exception:
            pass
    
    # Note: We don't exit here - let the cleanup code in run_batch handle it
    # This allows proper cleanup of child processes


def run_fermat_instance(
    n: int,
    patterns_path: str,
    instance_id: int,
    num_threads: int = 1,
    timeout: Optional[float] = None,
    log_interval: Optional[float] = None,
    log_queue: Optional[Queue] = None,
    a_min: Optional[int] = None,
    a_max: Optional[int] = None,
) -> Dict:
    """Run a single Fermat factorization instance."""
    # Redirect stdout to queue if provided
    original_stdout = sys.stdout
    if log_queue is not None:

        class QueueWriter:
            def __init__(self, queue, instance_id):
                self.queue = queue
                self.instance_id = instance_id
                self.buffer = ""

            def write(self, text):
                self.buffer += text
                # Send complete lines immediately
                while "\n" in self.buffer:
                    line, self.buffer = self.buffer.split("\n", 1)
                    if line.strip():  # Only send non-empty lines
                        self.queue.put(f"[Instance {self.instance_id}] {line}\n")

            def flush(self):
                # Send any remaining buffer content
                if self.buffer.strip():
                    self.queue.put(f"[Instance {self.instance_id}] {self.buffer}\n")
                    self.buffer = ""

        sys.stdout = QueueWriter(log_queue, instance_id)

    sys.path.insert(0, str(Path(__file__).parent.parent / "fermat_factorization"))
    from fermat_factor import (
        fermat_factor,
        load_mod16_patterns,
        get_row,
        get_lookup_key,
        get_valid_square_indices,
        _run_single_threaded,
        _run_multi_threaded,
    )

    start_time = time.time()
    start_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n🚀 [Instance {instance_id}] Started at {start_timestamp}", flush=True)
    print(
        (
            f"   n={n} | Threads: {num_threads} | Timeout: {timeout}s"
            if timeout
            else f"   n={n} | Threads: {num_threads}"
        ),
        flush=True,
    )

    patterns = load_mod16_patterns(patterns_path)

    try:
        # Get row and pattern info
        row = get_row(n)
        key = get_lookup_key(n, row)
        binary_pattern = patterns.get(key, "11111111") if patterns else "11111111"
        valid_indices = get_valid_square_indices(binary_pattern)

        # If timeout is provided, use timeout-aware functions with logging
        if timeout:
            max_time = int(timeout)
            log_int = int(log_interval) if log_interval else 300

            # Use timeout-aware functions that support logging
            # These functions print output (which goes to our queue) but don't return results
            # If they succeed, they print and return early. If we get here, they timed out or failed.
            if num_threads == 1:
                _run_single_threaded(n, row, valid_indices, max_time, log_int)
                # If we get here, it timed out (success would have printed and returned early)
                result = {"success": False, "checks": 0, "error": "Timeout"}
            else:
                _run_multi_threaded(
                    n,
                    row,
                    valid_indices,
                    max_time,
                    num_threads,
                    log_int,
                    instance_id,
                    a_min,
                    a_max,
                )
                # If we get here, it timed out (success would have printed and returned early)
                result = {"success": False, "checks": 0, "error": "Timeout"}
        else:
            # No timeout - use original fermat_factor (for backward compatibility)
            # Calculate theoretical upper bound
            theoretical_max = max(64, n // 6 - row + 10)
            num_digits = len(str(n))
            if num_digits > 20:
                max_squares = min(theoretical_max, 1_000_000_000)
            elif num_digits > 10:
                max_squares = min(theoretical_max, 1_000_000)
            else:
                max_squares = min(theoretical_max, 10000)

            result = fermat_factor(
                n, max_squares=max_squares, patterns=patterns, verbose=False
            )

        elapsed = time.time() - start_time
        end_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(
            f"\n🏁 [Instance {instance_id}] Completed at {end_timestamp} (elapsed: {elapsed:.2f}s)",
            flush=True,
        )

        if result and result.get("f_1") and result.get("f_2"):
            return_value = {
                "instance_id": instance_id,
                "n": n,
                "method": "fermat",
                "success": True,
                "time": elapsed,
                "f_1": result["f_1"],
                "f_2": result["f_2"],
                "threads": num_threads,
                "checks": result.get("checks", 0),
                "s_index": result.get("s_index"),
            }
        else:
            # Check if we hit the max_squares limit or timeout
            if result and isinstance(result, dict):
                if result.get("checks", 0) > 0:
                    error_msg = f"Factorization failed (checked {result.get('checks', 0):,} squares)"
                else:
                    error_msg = result.get("error", "Factorization failed")
            else:
                error_msg = "Factorization failed or timeout"
            return_value = {
                "instance_id": instance_id,
                "n": n,
                "method": "fermat",
                "success": False,
                "time": elapsed,
                "error": error_msg,
                "checks": (
                    result.get("checks", 0)
                    if result and isinstance(result, dict)
                    else 0
                ),
            }
    except Exception as e:
        elapsed = time.time() - start_time
        return_value = {
            "instance_id": instance_id,
            "n": n,
            "method": "fermat",
            "success": False,
            "time": elapsed,
            "error": str(e),
        }
    finally:
        # Restore stdout
        if log_queue is not None:
            sys.stdout = original_stdout

    return return_value


def run_interpolation_instance(
    n: int,
    instance_id: int,
    num_threads: int = 1,
    timeout: Optional[float] = None,
    log_interval: Optional[float] = None,
    log_queue: Optional[Queue] = None,
    start_points: Optional[List[Tuple[int, int, int, int, int, int, int, int]]] = None,
) -> Dict:
    """Run a single Interpolation factorization instance."""
    # Redirect stdout to queue if provided
    original_stdout = sys.stdout
    if log_queue is not None:

        class QueueWriter:
            def __init__(self, queue, instance_id):
                self.queue = queue
                self.instance_id = instance_id
                self.buffer = ""

            def write(self, text):
                self.buffer += text
                # Send complete lines immediately
                while "\n" in self.buffer:
                    line, self.buffer = self.buffer.split("\n", 1)
                    if line.strip():  # Only send non-empty lines
                        self.queue.put(f"[Instance {self.instance_id}] {line}\n")

            def flush(self):
                # Send any remaining buffer content
                if self.buffer.strip():
                    self.queue.put(f"[Instance {self.instance_id}] {self.buffer}\n")
                    self.buffer = ""

        sys.stdout = QueueWriter(log_queue, instance_id)

    sys.path.insert(0, str(Path(__file__).parent.parent / "trapezoid_interpolation"))
    from interpolation_factor import interpolate_factors

    start_time = time.time()
    start_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n🚀 [Instance {instance_id}] Started at {start_timestamp}", flush=True)
    print(
        (
            f"   n={n} | Threads: {num_threads} | Timeout: {timeout}s"
            if timeout
            else f"   n={n} | Threads: {num_threads}"
        ),
        flush=True,
    )
    sys.stdout.flush()

    try:
        result = interpolate_factors(
            n,
            verbose=False,
            timeout=timeout,
            num_threads=num_threads,
            log_interval=log_interval or 60.0,
            start_points=start_points,
            instance_id=instance_id,
        )
        elapsed = time.time() - start_time
        end_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(
            f"\n🏁 [Instance {instance_id}] Completed at {end_timestamp} (elapsed: {elapsed:.2f}s)",
            flush=True,
        )
        sys.stdout.flush()

        if result:
            f_1, f_2, iterations = result
            return_value = {
                "instance_id": instance_id,
                "n": n,
                "method": "interpolation",
                "success": True,
                "time": elapsed,
                "f_1": f_1,
                "f_2": f_2,
                "threads": num_threads,
                "iterations": iterations,
            }
        else:
            return_value = {
                "instance_id": instance_id,
                "n": n,
                "method": "interpolation",
                "success": False,
                "time": elapsed,
                "error": "Factorization failed or timeout",
            }
    except Exception as e:
        elapsed = time.time() - start_time
        return_value = {
            "instance_id": instance_id,
            "n": n,
            "method": "interpolation",
            "success": False,
            "time": elapsed,
            "error": str(e),
        }
    finally:
        # Restore stdout
        if log_queue is not None:
            sys.stdout = original_stdout

    return return_value


def load_test_cases(csv_file: str) -> List[Dict]:
    """Load test cases from CSV file."""
    test_cases = []
    with open(csv_file, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            test_cases.append(
                {
                    "n": int(row["n"]),
                    "f_1": int(row.get("f_1", 0) or 0),
                    "f_2": int(row.get("f_2", 0) or 0),
                }
            )
    return test_cases


def load_batch_results(csv_file: str) -> List[Dict]:
    """Load batch results from CSV file (handles empty/missing fields)."""
    results = []
    with open(csv_file, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            result = {}
            # Required fields
            if "n" in row and row["n"]:
                result["n"] = int(row["n"])
            if "instance_id" in row and row["instance_id"]:
                result["instance_id"] = int(row["instance_id"])
            if "method" in row:
                result["method"] = row["method"]
            if "success" in row:
                result["success"] = row["success"].lower() in ("true", "1", "yes")
            if "time" in row and row["time"]:
                result["time"] = float(row["time"])
            # Optional fields - handle empty strings
            if "f_1" in row and row.get("f_1"):
                try:
                    result["f_1"] = int(row["f_1"])
                except (ValueError, TypeError):
                    result["f_1"] = 0
            else:
                result["f_1"] = 0
            if "f_2" in row and row.get("f_2"):
                try:
                    result["f_2"] = int(row["f_2"])
                except (ValueError, TypeError):
                    result["f_2"] = 0
            else:
                result["f_2"] = 0
            if "checks" in row and row.get("checks"):
                try:
                    result["checks"] = int(row["checks"])
                except (ValueError, TypeError):
                    result["checks"] = 0
            if "iterations" in row and row.get("iterations"):
                try:
                    result["iterations"] = int(row["iterations"])
                except (ValueError, TypeError):
                    result["iterations"] = 0
            if "threads" in row and row.get("threads"):
                try:
                    result["threads"] = int(row["threads"])
                except (ValueError, TypeError):
                    pass
            if "error" in row:
                result["error"] = row["error"]
            results.append(result)
    return results


def run_batch(
    test_cases: List[Dict],
    method: str,
    instances: int,
    threads_per_instance: int,
    timeout: Optional[float] = None,
    patterns_path: Optional[str] = None,
    log_interval: Optional[float] = None,
) -> List[Dict]:
    """Run batch factorization with multiple concurrent instances."""
    batch_start_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print(f"\n{'='*80}")
    print(f"Batch Factorization: {method.upper()}")
    print(f"  Started: {batch_start_timestamp}")
    print(f"  Test cases: {len(test_cases)}")
    print(f"  Concurrent instances: {instances}")
    print(f"  Threads per instance: {threads_per_instance}")
    print(f"  Total threads: {instances * threads_per_instance}")
    if timeout:
        print(f"  Timeout per case: {timeout}s")
    if log_interval:
        print(f"  Status log interval: {log_interval}s")
    print(f"{'='*80}\n")

    results = []
    start_time = time.time()
    last_log_time = start_time
    log_count = 0

    # Create a queue for log messages from subprocesses
    from multiprocessing import Manager

    manager = Manager()
    log_queue = manager.Queue()
    manager_ref = manager  # Keep reference for cleanup

    # Thread to read and print log messages from subprocesses
    # Use a lock to ensure atomic writes (standard pattern for multiprocessing logging)
    print_lock = threading.Lock()

    def log_reader():
        while True:
            try:
                msg = log_queue.get(timeout=0.1)
                if msg is None:  # Sentinel to stop
                    break
                # Print immediately with lock to ensure atomic writes
                with print_lock:
                    print(msg, end="", flush=True)
            except:
                continue

    log_thread = threading.Thread(target=log_reader, daemon=True)
    log_thread.start()

    # Use ProcessPoolExecutor for true parallelism
    # Manual management (not using 'with') so we can control shutdown behavior
    executor = ProcessPoolExecutor(max_workers=instances)
    global _executor_ref
    _executor_ref = executor
    try:
        futures = {}
        instance_id = 0

        # Create multiple instances per test case
        for test_case in test_cases:
            n = test_case["n"]

            # For interpolation, calculate divide-and-conquer start points
            start_points = None
            if method == "interpolation":
                sys.path.insert(
                    0, str(Path(__file__).parent.parent / "trapezoid_interpolation")
                )
                from interpolation_factor import calculate_divide_conquer_start_points

                total_threads = instances * threads_per_instance
                start_points = calculate_divide_conquer_start_points(n, total_threads)
                print(
                    f"  Calculated {len(start_points)} divide-and-conquer start points",
                    flush=True,
                )

            # For Fermat, calculate instance-specific a ranges to avoid overlap
            fermat_ranges = None
            if method == "fermat":
                sys.path.insert(
                    0, str(Path(__file__).parent.parent / "fermat_factorization")
                )
                from fermat_factor import get_row
                import math

                # Calculate total a range bounds (same for all instances)
                row = get_row(n)
                total_a_min = row

                # Upper bound: approximately ceil(n/5) - similar to Interpolation's h=5 limit
                if n < 2**63:
                    total_a_max_approx = math.ceil(n / 5)
                else:
                    total_a_max_approx = (
                        n + 4
                    ) // 5  # Equivalent to ceil(n/5) for integers

                if total_a_max_approx <= total_a_min:
                    total_a_max_approx = total_a_min + 1000  # Fallback

                total_a_max = total_a_max_approx
                total_a_range = total_a_max - total_a_min

                # Divide the total range among instances
                # Instance 1 gets range [a_min, a_min + range/instances)
                # Instance 2 gets range [a_min + range/instances, a_min + 2*range/instances)
                # etc.
                instance_range = total_a_range / instances
                fermat_ranges = []
                for instance_idx in range(instances):
                    instance_a_min = total_a_min + int(instance_idx * instance_range)
                    if instance_idx == instances - 1:
                        # Last instance gets up to total_a_max
                        instance_a_max = total_a_max
                    else:
                        instance_a_max = total_a_min + int(
                            (instance_idx + 1) * instance_range
                        )
                    fermat_ranges.append((instance_a_min, instance_a_max))

            # Create 'instances' number of instances for this test case
            for instance_idx in range(instances):
                instance_id += 1

                if method == "fermat":
                    if not patterns_path:
                        patterns_path = str(
                            Path(__file__).parent.parent
                            / "fermat_factorization"
                            / "data"
                            / "mod_row_bin_hex_lookup.csv"
                        )
                    # Get instance-specific a range
                    instance_a_min, instance_a_max = (
                        fermat_ranges[instance_idx] if fermat_ranges else (None, None)
                    )
                    future = executor.submit(
                        run_fermat_instance,
                        n,
                        patterns_path,
                        instance_id,
                        threads_per_instance,
                        timeout,
                        log_interval,
                        log_queue,
                        instance_a_min,
                        instance_a_max,
                    )
                else:  # interpolation
                    # Assign start points for this instance's threads
                    instance_start_points = None
                    if start_points:
                        # Each instance gets threads_per_instance consecutive start points
                        start_idx = instance_idx * threads_per_instance
                        end_idx = start_idx + threads_per_instance
                        instance_start_points = start_points[start_idx:end_idx]

                    future = executor.submit(
                        run_interpolation_instance,
                        n,
                        instance_id,
                        threads_per_instance,
                        timeout,
                        log_interval,
                        log_queue,
                        instance_start_points,
                    )

                futures[future] = (n, instance_id)

        # Collect results as they complete
        completed = 0
        while futures:
            # Periodic batch-level status logging
            current_time = time.time()
            if log_interval and current_time - last_log_time >= log_interval:
                log_count += 1
                elapsed = current_time - start_time
                elapsed_mins = elapsed / 60
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                remaining = len(futures)
                print(f"\n📊 [{timestamp}] Batch Status Update #{log_count}")
                print(f"   Elapsed: {elapsed_mins:.1f} min")
                print(f"   Completed: {completed}/{len(test_cases)}")
                print(f"   Remaining: {remaining}")
                print(
                    f"   Success rate: {100*sum(1 for r in results if r['success'])/max(1, completed):.1f}%"
                )
                last_log_time = current_time

            # Check for interruption
            global _interrupted
            if _interrupted:
                print("\n⚠️  Interruption detected. Stopping batch processing...", flush=True)
                break

            # Check for completed futures (with timeout to allow logging)
            try:
                for future in as_completed(futures, timeout=1.0):
                    n, instance_id = futures.pop(future)
                    try:
                        result = future.result()
                        results.append(result)
                        completed += 1

                        status = "✓" if result["success"] else "✗"
                        print(
                            f"[{completed}/{len(test_cases)}] {status} n={n} "
                            f"({result['time']:.4f}s)"
                        )
                        if result["success"]:
                            print(f"    → {result['f_1']} × {result['f_2']} = {n}")
                        else:
                            print(f"    → Error: {result.get('error', 'Unknown')}")
                    except Exception as e:
                        results.append(
                            {
                                "instance_id": instance_id,
                                "n": n,
                                "method": method,
                                "success": False,
                                "time": 0,
                                "error": str(e),
                            }
                        )
                        completed += 1
                        print(f"[{completed}/{len(test_cases)}] ✗ n={n} (Error: {e})")
            except TimeoutError:
                # No futures completed in timeout period, continue to check logging
                continue
    finally:
        # Clear global reference
        _executor_ref = None
        
        # Explicitly shutdown executor with wait=False to avoid hanging
        # This is critical for Fermat which uses nested ProcessPoolExecutors
        process_pids_to_kill = []
        try:
            # Collect process PIDs before shutdown for reliable cleanup
            if hasattr(executor, "_processes"):
                for process in executor._processes.values():
                    if process.is_alive() and hasattr(process, "pid") and process.pid:
                        process_pids_to_kill.append(process.pid)
        except Exception:
            pass

        try:
            executor.shutdown(wait=False, cancel_futures=True)
        except Exception:
            pass

        # Brief sleep to allow processes to start terminating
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

    total_time = time.time() - start_time
    batch_end_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Cleanup sequence - use non-blocking operations to prevent hanging
    # Standard pattern: don't wait on multiprocessing cleanup operations

    # 1. Try to signal log reader to stop (non-blocking)
    try:
        # Use put_nowait to avoid blocking - if queue is full, we'll skip
        log_queue.put_nowait(None)
    except Exception:
        # Queue might be closed or full - that's okay, log reader will timeout
        pass

    # 2. Drain any remaining messages from the queue (non-blocking, limited)
    try:
        for _ in range(100):  # Limit to prevent infinite loops
            try:
                msg = log_queue.get_nowait()
                if msg is None:
                    break
                # Print any remaining messages
                with print_lock:
                    print(msg, end="", flush=True)
            except:
                break
    except Exception:
        pass

    # 3. Join the log reader thread with timeout (it's a daemon, so won't block exit)
    try:
        log_thread.join(timeout=0.5)  # Short timeout
    except Exception:
        pass

    # 4. Don't close queue or call manager.shutdown() - these can hang
    # The manager and queue will be cleaned up automatically on process exit
    # Forcing cleanup can cause deadlocks, especially with nested ProcessPoolExecutors

    print(f"\n{'='*80}")
    print(f"Batch completed at {batch_end_timestamp}")
    print(f"  Total time: {total_time:.2f}s ({total_time/60:.1f} minutes)")
    print(f"  Started: {batch_start_timestamp}")
    print(f"  Success: {sum(1 for r in results if r['success'])}/{len(results)}")
    print(f"  Failed: {sum(1 for r in results if not r['success'])}/{len(results)}")
    print(f"{'='*80}")

    return results


def save_results(results: List[Dict], output_file: str):
    """Save batch results to CSV."""
    if not results:
        return

    fieldnames = [
        "instance_id",
        "n",
        "method",
        "success",
        "time",
        "f_1",
        "f_2",
        "threads",
    ]

    # Add method-specific fields
    if any("checks" in r for r in results):
        fieldnames.append("checks")
        fieldnames.append("s_index")
    if any("iterations" in r for r in results):
        fieldnames.append("iterations")
    if any("error" in r for r in results):
        fieldnames.append("error")

    with open(output_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for result in results:
            writer.writerow(result)

    print(f"\n✓ Results saved to {output_file}")


def print_detailed_summary_from_log(log_file: str, method: str):
    """Print detailed summary from log file (positions covered, operations, est time)."""
    try:
        log_path = Path(log_file)
        if not log_path.exists():
            return

        # Quick read - no delay, just try to read
        # Use existing extraction function (it's already optimized)
        metrics = _extract_thread_metrics_from_log(log_file, method.capitalize())

        if not metrics:
            return

        print(f"\n{'='*80}")
        print(f"DETAILED SUMMARY ({method.upper()})")
        print(f"{'='*80}\n")

        # Positions covered
        if "total_positions_covered" in metrics:
            print(f"Total Positions Covered: {metrics['total_positions_covered']:,}")

        # Operations
        if method == "fermat" and "total_checks_from_log" in metrics:
            print(f"Total Checks: {metrics['total_checks_from_log']:,}")
        elif method == "interpolation" and "total_iterations_from_log" in metrics:
            print(f"Total Iterations: {metrics['total_iterations_from_log']:,}")

        # Progress
        if "avg_progress_pct" in metrics:
            print(f"Average Progress: {metrics['avg_progress_pct']:.8f}%")

        # Try to extract estimated completion time (quick check only)
        # Only look for Final Thread Summary - skip complex calculations to avoid hanging
        try:
            # Quick check - just read a small portion of the end of the file
            with open(log_file, "rb") as f:
                # Read last 50KB (should contain Final Thread Summary if it exists)
                try:
                    f.seek(-50000, 2)  # Seek to 50KB from end
                except OSError:
                    f.seek(0)  # File too small, read from start
                content_tail = f.read().decode("utf-8", errors="ignore")

            import re

            # Look for est_completion in Final Thread Summary
            est_pattern = r"est_completion=([^|\n]+)"
            est_matches = re.findall(est_pattern, content_tail)
            if est_matches:
                for est in est_matches:
                    est = est.strip()
                    if est and est != "N/A":
                        print(f"Estimated Completion: {est}")
                        break
            elif "Final Thread Summary" not in content_tail:
                # Only show message if we're sure there's no Final Thread Summary
                print(
                    "Estimated Completion: N/A (processes terminated before final summary)"
                )
        except Exception:
            # Skip estimated completion if there's any error - don't let it block
            pass

        print(f"{'='*80}\n")
    except Exception:
        # Silently fail - this is optional
        pass


def print_summary(results: List[Dict]):
    """Print summary statistics."""
    if not results:
        return

    successful = [r for r in results if r["success"]]
    failed = [r for r in results if not r["success"]]

    print(f"\n{'='*80}")
    print("SUMMARY STATISTICS")
    print(f"{'='*80}\n")

    print(f"Total cases: {len(results)}")
    print(f"Successful: {len(successful)} ({100*len(successful)/len(results):.1f}%)")
    print(f"Failed: {len(failed)} ({100*len(failed)/len(results):.1f}%)")

    # Calculate totals from ALL results (successful and failed)
    all_checks = sum(r.get("checks", 0) for r in results if "checks" in r)
    all_iterations = sum(r.get("iterations", 0) for r in results if "iterations" in r)

    if successful:
        times = [r["time"] for r in successful]
        print(f"\nTiming (successful cases):")
        print(f"  Mean: {sum(times)/len(times):.6f}s")
        print(f"  Min: {min(times):.6f}s")
        print(f"  Max: {max(times):.6f}s")
        print(f"  Total: {sum(times):.6f}s")

        # Method-specific stats
        if "checks" in successful[0]:
            checks = [r.get("checks", 0) for r in successful]
            print(f"\nFermat-specific (successful cases):")
            print(f"  Total checks: {sum(checks):,}")
            print(f"  Mean checks: {sum(checks)/len(checks):.1f}")

        if "iterations" in successful[0]:
            iterations = [r.get("iterations", 0) for r in successful]
            print(f"\nInterpolation-specific (successful cases):")
            print(f"  Total iterations: {sum(iterations):,}")
            print(f"  Mean iterations: {sum(iterations)/len(iterations):.1f}")

    # Show totals from all cases (including failed)
    if all_checks > 0:
        print(f"\nTotal Operations (all cases):")
        print(f"  Total checks: {all_checks:,}")
    if all_iterations > 0:
        if all_checks == 0:  # Only print header if we haven't already
            print(f"\nTotal Operations (all cases):")
        print(f"  Total iterations: {all_iterations:,}")

    if failed:
        print(f"\nFailures:")
        for r in failed[:10]:  # Show first 10 failures
            print(f"  n={r['n']}: {r.get('error', 'Unknown error')}")
        if len(failed) > 10:
            print(f"  ... and {len(failed) - 10} more")


def compare_methods_summary(
    fermat_csv: Optional[str] = None,
    interp_csv: Optional[str] = None,
    fermat_log: Optional[str] = None,
    interp_log: Optional[str] = None,
):
    """Compare summary metrics from Fermat and Interpolation batch runs."""
    print(f"\n{'='*80}")
    print("METHOD COMPARISON SUMMARY")
    print(f"{'='*80}\n")

    fermat_metrics = {}
    interp_metrics = {}

    # Load Fermat results if CSV provided
    if fermat_csv and Path(fermat_csv).exists():
        fermat_results = load_batch_results(fermat_csv)
        if fermat_results:
            fermat_metrics = {
                "total_cases": len(fermat_results),
                "successful": sum(1 for r in fermat_results if r.get("success", False)),
                "failed": sum(1 for r in fermat_results if not r.get("success", False)),
                "total_time": sum(r.get("time", 0) for r in fermat_results),
                "total_checks": sum(r.get("checks", 0) for r in fermat_results),
                "method": "Fermat",
            }
            if fermat_metrics["successful"] > 0:
                successful = [r for r in fermat_results if r.get("success", False)]
                fermat_metrics["mean_time"] = sum(
                    r.get("time", 0) for r in successful
                ) / len(successful)
                fermat_metrics["mean_checks"] = sum(
                    r.get("checks", 0) for r in successful
                ) / len(successful)

    # Load Interpolation results if CSV provided
    if interp_csv and Path(interp_csv).exists():
        interp_results = load_batch_results(interp_csv)
        if interp_results:
            interp_metrics = {
                "total_cases": len(interp_results),
                "successful": sum(1 for r in interp_results if r.get("success", False)),
                "failed": sum(1 for r in interp_results if not r.get("success", False)),
                "total_time": sum(r.get("time", 0) for r in interp_results),
                "total_iterations": sum(r.get("iterations", 0) for r in interp_results),
                "method": "Interpolation",
            }
            if interp_metrics["successful"] > 0:
                successful = [r for r in interp_results if r.get("success", False)]
                interp_metrics["mean_time"] = sum(
                    r.get("time", 0) for r in successful
                ) / len(successful)
                interp_metrics["mean_iterations"] = sum(
                    r.get("iterations", 0) for r in successful
                ) / len(successful)

    # Extract thread summary metrics from log files if provided
    if fermat_log and Path(fermat_log).exists():
        log_metrics = _extract_thread_metrics_from_log(fermat_log, "Fermat")
        # Always update with log metrics (they're more complete)
        fermat_metrics.update(log_metrics)
        # Use checks from log if CSV doesn't have them or log has more
        if "total_checks_from_log" in log_metrics:
            csv_checks = fermat_metrics.get("total_checks", 0)
            log_checks = log_metrics.get("total_checks_from_log", 0)
            if log_checks > csv_checks:
                fermat_metrics["total_checks"] = log_checks
    if interp_log and Path(interp_log).exists():
        log_metrics = _extract_thread_metrics_from_log(interp_log, "Interpolation")
        # Always update with log metrics (they're more complete)
        interp_metrics.update(log_metrics)
        # Use iterations from log if CSV doesn't have them or log has more
        if "total_iterations_from_log" in log_metrics:
            csv_iterations = interp_metrics.get("total_iterations", 0)
            log_iterations = log_metrics.get("total_iterations_from_log", 0)
            if log_iterations > csv_iterations:
                interp_metrics["total_iterations"] = log_iterations

    # Print comparison table
    if fermat_metrics or interp_metrics:
        print(f"{'Metric':<30} {'Fermat':<30} {'Interpolation':<30}")
        print(f"{'-'*30} {'-'*30} {'-'*30}")

        # Success rate
        f_success_pct = (
            f"{100*fermat_metrics.get('successful', 0)/max(1, fermat_metrics.get('total_cases', 1)):.1f}%"
            if fermat_metrics.get("total_cases", 0) > 0
            else "N/A"
        )
        i_success_pct = (
            f"{100*interp_metrics.get('successful', 0)/max(1, interp_metrics.get('total_cases', 1)):.1f}%"
            if interp_metrics.get("total_cases", 0) > 0
            else "N/A"
        )
        print(f"{'Success Rate':<30} {f_success_pct:<30} {i_success_pct:<30}")

        # Total time
        f_time = (
            f"{fermat_metrics.get('total_time', 0):.2f}s"
            if fermat_metrics.get("total_time", 0) > 0
            else "N/A"
        )
        i_time = (
            f"{interp_metrics.get('total_time', 0):.2f}s"
            if interp_metrics.get("total_time", 0) > 0
            else "N/A"
        )
        print(f"{'Total Time':<30} {f_time:<30} {i_time:<30}")

        # Mean time (successful cases)
        f_mean_time = (
            f"{fermat_metrics.get('mean_time', 0):.2f}s"
            if fermat_metrics.get("mean_time", 0) > 0
            else "N/A"
        )
        i_mean_time = (
            f"{interp_metrics.get('mean_time', 0):.2f}s"
            if interp_metrics.get("mean_time", 0) > 0
            else "N/A"
        )
        print(f"{'Mean Time (successful)':<30} {f_mean_time:<30} {i_mean_time:<30}")

        # Total operations (checks/iterations) - show even if 0
        f_ops = (
            f"{fermat_metrics.get('total_checks', 0):,}"
            if "total_checks" in fermat_metrics
            else "N/A"
        )
        i_ops = (
            f"{interp_metrics.get('total_iterations', 0):,}"
            if "total_iterations" in interp_metrics
            else "N/A"
        )
        print(f"{'Total Operations':<30} {f_ops:<30} {i_ops:<30}")

        # Mean operations per successful case
        f_mean_ops = (
            f"{fermat_metrics.get('mean_checks', 0):,.0f}"
            if fermat_metrics.get("mean_checks", 0) > 0
            else "N/A"
        )
        i_mean_ops = (
            f"{interp_metrics.get('mean_iterations', 0):,.0f}"
            if interp_metrics.get("mean_iterations", 0) > 0
            else "N/A"
        )
        print(f"{'Mean Operations (successful)':<30} {f_mean_ops:<30} {i_mean_ops:<30}")

        # Total positions covered (from logs) - show for both methods
        f_pos = (
            f"{fermat_metrics.get('total_positions_covered', 0):,}"
            if "total_positions_covered" in fermat_metrics
            else "N/A"
        )
        i_pos = (
            f"{interp_metrics.get('total_positions_covered', 0):,}"
            if "total_positions_covered" in interp_metrics
            else "N/A"
        )
        print(f"{'Total Positions Covered':<30} {f_pos:<30} {i_pos:<30}")

        if fermat_metrics.get("avg_progress_pct") is not None:
            f_prog = f"{fermat_metrics.get('avg_progress_pct', 0):.8f}%"
            print(f"{'Avg Progress %':<30} {f_prog:<30} {'N/A':<30}")
        if interp_metrics.get("avg_progress_pct") is not None:
            i_prog = f"{interp_metrics.get('avg_progress_pct', 0):.8f}%"
            print(f"{'Avg Progress %':<30} {'N/A':<30} {i_prog:<30}")

        # Estimated completion time (based on progress through ranges)
        f_est = _calculate_estimated_completion(
            fermat_log,
            fermat_metrics.get("total_positions_covered"),
            fermat_metrics.get("total_time"),
        )
        i_est = _calculate_estimated_completion(
            interp_log,
            interp_metrics.get("total_positions_covered"),
            interp_metrics.get("total_time"),
        )
        print(f"{'Est. Completion Time':<30} {f_est:<30} {i_est:<30}")

        print(f"{'-'*90}\n")
    else:
        print("No comparison data available.\n")


def _calculate_estimated_completion(
    log_file: Optional[str],
    positions_covered: Optional[int],
    elapsed_time: Optional[float],
) -> str:
    """Calculate estimated completion time based on progress through thread ranges.

    Args:
        log_file: Path to log file (to extract thread ranges)
        positions_covered: Total positions covered so far
        elapsed_time: Total elapsed time in seconds

    Returns:
        Formatted string with estimated completion time or "N/A"
    """
    if not log_file or not Path(log_file).exists():
        return "N/A"

    if positions_covered is None or positions_covered == 0:
        return "N/A"

    if elapsed_time is None or elapsed_time <= 0:
        return "N/A"

    try:
        # Read log file (limit size to avoid hanging)
        with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read(500000)  # Limit to 500KB

        import re

        # Extract thread ranges from initial setup
        # Fermat pattern: "Thread X: a_start=Y to a_max=Z"
        # Interpolation pattern: "Thread X: ... r_b_start=Y ... r_b_max=Z"
        total_range = 0

        # Try Fermat pattern first (a_start to a_max)
        fermat_pattern = r"Thread (\d+):\s*a_start=(\d+)\s+to\s+a_max=(\d+)"
        fermat_matches = re.findall(fermat_pattern, content)

        if fermat_matches:
            for thread_id, a_start_str, a_max_str in fermat_matches:
                a_start = int(a_start_str)
                a_max = int(a_max_str)
                thread_range = a_max - a_start
                if thread_range > 0:
                    total_range += thread_range
        else:
            # Try Interpolation pattern (r_b= and r_b_max=)
            # Format: "Thread X: r_t=..., r_b=Y, ..., r_b_max=Z, ..."
            interp_pattern = r"Thread (\d+):.*?r_b=(\d+).*?r_b_max=(\d+)"
            interp_matches = re.findall(interp_pattern, content)

            if interp_matches:
                for thread_id, r_b_str, r_b_max_str in interp_matches:
                    r_b = int(r_b_str)
                    r_b_max = int(r_b_max_str)
                    thread_range = r_b_max - r_b
                    if thread_range > 0:
                        total_range += thread_range

        if total_range == 0:
            return "N/A"

        # Calculate rate (positions per second)
        rate = positions_covered / elapsed_time

        if rate <= 0:
            return "N/A"

        # Calculate remaining positions
        remaining_positions = total_range - positions_covered

        if remaining_positions <= 0:
            return "Complete"

        # Calculate estimated time remaining
        est_seconds = remaining_positions / rate
        est_years = est_seconds / (86400 * 365.25)

        # Format estimate
        if est_years < 1:
            est_days = est_years * 365.25
            if est_days < 1:
                est_hours = est_days * 24
                if est_hours < 1:
                    est_mins = est_hours * 60
                    return f"{est_mins:.1f} min"
                return f"{est_hours:.1f} hours"
            return f"{est_days:.1f} days"
        elif est_years < 1000:
            return f"{est_years:.2f} years"
        else:
            return f"{est_years:.2e} years"

    except Exception:
        # If any error occurs, return N/A - don't let it block
        return "N/A"


def _extract_thread_metrics_from_log(log_file: str, method: str) -> Dict:
    """Extract thread summary metrics from a log file."""
    metrics = {}
    try:
        with open(log_file, "r") as f:
            content = f.read()

        # Extract positions_covered, progress, and est_completion from Final Thread Summary
        import re

        if method == "Fermat":
            # First try to extract from Final Thread Summary (most accurate)
            pattern = r"positions_covered=([\d,]+)\s+\|\s+progress=([\d.]+)%"
            matches = re.findall(pattern, content)
            if matches:
                positions = [int(m[0].replace(",", "")) for m in matches]
                progress = [float(m[1]) for m in matches]
                metrics["total_positions_covered"] = sum(positions)
                metrics["avg_progress_pct"] = (
                    sum(progress) / len(progress) if progress else 0
                )
            else:
                # Fallback: extract from last status update using position_cycles
                # Try to find the last status update by looking for the highest status update number
                status_update_pattern = r"Status Update #(\d+)"
                all_updates = re.findall(status_update_pattern, content)
                if all_updates:
                    max_update = max(int(n) for n in all_updates)
                    # Find the section after the highest status update
                    pattern1 = rf"\[Instance \d+\]\s*📊\s*\[.*?\]\s*Status Update #{max_update}"
                    pattern2 = rf"Status Update #{max_update}"
                    match = re.search(pattern1, content) or re.search(pattern2, content)
                    if match:
                        last_section = content[match.end() :]
                        position_cycles_pattern = r"position_cycles=([\d,]+)"
                        position_matches = re.findall(
                            position_cycles_pattern, last_section
                        )
                        if position_matches:
                            positions = [
                                int(m.replace(",", "")) for m in position_matches
                            ]
                            metrics["total_positions_covered"] = sum(positions)
                # Last resort: extract all position_cycles and take the last set (assuming 8 threads = 2 instances × 4 threads)
                if "total_positions_covered" not in metrics:
                    position_cycles_pattern = r"position_cycles=([\d,]+)"
                    position_matches = re.findall(position_cycles_pattern, content)
                    if position_matches:
                        positions = [int(m.replace(",", "")) for m in position_matches]
                        # Take the last 8 values (assuming 2 instances × 4 threads)
                        metrics["total_positions_covered"] = (
                            sum(positions[-8:])
                            if len(positions) >= 8
                            else sum(positions)
                        )

            # Also try to extract total checks from status updates if available
            # Pattern: "Total checks: X.XXM | Rate: Y.YYM/s"
            checks_pattern = r"Total checks:\s+([\d.]+)([KM]?)"
            checks_matches = re.findall(checks_pattern, content)
            if checks_matches:
                # Sum all checks found (convert K/M suffixes)
                total_checks = 0
                for val, suffix in checks_matches:
                    val_float = float(val)
                    if suffix == "K":
                        total_checks += int(val_float * 1000)
                    elif suffix == "M":
                        total_checks += int(val_float * 1000000)
                    else:
                        total_checks += int(val_float)
                # Only update if we found checks and it's higher than CSV value
                if total_checks > 0:
                    metrics["total_checks_from_log"] = total_checks

        elif method == "Interpolation":
            # First try to extract from Final Thread Summary (most accurate)
            pattern = r"positions_covered=([\d,]+)\s+\|\s+progress=([\d.]+)%"
            matches = re.findall(pattern, content)
            if matches:
                positions = [int(m[0].replace(",", "")) for m in matches]
                progress = [float(m[1]) for m in matches]
                metrics["total_positions_covered"] = sum(positions)
                metrics["avg_progress_pct"] = (
                    sum(progress) / len(progress) if progress else 0
                )
            else:
                # Fallback: extract from last status update using position_cycles
                # Try to find the last status update by looking for the highest status update number
                status_update_pattern = r"Status Update #(\d+)"
                all_updates = re.findall(status_update_pattern, content)
                if all_updates:
                    max_update = max(int(n) for n in all_updates)
                    # Find the section after the highest status update
                    pattern1 = rf"\[Instance \d+\]\s*📊\s*\[.*?\]\s*Status Update #{max_update}"
                    pattern2 = rf"Status Update #{max_update}"
                    match = re.search(pattern1, content) or re.search(pattern2, content)
                    if match:
                        last_section = content[match.end() :]
                        position_cycles_pattern = r"position_cycles=([\d,]+)"
                        position_matches = re.findall(
                            position_cycles_pattern, last_section
                        )
                        if position_matches:
                            positions = [
                                int(m.replace(",", "")) for m in position_matches
                            ]
                            metrics["total_positions_covered"] = sum(positions)
                # Last resort: extract all position_cycles and take the last set (assuming 8 threads = 2 instances × 4 threads)
                if "total_positions_covered" not in metrics:
                    position_cycles_pattern = r"position_cycles=([\d,]+)"
                    position_matches = re.findall(position_cycles_pattern, content)
                    if position_matches:
                        positions = [int(m.replace(",", "")) for m in position_matches]
                        # Take the last 8 values (assuming 2 instances × 4 threads)
                        metrics["total_positions_covered"] = (
                            sum(positions[-8:])
                            if len(positions) >= 8
                            else sum(positions)
                        )

            # Extract iterations from status updates
            # Find the last status update block before "Final Thread Summary" to avoid double-counting
            # Split content by "Final Thread Summary" and get the last status update before it
            parts = content.split("Final Thread Summary")
            if len(parts) > 1:
                # Get content before final summary
                before_final = parts[-2] if len(parts) > 1 else content
                # Find all status update blocks (between "Status Update #" markers)
                status_blocks = re.split(r"Status Update #\d+", before_final)
                if status_blocks:
                    # Get the last status update block
                    last_block = status_blocks[-1]
                    # Extract iterations from this block only
                    iterations_pattern = r"iterations=([\d,]+)"
                    iterations_matches = re.findall(iterations_pattern, last_block)
                    if iterations_matches:
                        # Sum iterations from the last status update
                        total_iterations = sum(
                            int(m.replace(",", "")) for m in iterations_matches
                        )
                        if total_iterations > 0:
                            metrics["total_iterations_from_log"] = total_iterations
            else:
                # No final summary found, extract from all status updates (may double-count)
                iterations_pattern = r"iterations=([\d,]+)"
                iterations_matches = re.findall(iterations_pattern, content)
                if iterations_matches:
                    # Sum all iterations found (approximation)
                    total_iterations = sum(
                        int(m.replace(",", "")) for m in iterations_matches
                    )
                    if total_iterations > 0:
                        metrics["total_iterations_from_log"] = total_iterations

    except Exception as e:
        # Silently fail - log parsing is optional
        pass

    return metrics


def main():
    parser = argparse.ArgumentParser(
        description="Batch factorization with multiple concurrent instances",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run 4 Fermat instances, 2 threads each (8 total threads)
  python batch_factor.py --method fermat --instances 4 --threads 2 --input data/semiprimes.csv

  # Run 5 Interpolation instances, 2 threads each (10 total threads)
  python batch_factor.py --method interpolation --instances 5 --threads 2 --input data/semiprimes.csv

  # Test with specific numbers
  python batch_factor.py --method fermat --numbers 209 899 995 --instances 3 --threads 2
        """,
    )
    parser.add_argument(
        "--method",
        type=str,
        choices=["fermat", "interpolation"],
        required=True,
        help="Factorization method to use",
    )
    parser.add_argument(
        "--input",
        type=str,
        help="Input CSV file with test cases (columns: n, f_1, f_2)",
    )
    parser.add_argument(
        "--numbers",
        type=int,
        nargs="+",
        help="Specific numbers to factor (alternative to --input)",
    )
    parser.add_argument(
        "--instances",
        type=int,
        default=1,
        help="Number of concurrent instances to run (default: 1)",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=1,
        help="Number of threads per instance (default: 1)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=None,
        help="Timeout per test case in seconds (default: no timeout)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output CSV file (default: results/batch_YYYYMMDD_HHMMSS.csv)",
    )
    parser.add_argument(
        "--patterns",
        type=str,
        default=None,
        help="Path to mod-16 patterns CSV (Fermat only, default: auto-detect)",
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
        help="Status log interval in seconds for batch progress (default: no batch-level logging). Individual instances may log if timeout is long.",
    )
    parser.add_argument(
        "--log-file",
        type=str,
        default=None,
        help="Optional log file path to extract detailed summary from (positions covered, operations, est time).",
    )

    args = parser.parse_args()

    # Register signal handlers for graceful interruption
    # Note: SIGTSTP (Ctrl+Z) cannot be caught - use Ctrl+C instead
    signal.signal(signal.SIGINT, _signal_handler)
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, _signal_handler)
    
    # Print warning about Ctrl+Z
    print("⚠️  Note: Use Ctrl+C to interrupt gracefully. Ctrl+Z will suspend the process and may cause broken pipes.", flush=True)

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

    # Set patterns path for Fermat
    patterns_path = args.patterns
    if args.method == "fermat" and not patterns_path:
        patterns_path = str(
            Path(__file__).parent.parent
            / "fermat_factorization"
            / "data"
            / "mod_row_bin_hex_lookup.csv"
        )

    # Run batch
    results = run_batch(
        test_cases,
        args.method,
        args.instances,
        args.threads,
        args.timeout,
        patterns_path,
        args.log_interval,
    )

    # Save results
    if args.output:
        output_path = Path(__file__).parent / args.output
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = (
            Path(__file__).parent / "results" / f"batch_{args.method}_{timestamp}.csv"
        )
        output_path.parent.mkdir(exist_ok=True)

    save_results(results, str(output_path))

    # Print summary
    print_summary(results)

    # Print detailed summary from log if available (positions covered, operations, est time)
    # Keep it simple and fast to avoid hanging
    log_file = args.log_file
    if log_file and Path(log_file).exists():
        try:
            print_detailed_summary_from_log(log_file, args.method)
        except Exception:
            # If extraction fails for any reason, skip it - don't block exit
            pass

    # Don't call gc.collect() - it can hang with multiprocessing
    # Force exit immediately to prevent hangs from multiprocessing cleanup
    import sys

    sys.stdout.flush()
    sys.stderr.flush()
    sys.exit(0)


if __name__ == "__main__":
    main()
