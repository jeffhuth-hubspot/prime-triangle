#!/usr/bin/env python3
"""
Interpolation Factorization using Prime Triangle geometry.

For an ODD composite number n = f_1 × f_2, we use an iterative interpolation method:
1. Start with a triangle section of r rows (from 1 to r², where r = ceil(√n))
2. Remove x = ceil(√g) rows from the top (where g = r² - n is the gap)
3. This creates an isosceles trapezoid with height h = r - x
4. Iteratively adjust by:
   - Adding rows to the bottom if t < n
   - Removing rows from the top if t > n
5. When t = n, the factors are:
   - f_1 = h (height of the trapezoid)
   - f_2 = n/h (average row length, which equals the middle row length)

The key insight: after the initial square root calculation, we only need
addition and subtraction operations - no more expensive square roots!

NOTE: This method works for:
- ODD composite numbers (n mod 6 can be 1, 3, or 5)
- EVEN composite numbers where n mod 4 = 0 (algorithm converges)
- EVEN composite numbers where n mod 4 = 2 (returns 2 × n/2 immediately)

For semiprimes, it finds the two prime factors. For other composites, it finds
a factor pair (which may not be prime factors).
"""

import math
import argparse
import time
import sys
import multiprocessing
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from typing import Optional, Tuple, Dict, List
from sympy import factorint
from functools import lru_cache

# Set multiprocessing start method to 'spawn' on macOS for better compatibility
# This prevents issues with fork() on macOS and ensures clean process cleanup
if sys.platform == "darwin":
    try:
        multiprocessing.set_start_method("spawn", force=True)
    except RuntimeError:
        # Already set, ignore
        pass


@lru_cache(maxsize=1000)
def tiles_added_by_k_rows(r_b: int, k: int) -> int:
    """Calculate tiles added when adding k rows starting at r_b.

    Formula: 2k*r_b + k²
    Cached for frequently used (r_b, k) pairs during optimization.
    """
    return 2 * k * r_b + k * k


def is_valid_height(h: int, n: int) -> bool:
    """Check if height h is valid for factorization of n.

    For odd composites:
    - h must be odd
    - h must divide n

    For semiprimes with n mod 6 ∈ {1,5}:
    - h mod 6 ∈ {1,5}

    Uses caching to avoid repeated factorint calls for the same (h, n) pair.
    """
    # Check cache first
    cache_key = (h, n)
    if cache_key in _valid_height_cache:
        return _valid_height_cache[cache_key]

    # h must divide n
    if n % h != 0:
        _valid_height_cache[cache_key] = False
        return False

    # For odd composites, h must be odd
    if n % 2 == 1 and h % 2 == 0:
        _valid_height_cache[cache_key] = False
        return False

    # For semiprimes with n mod 6 ∈ {1,5}, h mod 6 ∈ {1,5}
    # Cache the semiprime check result per n to avoid repeated factorint calls
    n_semiprime_key = (n, "semiprime")
    if n_semiprime_key not in _valid_height_cache:
        factors = factorint(n)
        is_semiprime = sum(factors.values()) == 2
        _valid_height_cache[n_semiprime_key] = is_semiprime

    is_semiprime = _valid_height_cache[n_semiprime_key]
    if is_semiprime and n % 6 in {1, 5}:
        if h % 6 not in {1, 5}:
            _valid_height_cache[cache_key] = False
            return False

    _valid_height_cache[cache_key] = True
    return True


def newton_isqrt(n: int) -> int:
    """Integer square root using Newton's method.

    Faster than math.sqrt for very large numbers.
    Returns floor(sqrt(n)).
    """
    if n < 0:
        raise ValueError("Square root of negative number")
    if n == 0:
        return 0

    # Initial guess: 2^((bit_length + 1) // 2)
    x = 1 << ((n.bit_length() + 1) >> 1)

    while True:
        x1 = (x + n // x) >> 1
        if x1 >= x:
            return x
        x = x1


@lru_cache(maxsize=100)
def get_row_and_gap(n: int) -> Tuple[int, int]:
    """Get the row number and gap for n in the Prime Triangle.

    Args:
        n: The number to analyze

    Returns:
        Tuple of (row, gap) where:
        - row = ceil(√n)
        - gap = row² - n (distance to next perfect square)

    Cached since this is called once per factorization but may be called
    multiple times in multithreaded scenarios or batch processing.
    """
    if n < 2**63:
        row = math.ceil(math.sqrt(n))
    else:
        # Use Newton's method for large numbers
        root = newton_isqrt(n)
        if root * root == n:
            row = root
        else:
            row = root + 1
    gap = row**2 - n
    return row, gap


def calculate_divide_conquer_start_points(
    n: int, total_threads: int
) -> List[Tuple[int, int, int, int, int]]:
    """Calculate divide-and-conquer starting points for each thread.

    Strategy:
    - Top limit: r_t = 1, r_b = r (where r = ceil(√n))
    - Bottom limit: h = 5 (last mod(h,6) ∈ {1,5})
      At h=5: l_m ≈ n/5, r_m = (l_m + 1)/2
    - Divide the range by total_threads
    - Each thread starts at a midpoint r_m where:
      - mod(r_m, 6) ∈ {1, 5}
      - h = ceil(n / r_m)
      - h is odd

    Args:
        n: The number to factor
        total_threads: Total number of threads (instances × threads_per_instance)

    Returns:
        List of (r_t, r_b, h, t, thread_id, r_m_start, r_b_max) tuples for each thread:
        - r_t, r_b, h, t: Initial trapezoid state
        - thread_id: Thread identifier
        - r_m_start: Starting middle row for this thread
        - r_b_max: Maximum bottom row - thread stops when r_b >= r_b_max (next thread's starting r_b, or r_b_bottom for last thread)
    """
    # PRE-CALCULATION: Do Step 1 (gap closing) first to get Thread 0's actual starting r_b
    # This is the r_b after removing ceil(√g) rows from the top
    r, g = get_row_and_gap(n)
    if g > 0:
        if g < 2**63:
            x = math.ceil(math.sqrt(g))
        else:
            root = newton_isqrt(g)
            if root * root == g:
                x = root
            else:
                x = root + 1
    else:
        x = 0

    r_t_0 = x + 1  # Top row (after removing x rows)
    r_b_0 = r  # Bottom row (starts at r)
    h_0 = r - x  # Height of trapezoid

    # For odd numbers, ensure initial height is odd
    if n % 2 == 1 and h_0 % 2 == 0:
        r_b_0 += 1
        h_0 += 1

    # Thread 0's actual starting r_m after gap closing
    r_m_0 = (r_t_0 + r_b_0) // 2

    # Bottom limit: h = 5 (last mod(h,6) ∈ {1,5})
    # At h=5: l_m ≈ n/5, r_m = (l_m + 1)/2
    # For h=5 (odd), r_m is the middle row, so r_b = r_m + (h-1)/2 = r_m + 2
    l_m_bottom = n // 5  # Approximate middle row length for h=5
    r_m_bottom = (l_m_bottom + 1) // 2  # Middle row number: r_m = (l_m + 1)/2

    # Ensure r_m_bottom is valid (mod 6 ∈ {1,5})
    r_m_bottom_valid = r_m_bottom
    for offset in range(0, 100):  # Search within ±100 rows
        candidate = r_m_bottom - offset
        if candidate > r_m_0 and candidate % 6 in {1, 5}:
            r_m_bottom_valid = candidate
            break
        candidate = r_m_bottom + offset
        if candidate > r_m_0 and candidate % 6 in {1, 5}:
            r_m_bottom_valid = candidate
            break

    r_m_bottom = r_m_bottom_valid

    # Calculate r_b_bottom for h=5
    # For h=5 (odd), r_m is the middle row, so:
    # r_t = r_m - (h-1)/2 = r_m - 2
    # r_b = r_t + h - 1 = r_m + 2
    r_b_bottom = r_m_bottom + 2

    # If r_b_bottom is still <= r_b_0, the range is invalid
    if r_b_bottom <= r_b_0:
        # Range is invalid - use single starting point
        t_0 = calculate_trapezoid_tiles(r_t_0, r_b_0)
        return [
            (r_t_0, r_b_0, h_0, t_0, i, r_m_0, r_b_bottom) for i in range(total_threads)
        ]

    # Calculate the range of r_b values and divide evenly across all threads
    # Thread 0 starts at r_b_0, Thread 7 (last) stops at r_b_bottom
    # Divide the range by (total_threads - 1) to get evenly spaced starting points
    r_b_range = r_b_bottom - r_b_0
    if r_b_range <= 0 or total_threads <= 1:
        # Range is too small or only one thread - use single starting point
        t_0 = calculate_trapezoid_tiles(r_t_0, r_b_0)
        return [
            (r_t_0, r_b_0, h_0, t_0, i, r_m_0, r_b_bottom) for i in range(total_threads)
        ]

    # Calculate starting increment: divide total range by (total_threads - 1)
    # For 8 threads: increment = (r_b_bottom - r_b_0) / 7
    # This ensures even distribution:
    # Thread 0: r_b_0 (after gap closing)
    # Thread 1: r_b_0 + 1 * increment
    # Thread 2: r_b_0 + 2 * increment
    # ...
    # Thread 7: r_b_0 + 7 * increment = r_b_bottom
    # Note: Thread 7 starts at r_b_bottom, but its r_b_max is also r_b_bottom
    # To give Thread 7 a search space, we'll start it slightly before r_b_bottom
    starting_increment = r_b_range / (total_threads - 1)

    start_points = []
    for thread_id in range(total_threads):
        # Calculate target r_b for this thread using even distribution
        if thread_id == 0:
            # Thread 0: starts at top (after gap closing)
            target_r_b = r_b_0
        elif thread_id == total_threads - 1:
            # Last thread: start slightly before r_b_bottom to give it a search space
            # Use (total_threads - 1) * increment, which would be r_b_bottom
            # But subtract a small fraction of the increment to ensure r_b < r_b_max
            target_r_b = r_b_0 + ((total_threads - 1) * starting_increment)
            # Subtract 1% of the increment to ensure we're strictly less than r_b_bottom
            target_r_b = int(round(target_r_b - (starting_increment * 0.01)))
        else:
            # Middle threads: evenly spaced increments
            # Thread 1: r_b_0 + 1 * increment
            # Thread 2: r_b_0 + 2 * increment
            # etc.
            target_r_b = r_b_0 + (thread_id * starting_increment)
            target_r_b = int(round(target_r_b))

        # For each thread, we need to construct a trapezoid with target_r_b
        # We need to find r_t and h such that:
        # - The trapezoid has bottom row = target_r_b
        # - h = ceil(n / r_m) where r_m is the middle row
        # - h must be odd for odd n
        # - The trapezoid should approximate n (h * r_m ≈ n)

        # Start by estimating h from target_r_b
        # For a trapezoid with bottom row r_b, the middle row r_m ≈ (r_t + r_b) / 2
        # If we assume r_t ≈ 1 initially, then r_m ≈ (1 + r_b) / 2
        # Then h ≈ ceil(n / r_m) ≈ ceil(2*n / (1 + r_b))
        estimated_r_m = (1 + target_r_b) // 2
        h_target = (n + estimated_r_m - 1) // estimated_r_m  # ceil(n / estimated_r_m)

        # Ensure h is odd for odd n
        if n % 2 == 1 and h_target % 2 == 0:
            h_target += 1

        # Now construct trapezoid with h_target and target_r_b
        # For odd h: r_m = (r_t + r_b) / 2, and r_m = r_t + (h-1)/2
        # So: r_t = r_b - (h-1)
        if h_target % 2 == 1:
            # Odd height: r_m is the middle row
            r_t = target_r_b - (h_target - 1)
            r_b = target_r_b
        else:
            # Even height (shouldn't happen for odd n, but handle it)
            r_t = target_r_b - (h_target - 1)
            r_b = target_r_b

        # Ensure r_t >= 1
        if r_t < 1:
            # Adjust: if r_t < 1, we need to increase r_b to compensate
            r_b += 1 - r_t
            r_t = 1
            h_target = r_b - r_t + 1
            # Re-ensure h is odd
            if n % 2 == 1 and h_target % 2 == 0:
                r_b += 1
                h_target += 1

        # For Thread 0, use the pre-calculated gap-closing state
        if thread_id == 0:
            r_t = r_t_0
            r_b = r_b_0
            h = h_0
        else:
            # For other threads, use the constructed trapezoid from target_r_b
            h = h_target

        # Calculate actual r_m from constructed trapezoid
        r_m = (r_t + r_b) // 2

        # Calculate tiles
        t = calculate_trapezoid_tiles(r_t, r_b)

        # Calculate bounds for this thread
        # r_m_start is the actual initial middle row (from the constructed trapezoid)
        r_m_start = (r_t + r_b) // 2

        # Bounds: Threads move DOWN (increasing r_b), so they stop when r_b >= next thread's starting r_b
        # Thread 0 stops when r_b >= Thread 1's starting r_b
        # Thread N-1 (last thread) stops when r_b >= r_b_bottom (where h=5)
        # We use r_b_max as the stopping point (when r_b >= r_b_max, stop)
        if thread_id == total_threads - 1:
            # Last thread stops at r_b_bottom (where h=5)
            r_b_max = r_b_bottom
        else:
            # Will be updated after all threads are calculated
            r_b_max = r_b_bottom  # Temporary value

        start_points.append((r_t, r_b, h, t, thread_id, r_m_start, r_b_max))

    # Now that all threads have their r_b calculated, update r_b_max for each thread
    # Threads move DOWN (increasing r_b), so they stop when r_b >= next thread's starting r_b
    for i in range(len(start_points)):
        r_t, r_b, h, t, thread_id, r_m_start, r_b_max_old = start_points[i]
        if thread_id == total_threads - 1:
            # Last thread: stops at r_b_bottom
            r_b_max = r_b_bottom
        else:
            # Use next thread's actual starting r_b as the stopping point
            _, next_r_b, _, _, _, _, _ = start_points[i + 1]
            r_b_max = next_r_b
        start_points[i] = (r_t, r_b, h, t, thread_id, r_m_start, r_b_max)

    return start_points


def precompute_valid_heights(n: int) -> list[int]:
    """Pre-compute all valid heights for factorization of n.

    Valid heights are divisors of n that satisfy:
    - For odd composites: h must be odd
    - For semiprimes with n mod 6 ∈ {1,5}: h mod 6 ∈ {1,5}

    OPTIMIZED: Only check divisors up to sqrt(n), avoiding duplicates.
    Uses cached is_valid_height for better performance.

    Returns:
        Sorted list of valid heights (smallest first)
    """
    valid = []
    sqrt_n = newton_isqrt(n) if n >= 2**63 else int(math.sqrt(n))

    # OPTIMIZATION: Early exit for perfect squares (only one valid height)
    if sqrt_n * sqrt_n == n:
        if is_valid_height(sqrt_n, n):
            return [sqrt_n]
        return []

    # Check all divisors up to sqrt(n)
    # The is_valid_height function now uses caching, so repeated calls are fast
    for h in range(1, sqrt_n + 1):
        if n % h == 0:
            if is_valid_height(h, n):
                valid.append(h)
            # Also check the complementary factor
            f2 = n // h
            if f2 != h and is_valid_height(f2, n):
                valid.append(f2)

    return sorted(set(valid))


# Cache for row lengths (2*r - 1) - very frequently used
# Using LRU cache for automatic memory management
@lru_cache(maxsize=10000)
def get_row_length(r: int) -> int:
    """Get row length for row r, using LRU cache.

    Row length formula: 2*r - 1
    This is called many times during iteration, so caching helps.
    """
    return 2 * r - 1


# Cache for valid height checks - avoids repeated factorint calls
_valid_height_cache: Dict[Tuple[int, int], bool] = {}


def calculate_trapezoid_tiles(r_t: int, r_b: int) -> int:
    """Calculate total tiles in a trapezoid from row r_t to r_b (inclusive).

    In the Prime Triangle:
    - Row i has length: l_i = 2i - 1
    - Total tiles from row r_t to r_b: sum_{i=r_t}^{r_b} (2i - 1) = r_b² - (r_t-1)²

    Args:
        r_t: Top row number (inclusive)
        r_b: Bottom row number (inclusive)

    Returns:
        Total number of tiles in the trapezoid
    """
    if r_t > r_b:
        return 0
    return r_b**2 - (r_t - 1) ** 2


def calculate_r_m(r_t: int, r_b: int) -> int:
    """Calculate the middle row r_m of a trapezoid from r_t to r_b.

    For an isosceles trapezoid, r_m is the middle row:
    - r_m = (r_t + r_b) // 2

    Args:
        r_t: Top row
        r_b: Bottom row

    Returns:
        Middle row number
    """
    return (r_t + r_b) // 2


def _interpolate_to_height(
    n: int,
    target_h: Optional[int],
    r_t_start: int,
    r_b_start: int,
    h_start: int,
    t_start: int,
    timeout: Optional[float] = None,
    r_b_max: Optional[int] = None,
    thread_id: Optional[int] = None,
    instance_id: Optional[int] = None,
    status_dict: Optional[Dict] = None,
    log_interval: Optional[float] = None,
) -> Optional[Tuple[int, int, int]]:
    """Try to converge to a specific target height, or search naturally if target_h is None.

    This is used for multithreading:
    - If target_h is provided: steers toward that specific height (Strategy B)
    - If target_h is None: runs natural search (for very large numbers without precomputed heights)
    - If r_b_max is provided: thread stops when r_b >= r_b_max (next thread's starting r_b, or r_b_bottom for last thread)

    Args:
        n: The number to factor
        target_h: The target height to converge to
        r_t_start: Starting top row
        r_b_start: Starting bottom row
        h_start: Starting height
        t_start: Starting total tiles
        timeout: Maximum time in seconds
        r_b_max: Maximum bottom row - thread stops when r_b >= r_b_max

    Returns:
        Tuple of (f_1, f_2, iterations) if successful, None otherwise
    """
    r_t, r_b, h, t = r_t_start, r_b_start, h_start, t_start
    iterations = 0
    start_time = time.time()
    last_log_time = start_time

    # Track r_b cycles (each time r_b changes, it's a new cycle)
    # Also track max r_b reached (threads move DOWN, so r_b increases)
    r_b_cycles = 0
    last_r_b = r_b_start
    max_r_b = r_b_start  # Track maximum r_b reached by this thread (initialize to starting r_b)

    # Check initial bounds: threads move DOWN (increasing r_b)
    # If a thread's initial r_b is already > r_b_max,
    # it has no valid search space (would immediately exit)
    # For the last thread, we allow r_b == r_b_max (it can still try one iteration)
    # Note: We can't easily determine if this is the last thread here, so we allow
    # r_b == r_b_max to proceed (it will exit on first iteration if r_b doesn't change)
    if r_b_max is not None:
        if r_b > r_b_max:
            # Initial state is already past boundary - this thread has no work to do
            return None

    # Use the same algorithm but prefer steps that move toward target_h (if provided)
    while t != n:
        # Check timeout
        if timeout is not None:
            if time.time() - start_time > timeout:
                # Update status_dict one final time before timeout
                if status_dict is not None and thread_id is not None:
                    # Update max r_b if current r_b is higher
                    if r_b > max_r_b:
                        max_r_b = r_b
                    status_dict[thread_id] = {
                        "max_r_b": max_r_b,
                        "r_b_cycles": r_b_cycles,
                        "iterations": iterations,
                        "elapsed": time.time() - start_time,
                    }
                if instance_id is not None and thread_id is not None:
                    instance_str = f"[Instance {instance_id}]"
                    print(
                        f"{instance_str}   Thread {thread_id} timeout after {iterations} iterations",
                        flush=True,
                    )
                return None

        # Check bounds: threads move DOWN (increasing r_b)
        # Stop when r_b >= r_b_max (reached the next thread's starting r_b, or r_b_bottom for last thread)
        if r_b_max is not None:
            if r_b >= r_b_max:
                # Update status_dict one final time before reaching boundary
                if status_dict is not None and thread_id is not None:
                    # Update max r_b if current r_b is higher
                    if r_b > max_r_b:
                        max_r_b = r_b
                    status_dict[thread_id] = {
                        "max_r_b": max_r_b,
                        "r_b_cycles": r_b_cycles,
                        "iterations": iterations,
                        "elapsed": time.time() - start_time,
                    }
                if instance_id is not None and thread_id is not None:
                    instance_str = f"[Instance {instance_id}]"
                    print(
                        f"{instance_str}   Thread {thread_id} reached r_b_max ({r_b_max}) after {iterations} iterations (r_b={r_b})",
                        flush=True,
                    )
                return None

        # Safety checks
        # Note: Removed iteration limit - timeout is the primary limiting factor
        # For very large numbers like RSA-100, threads need millions of iterations
        if r_t > r_b or h <= 0:
            # Update status_dict one final time before safety failure
            if status_dict is not None and thread_id is not None:
                # Update max r_b if current r_b is higher
                if r_b > max_r_b:
                    max_r_b = r_b
                status_dict[thread_id] = {
                    "max_r_b": max_r_b,
                    "r_b_cycles": r_b_cycles,
                    "iterations": iterations,
                    "elapsed": time.time() - start_time,
                }
            if instance_id is not None and thread_id is not None:
                instance_str = f"[Instance {instance_id}]"
                print(
                    f"{instance_str}   Thread {thread_id} safety check failed: r_t={r_t}, r_b={r_b}, h={h}, iterations={iterations}",
                    flush=True,
                )
            return None

        # Track r_b cycles and max r_b reached
        if r_b != last_r_b:
            r_b_cycles += 1
            last_r_b = r_b
            # Update max r_b when r_b increases (threads move DOWN, so r_b increases)
            if r_b > max_r_b:
                max_r_b = r_b

        # Periodic status update
        if (
            status_dict is not None
            and log_interval is not None
            and thread_id is not None
        ):
            current_time = time.time()
            if current_time - last_log_time >= log_interval:
                # Update max r_b if current r_b is higher
                if r_b > max_r_b:
                    max_r_b = r_b
                status_dict[thread_id] = {
                    "max_r_b": max_r_b,  # Only log the max r_b reached
                    "r_b_cycles": r_b_cycles,
                    "iterations": iterations,
                    "elapsed": current_time - start_time,
                }
                last_log_time = current_time

        # If target_h is None, use natural search (same as single-threaded)
        if target_h is None:
            # Natural search: add/remove rows based on t vs n
            # For odd numbers, skip even heights to avoid wasted iterations
            if t < n:
                r_b += 1
                t += get_row_length(r_b)
                h += 1
                iterations += 1
                # Track r_b cycle
                if r_b != last_r_b:
                    r_b_cycles += 1
                    last_r_b = r_b
                # Skip even heights for odd numbers (continue to next iteration)
                if n % 2 == 1 and h % 2 == 0:
                    continue
            else:  # t > n
                if r_t < r_b:
                    t -= get_row_length(r_t)
                    r_t += 1
                    h -= 1
                    iterations += 1
                    # Skip even heights for odd numbers (continue to next iteration)
                    if n % 2 == 1 and h % 2 == 0:
                        continue
                else:
                    return None
            continue

        # If we've reached target height, just adjust tiles
        if h == target_h:
            if t < n:
                # Add row to bottom, then remove from top to maintain height
                r_b += 1
                t += get_row_length(r_b)
                h += 1
                iterations += 1
                # Track r_b cycle
                if r_b != last_r_b:
                    r_b_cycles += 1
                    last_r_b = r_b
                # Remove from top to get back to target_h
                while h > target_h and r_t < r_b:
                    t -= get_row_length(r_t)
                    r_t += 1
                    h -= 1
                    iterations += 1
            elif t > n:
                # Remove rows from top
                while t > n and h >= target_h and r_t < r_b:
                    t -= get_row_length(r_t)
                    r_t += 1
                    h -= 1
                    iterations += 1
            else:
                # t == n and h == target_h - success!
                break
        else:
            # Steer toward target height
            if h < target_h:
                # Need to increase height - add rows to bottom
                if t < n:
                    r_b += 1
                    t += get_row_length(r_b)
                    h += 1
                    iterations += 1
                    # Track r_b cycle
                    if r_b != last_r_b:
                        r_b_cycles += 1
                        last_r_b = r_b
                else:
                    # t >= n but h < target_h - remove from top to decrease t, then add to bottom
                    if r_t < r_b:
                        t -= get_row_length(r_t)
                        r_t += 1
                        h -= 1
                        iterations += 1
                    else:
                        return None
            else:  # h > target_h
                # Need to decrease height - remove rows from top
                if t > n:
                    if r_t < r_b:
                        t -= get_row_length(r_t)
                        r_t += 1
                        h -= 1
                        iterations += 1
                    else:
                        return None
                else:
                    # t <= n but h > target_h - add to bottom to increase t, then remove from top
                    r_b += 1
                    t += get_row_length(r_b)
                    h += 1
                    iterations += 1
                    # Track r_b cycle
                    if r_b != last_r_b:
                        r_b_cycles += 1
                        last_r_b = r_b
                    # Remove from top to decrease height toward target
                    while h > target_h and r_t < r_b:
                        t -= get_row_length(r_t)
                        r_t += 1
                        h -= 1
                        iterations += 1

        if t == n:
            if target_h is None or h == target_h:
                break

    if t == n:
        # Verify height is valid (if we had a target, check it matches)
        if target_h is not None and h != target_h:
            return None

        # For odd numbers, height must be odd (skip even heights)
        if n % 2 == 1 and h % 2 == 0:
            return None

        f_1 = h
        f_2 = n // h
        if f_1 * f_2 == n:
            return f_1, f_2, iterations

    return None


def _interpolate_multithreaded(
    n: int,
    valid_heights: list[int],
    timeout: Optional[float],
    log_interval: float,
    num_threads: int,
    verbose: bool,
    start_points: Optional[List[Tuple[int, int, int, int, int, int, int, int]]] = None,
    instance_id: Optional[int] = None,
) -> Optional[Tuple[int, int, int]]:
    """Multithreaded factorization using divide-and-conquer or parallel height search.

    If start_points is provided, uses divide-and-conquer strategy where each thread
    starts at a different point in the search space.
    Otherwise, uses Strategy B: Parallel Height Search where each thread targets
    a different valid height.

    Args:
        n: Number to factor
        valid_heights: Precomputed valid heights (if available)
        timeout: Maximum time in seconds
        log_interval: Status log interval in seconds
        num_threads: Number of threads to use
        verbose: Whether to print verbose output
        start_points: Optional list of (r_t, r_b, h, t, thread_id, r_m_start, r_b_max)
                     starting points for divide-and-conquer strategy

    Returns:
        Tuple of (f_1, f_2, iterations) if successful, None otherwise
    """
    start_time = time.time()
    last_log_time = start_time
    log_count = 0

    # Shared status dictionary for thread status updates
    from multiprocessing import Manager

    manager = Manager()
    status_dict = manager.dict()

    # OPTIMIZATION: Use ThreadPoolExecutor for smaller numbers (lower overhead)
    # Use ProcessPoolExecutor only for very large numbers where GIL might matter
    # Threshold: 10M - below this, thread overhead is lower than process overhead
    if n > 10_000_000:
        executor_class = ProcessPoolExecutor
    else:
        executor_class = ThreadPoolExecutor

    # Use divide-and-conquer if start_points provided
    if start_points:
        # Always print debug info (not just when verbose) to help diagnose issues
        instance_str = f"[Instance {instance_id}]" if instance_id is not None else ""
        print(
            f"{instance_str} Using divide-and-conquer strategy with {len(start_points)} start points, {num_threads} threads",
            flush=True,
        )
        for r_t, r_b, h, t, thread_id, r_m_start, r_b_max in start_points[:num_threads]:
            initial_r_m = (r_t + r_b) // 2
            print(
                f"{instance_str}   Thread {thread_id}: r_t={r_t}, r_b={r_b}, h={h}, t={t}, r_m_start={r_m_start}, r_b_max={r_b_max}, initial_r_m={initial_r_m}",
                flush=True,
            )
            # For the last thread in the slice, allow r_b == r_b_max (it can still search if it starts exactly at the limit)
            # For other threads, r_b must be < r_b_max to have valid search space
            if r_b_max is not None:
                max_thread_id_in_slice = (
                    max(tid for _, _, _, _, tid, _, _ in start_points[:num_threads])
                    if start_points
                    else -1
                )
                is_last_thread_in_slice = thread_id == max_thread_id_in_slice
                if (not is_last_thread_in_slice and r_b >= r_b_max) or (
                    is_last_thread_in_slice and r_b > r_b_max
                ):
                    print(
                        f"{instance_str}     ⚠️  WARNING: Initial r_b ({r_b}) {'>' if is_last_thread_in_slice else '>='} r_b_max ({r_b_max}) - thread will exit immediately!",
                        flush=True,
                    )

        executor = executor_class(max_workers=num_threads)
        try:
            futures = {}
            skipped_count = 0
            # Find the maximum thread_id in this slice to identify the last thread
            max_thread_id_in_slice = (
                max(
                    thread_id
                    for _, _, _, _, thread_id, _, _ in start_points[:num_threads]
                )
                if start_points
                else -1
            )

            for r_t, r_b, h, t, thread_id, r_m_start, r_b_max in start_points[
                :num_threads
            ]:
                # Check if thread would exit immediately
                # Threads move DOWN (increasing r_b) and stop when r_b >= r_b_max
                # For the last thread in the slice (highest thread_id), allow r_b == r_b_max
                # For other threads, r_b must be < r_b_max to have valid search space
                if r_b_max is not None:
                    is_last_thread_in_slice = thread_id == max_thread_id_in_slice
                    if (not is_last_thread_in_slice and r_b >= r_b_max) or (
                        is_last_thread_in_slice and r_b > r_b_max
                    ):
                        skipped_count += 1
                        instance_str = (
                            f"[Instance {instance_id}]"
                            if instance_id is not None
                            else ""
                        )
                        print(
                            f"{instance_str} ⚠️  Thread {thread_id} skipped: initial r_b ({r_b}) {'>' if is_last_thread_in_slice else '>='} r_b_max ({r_b_max})",
                            flush=True,
                        )
                        # Update status_dict so skipped thread appears in logs
                        if status_dict is not None:
                            status_dict[thread_id] = {
                                "max_r_b": r_b,
                                "r_b_cycles": 0,
                                "iterations": 0,
                                "elapsed": 0,
                            }
                        continue  # Skip this thread - it has no valid search space

                future = executor.submit(
                    _interpolate_to_height,
                    n,
                    None,  # No target height - natural search from this starting point
                    r_t,
                    r_b,
                    h,
                    t,
                    timeout,
                    r_b_max,  # Maximum r_b - thread stops when r_b >= r_b_max
                    thread_id,  # Thread ID for logging
                    instance_id,  # Instance ID for logging
                    status_dict,  # Shared status dictionary
                    log_interval,  # Log interval
                )
                futures[future] = thread_id

            # Check if all threads were skipped
            if skipped_count == len(start_points[:num_threads]):
                instance_str = (
                    f"[Instance {instance_id}]" if instance_id is not None else ""
                )
                print(
                    f"{instance_str} ❌ ERROR: All {num_threads} threads were skipped - no valid search space!",
                    flush=True,
                )
                print(
                    f"{instance_str} This indicates a problem with divide-and-conquer start point calculation.",
                    flush=True,
                )
                return None

            # Wait for first success
            while futures:
                # Check if all futures completed immediately (all threads exited)
                if all(f.done() for f in futures):
                    # All threads completed - check results
                    for future in list(futures.keys()):
                        thread_id = futures.pop(future)
                        try:
                            result = future.result()
                            if result:
                                return result
                        except Exception as e:
                            instance_str = (
                                f"[Instance {instance_id}]"
                                if instance_id is not None
                                else ""
                            )
                            print(
                                f"{instance_str}   Thread {thread_id} error: {e}",
                                flush=True,
                            )
                    # All threads completed without success
                    break
                # Check timeout
                if timeout and (time.time() - start_time) > timeout:
                    break

                # Check for periodic logging
                current_time = time.time()
                if current_time - last_log_time >= log_interval:
                    log_count += 1
                    elapsed = current_time - start_time
                    elapsed_mins = elapsed / 60
                    remaining_mins = (timeout - elapsed) / 60 if timeout else None
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    done_count = sum(1 for f in futures if f.done())
                    print(f"\n📊 [{timestamp}] Status Update #{log_count}", flush=True)
                    print(f"   Elapsed: {elapsed_mins:.1f} min", end="", flush=True)
                    if remaining_mins is not None:
                        print(
                            f" | Remaining: {remaining_mins:.1f} min",
                            end="",
                            flush=True,
                        )
                    print(flush=True)
                    print(
                        f"   Threads: {done_count}/{len(futures)} completed", flush=True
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
                                inst = (
                                    (tid // num_threads) + 1 if num_threads > 0 else 1
                                )
                            if inst not in instance_threads:
                                instance_threads[inst] = []
                            instance_threads[inst].append(tid)

                        # Print in instance order (1, then 2), threads in order within each
                        for inst in sorted(instance_threads.keys()):
                            instance_str = f"Instance {inst}"
                            for tid in sorted(instance_threads[inst]):
                                status = status_dict[tid]
                                # Standardized naming for comparison with Fermat:
                                # position = current max_r_b (position in search space)
                                # position_cycles = count of distinct r_b values processed
                                # iterations = total iterations performed
                                position = status.get("max_r_b", status.get("r_b", 0))
                                position_cycles = status.get("r_b_cycles", 0)
                                iterations = status.get("iterations", 0)
                                print(
                                    f"   {instance_str} | Thread {tid} | position={position} | "
                                    f"position_cycles={position_cycles:,} | iterations={iterations:,}",
                                    flush=True,
                                )

                    last_log_time = current_time

                # Check for completed futures
                try:
                    for future in as_completed(futures, timeout=1.0):
                        thread_id = futures.pop(future)
                        try:
                            result = future.result()
                            if result:
                                # Cancel remaining futures
                                for f in futures:
                                    if not f.done():
                                        f.cancel()
                                return result
                        except Exception as e:
                            # Always print thread errors to help debug
                            instance_str = (
                                f"[Instance {instance_id}]"
                                if instance_id is not None
                                else ""
                            )
                            print(
                                f"{instance_str}   Thread {thread_id} error: {e}",
                                flush=True,
                            )
                except TimeoutError:
                    # No futures completed in this iteration, continue
                    continue

                # Check timeout
                if timeout and (time.time() - start_time) > timeout:
                    # Timeout reached - cancel all remaining futures before breaking
                    for future in list(futures.keys()):
                        if not future.done():
                            try:
                                future.cancel()
                            except Exception:
                                pass
                    break

        finally:
            # Ensure executor is properly shut down
            try:
                executor.shutdown(wait=False)
            except Exception:
                pass
            # Cancel any remaining futures
            if futures:
                for future in list(futures.keys()):
                    if not future.done():
                        try:
                            future.cancel()
                        except Exception:
                            pass
            # Brief sleep to allow processes/threads to terminate
            time.sleep(0.2)

            # Shutdown the Manager to clean up shared resources
            # This is critical to prevent hangs from multiprocessing cleanup
            try:
                manager.shutdown()
            except Exception:
                pass

        # Print final thread summary with progress metrics (simplified: only positions covered, progress%, est_completion in years)
        if timeout and status_dict and start_points:
            elapsed = time.time() - start_time
            print(f"\n📊 Final Thread Summary:", flush=True)
            # Group threads by instance for ordered display
            instance_threads = {}
            for tid in sorted(status_dict.keys()):
                if instance_id is not None:
                    inst = instance_id
                else:
                    inst = (tid // num_threads) + 1 if num_threads > 0 else 1
                if inst not in instance_threads:
                    instance_threads[inst] = []
                instance_threads[inst].append(tid)

            # Print in instance order (1, then 2)
            for inst in sorted(instance_threads.keys()):
                instance_str = f"Instance {inst}"
                for tid in sorted(instance_threads[inst]):
                    status = status_dict[tid]
                    position = status.get("max_r_b", status.get("r_b", 0))

                    # Calculate progress metrics
                    position_covered = 0
                    percent_covered = 0.0
                    est_years_str = "N/A"

                    if position > 0:
                        # Find the thread's original range from start_points
                        # start_points contains (r_t, r_b, h, t, thread_id, r_m_start, r_b_max)
                        thread_start_point = None
                        for sp in start_points[:num_threads]:
                            if len(sp) >= 5 and sp[4] == tid:  # thread_id is at index 4
                                thread_start_point = sp
                                break

                        if thread_start_point and len(thread_start_point) >= 7:
                            r_b_start = thread_start_point[1]  # r_b is at index 1
                            r_b_max = thread_start_point[6]  # r_b_max is at index 6
                            position_range = r_b_max - r_b_start
                            if position_range > 0:
                                position_covered = position - r_b_start
                                percent_covered = (
                                    position_covered / position_range
                                ) * 100

                                # Estimate time to complete based on progress rate (years only)
                                if elapsed > 0 and position_covered > 0:
                                    position_rate = position_covered / elapsed
                                    remaining_positions = (
                                        position_range - position_covered
                                    )
                                    if position_rate > 0:
                                        est_seconds = (
                                            remaining_positions / position_rate
                                        )
                                        est_days = est_seconds / 86400
                                        est_years = est_days / 365.25
                                        est_years_str = f"{est_years:.2f} years"

                    print(
                        f"   {instance_str} | Thread {tid} | positions_covered={position_covered:,} | "
                        f"progress={percent_covered:.8f}% | est_completion={est_years_str}",
                        flush=True,
                    )

        return None

    # Original Strategy B: Parallel Height Search
    # Calculate initial state (same for all threads)
    r, g = get_row_and_gap(n)
    if g > 0:
        if g < 2**63:
            x = math.ceil(math.sqrt(g))
        else:
            root = newton_isqrt(g)
            if root * root == g:
                x = root
            else:
                x = root + 1
    else:
        x = 0

    r_t_start = x + 1
    r_b_start = r
    h_start = r - x

    # For odd numbers, ensure initial height is odd
    # If h_start is even, adjust by adding one row to bottom
    if n % 2 == 1 and h_start % 2 == 0:
        r_b_start += 1
        h_start += 1

    t_start = calculate_trapezoid_tiles(r_t_start, r_b_start)

    # Limit threads to number of valid heights (if we have them)
    # For very large numbers without precomputed heights, use requested threads
    if valid_heights:
        actual_threads = min(num_threads, len(valid_heights))
    else:
        actual_threads = num_threads

    if verbose:
        if valid_heights:
            print(
                f"\nUsing {actual_threads} thread(s) to target {len(valid_heights)} valid heights"
            )
            print(f"  Heights: {valid_heights[:actual_threads]}")
        else:
            print(f"\nUsing {actual_threads} thread(s) for independent parallel search")
        if timeout:
            print(f"  Timeout: {timeout}s")

    try:
        with executor_class(max_workers=actual_threads) as executor:
            # Submit one task per valid height (if we have them)
            # For very large numbers without precomputed heights, use a different strategy
            futures = {}
            if valid_heights:
                # Use precomputed valid heights
                for i, target_h in enumerate(valid_heights[:actual_threads]):
                    future = executor.submit(
                        _interpolate_to_height,
                        n,
                        target_h,
                        r_t_start,
                        r_b_start,
                        h_start,
                        t_start,
                        timeout,
                    )
                    futures[future] = (target_h, i)
            else:
                # For very large numbers, use independent parallel searches
                # Each thread runs the full algorithm independently from the same starting point
                # This is similar to running multiple instances, but within a single call
                # First thread to succeed wins
                if verbose:
                    print(
                        f"Using independent parallel searches (no precomputed valid heights)"
                    )
                    print(f"  {actual_threads} threads will search independently")

                # All threads start from the same initial state
                # They'll naturally explore different paths due to timing/iteration differences
                # This is less efficient than targeting specific heights, but works for very large numbers
                for i in range(actual_threads):
                    future = executor.submit(
                        _interpolate_to_height,
                        n,
                        None,  # No target height - just search naturally
                        r_t_start,
                        r_b_start,
                        h_start,
                        t_start,
                        timeout,
                    )
                    futures[future] = (None, i)  # No specific target height

            # Wait for first success
            while futures:
                # Check for periodic logging
                current_time = time.time()
                if current_time - last_log_time >= log_interval:
                    log_count += 1
                    elapsed = current_time - start_time
                    elapsed_mins = elapsed / 60
                    remaining_mins = (timeout - elapsed) / 60 if timeout else None
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    done_count = sum(1 for f in futures if f.done())
                    print(f"\n📊 [{timestamp}] Status Update #{log_count}", flush=True)
                    print(f"   Elapsed: {elapsed_mins:.1f} min", end="", flush=True)
                    if remaining_mins is not None:
                        print(
                            f" | Remaining: {remaining_mins:.1f} min",
                            end="",
                            flush=True,
                        )
                    print(flush=True)
                    print(
                        f"   Threads: {done_count}/{len(futures)} completed", flush=True
                    )
                    last_log_time = current_time

                # Check for completed futures
                for future in as_completed(futures, timeout=1.0):
                    target_info = futures.pop(future)
                    try:
                        result = future.result()
                        if result:
                            # Cancel remaining futures
                            for f in futures:
                                if not f.done():
                                    f.cancel()
                            return result
                    except Exception as e:
                        if verbose:
                            target_h, thread_id = (
                                target_info
                                if target_info[0]
                                else (None, target_info[1])
                            )
                            print(
                                f"   Thread {thread_id} (h={target_h}) error: {e}",
                                flush=True,
                            )
    finally:
        # Shutdown the Manager to clean up shared resources
        # This is critical to prevent hangs from multiprocessing cleanup
        # Note: Manager is created at the start of this function, even if not used in Strategy B path
        try:
            manager.shutdown()
        except Exception:
            pass

    return None


def interpolate_factors(
    n: int,
    verbose: bool = False,
    timeout: Optional[float] = None,
    log_interval: float = 60.0,
    num_threads: int = 1,
    start_points: Optional[List[Tuple[int, int, int, int, int, int, int, int]]] = None,
    instance_id: Optional[int] = None,
) -> Optional[Tuple[int, int, int]]:
    """Factor n using the interpolation method.

    Args:
        n: The composite number to factor
        verbose: If True, print detailed progress
        timeout: Maximum time in seconds (None for no timeout)
        log_interval: Status log interval in seconds (default: 60)
        num_threads: Number of threads to use (default: 1)
        start_points: Optional list of (r_t, r_b, h, t, thread_id, r_m_start, r_b_max)
                     starting points for divide-and-conquer strategy
        instance_id: Optional instance identifier for logging

    Returns:
        Tuple of (f_1, f_2, iterations) if successful, None otherwise
    """
    # Handle even numbers
    if n % 2 == 0:
        # All even numbers have f_1 = 2, f_2 = n/2
        # For n mod 4 = 2, the algorithm doesn't converge, so return immediately
        if n % 4 == 2:
            if verbose:
                print(
                    f"n={n} is even (mod 4 = 2), using direct factorization: 2 × {n//2}"
                )
            return 2, n // 2, 0  # 0 iterations since we skip the algorithm
        # For n mod 4 = 0, the algorithm converges, so continue below
        if verbose:
            print(f"n={n} is even (mod 4 = 0), running interpolation algorithm...")

    # OPTIMIZATION: Skip multithreading for small numbers (overhead not worth it)
    # Threshold: Only use multithreading for numbers > 1M or when explicitly requested
    MULTITHREADING_THRESHOLD = 1_000_000

    # For very large numbers (like RSA-100), precompute_valid_heights is too expensive
    # Threshold: sqrt(n) > 10^20 means checking 10^20 divisors is infeasible
    # For n > 10^40, skip precomputation and use multithreading without valid heights
    VERY_LARGE_THRESHOLD = 10**40

    # Pre-compute valid heights only if we might use multithreading
    # and the number isn't too large
    use_multithreading = num_threads > 1 and n > MULTITHREADING_THRESHOLD

    valid_heights = None
    if use_multithreading:
        if n < VERY_LARGE_THRESHOLD:
            # For medium numbers, precompute valid heights (helps optimization)
            valid_heights = precompute_valid_heights(n)
            if verbose:
                print(f"Valid heights: {valid_heights}")
        else:
            # For very large numbers (like RSA-100), skip precomputation
            # Use multithreading without valid heights - each thread will search independently
            if verbose:
                print(
                    f"Number too large for valid height precomputation, using multithreading without precomputed heights"
                )
            # Create a dummy list to indicate we want multithreading
            # The multithreaded function will handle this case
            valid_heights = (
                []
            )  # Empty list signals to use multithreading without precomputed heights

        # Use multithreading if:
        # 1. We have valid heights and multiple of them, OR
        # 2. Number is very large (we'll use independent parallel searches)
        # 3. start_points provided (divide-and-conquer strategy)
        if start_points:
            # Use divide-and-conquer strategy
            return _interpolate_multithreaded(
                n,
                [],
                timeout,
                log_interval,
                num_threads,
                verbose,
                start_points,
                instance_id,
            )
        elif valid_heights and len(valid_heights) > 1:
            return _interpolate_multithreaded(
                n,
                valid_heights,
                timeout,
                log_interval,
                num_threads,
                verbose,
                None,
                None,
            )
        elif n >= VERY_LARGE_THRESHOLD:
            # For very large numbers, use multithreading with independent parallel searches
            return _interpolate_multithreaded(
                n, [], timeout, log_interval, num_threads, verbose, None, None
            )
        # If only one valid height, fall through to single-threaded
        # (but we can still use valid_heights for optimization)

    # For single-threaded or small numbers, compute valid heights lazily
    # Only if we want to use them for optimization (can skip for very fast cases)

    # Initial setup
    r, g = get_row_and_gap(n)

    if verbose:
        print(f"n={n}, row={r}, gap={g}")

    # Step 1: Remove x = ceil(√g) rows from the top
    if g > 0:
        if g < 2**63:
            x = math.ceil(math.sqrt(g))
        else:
            # Use Newton's method for large gaps
            root = newton_isqrt(g)
            if root * root == g:
                x = root
            else:
                x = root + 1
    else:
        x = 0

    # Initialize trapezoid bounds
    r_t = x + 1  # Top row (after removing x rows)
    r_b = r  # Bottom row (starts at r)
    h = r - x  # Height of trapezoid

    # For odd numbers, ensure initial height is odd
    # If h is even, adjust by adding/removing one row to make it odd
    if n % 2 == 1 and h % 2 == 0:
        # Height is even but n is odd - need to adjust
        # Option 1: Add one row to bottom (increases h by 1, making it odd)
        r_b += 1
        h += 1
        # Option 2: Remove one row from top (decreases h by 1, making it odd)
        # We'll use Option 1 (add to bottom) as it's safer

    # Calculate initial total tiles
    t = calculate_trapezoid_tiles(r_t, r_b)

    if verbose:
        print(f"Step 1: Remove {x} rows from top")
        print(f"  r_t={r_t}, r_b={r_b}, h={h}, t={t}")

    # OPTIMIZATION: Early exit if we're already at the target
    if t == n:
        # We found it immediately! This happens for perfect squares of primes
        f_1 = h
        f_2 = n // h
        if verbose:
            print("\n✓ SUCCESS! (Found immediately after Step 1)")
            print(f"  f_1 = {f_1} (height)")
            print(f"  f_2 = {f_2} (average row length)")
            print(f"  {f_1} × {f_2} = {n}")
        return f_1, f_2, 1

    # OPTIMIZATION: For small numbers, skip valid_heights computation
    # (it's expensive and we don't need it for optimization on fast cases)
    # For very large numbers (like RSA-100), skip precomputation entirely
    if valid_heights is None and n > 10000 and n < VERY_LARGE_THRESHOLD:
        # Only compute for medium+ numbers where optimization might help
        # Skip for very large numbers (too expensive)
        valid_heights = precompute_valid_heights(n)

    # Track iterations and time
    iterations = 1
    start_time = time.time()
    last_log_time = start_time
    log_count = 0

    # Print initial status immediately (even if verbose=False, we want to see it's running)
    initial_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n📊 [{initial_timestamp}] Starting interpolation algorithm", flush=True)
    print(
        f"   Initial state: r_t={r_t}, r_b={r_b}, h={h}, t={t} (target: {n})",
        flush=True,
    )
    print(f"   Initial difference: {abs(t - n)}", flush=True)
    # Verify height is valid for odd numbers
    if n % 2 == 1:
        height_status = (
            "odd ✓" if h % 2 == 1 else "even ✗ (INVALID - will not converge!)"
        )
        print(f"   Height: {h} ({height_status})", flush=True)
        if h % 2 == 0:
            print(
                f"   ⚠️  ERROR: Odd number with even height - algorithm will not converge!",
                flush=True,
            )
    print(f"   Status updates every {log_interval:.1f} seconds", flush=True)

    # Convergence tracking: detect if algorithm is stuck
    min_diff = abs(t - n)  # Track minimum difference seen
    last_diff = min_diff
    no_progress_iterations = 0
    recent_states = []  # Track recent states to detect oscillation
    MAX_NO_PROGRESS_ITERATIONS = (
        10000  # If no progress after this many iterations, likely stuck
    )
    OSCILLATION_CHECK_WINDOW = 50  # Check last N states for oscillation

    # Iterative adjustment
    while t != n:
        # Check timeout
        if timeout is not None:
            elapsed = time.time() - start_time
            if elapsed > timeout:
                print(
                    f"\n⏱️  Timeout: {elapsed:.2f}s exceeded {timeout}s limit",
                    flush=True,
                )
                print(f"   Iterations: {iterations:,}", flush=True)
                print(
                    f"   Current state: r_t={r_t}, r_b={r_b}, h={h}, t={t}", flush=True
                )
                print(f"   Difference: {abs(t - n)}", flush=True)
                return None

        # Periodic status logging
        current_time = time.time()
        elapsed_since_last_log = current_time - last_log_time
        if elapsed_since_last_log >= log_interval:
            log_count += 1
            elapsed = current_time - start_time
            elapsed_mins = elapsed / 60
            remaining_mins = (timeout - elapsed) / 60 if timeout else None
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"\n📊 [{timestamp}] Status Update #{log_count}", flush=True)
            print(
                f"   Elapsed: {elapsed_mins:.1f} min ({elapsed:.1f}s)",
                end="",
                flush=True,
            )
            if remaining_mins is not None:
                print(f" | Remaining: {remaining_mins:.1f} min", end="", flush=True)
            print(flush=True)
            print(f"   Iterations: {iterations:,}", flush=True)
            print(
                f"   Current state: r_t={r_t}, r_b={r_b}, h={h}, t={t} (target: {n})",
                flush=True,
            )
            print(f"   Difference: {abs(t - n)}", flush=True)
            print(f"   Min difference achieved: {min_diff}", flush=True)
            print(
                f"   Iterations since last progress: {no_progress_iterations:,}",
                flush=True,
            )
            last_log_time = current_time

        # Convergence check: detect if algorithm is stuck
        current_diff = abs(t - n)

        # Update minimum difference seen
        if current_diff < min_diff:
            min_diff = current_diff
            no_progress_iterations = 0  # Reset counter if we made progress
        else:
            no_progress_iterations += 1

        # Track recent states to detect oscillation
        recent_states.append((r_t, r_b, h, t))
        if len(recent_states) > OSCILLATION_CHECK_WINDOW:
            recent_states.pop(0)

        # Check for oscillation: if we've seen the same state recently
        if len(recent_states) >= OSCILLATION_CHECK_WINDOW:
            current_state = (r_t, r_b, h, t)
            # Check if current state appears multiple times in recent history
            state_count = sum(1 for s in recent_states if s == current_state)
            if state_count >= 3:  # Same state appears 3+ times in last 50 iterations
                print(
                    f"\n⚠️  Convergence Error: Detected oscillation (same state repeated {state_count} times)",
                    flush=True,
                )
                print(f"   State: r_t={r_t}, r_b={r_b}, h={h}, t={t}", flush=True)
                print(f"   Difference: {current_diff}", flush=True)
                print(f"   Iterations: {iterations:,}", flush=True)
                return None

        # Check if we're not making progress
        if no_progress_iterations >= MAX_NO_PROGRESS_ITERATIONS:
            print(
                f"\n⚠️  Convergence Error: No progress after {MAX_NO_PROGRESS_ITERATIONS:,} iterations",
                flush=True,
            )
            print(f"   Minimum difference achieved: {min_diff}", flush=True)
            print(f"   Current difference: {current_diff}", flush=True)
            print(f"   Current state: r_t={r_t}, r_b={r_b}, h={h}, t={t}", flush=True)
            print(f"   Iterations: {iterations:,}", flush=True)
            return None

        # Check if difference is not decreasing over time (after reasonable iterations)
        if iterations > 1000 and current_diff >= last_diff * 0.99:
            # Difference hasn't improved by at least 1% in last iteration
            # This is normal, but if it persists for many iterations, we might be stuck
            pass  # We track this via no_progress_iterations above

        last_diff = current_diff

        if t < n:
            # Step 2: Add rows to the bottom (optimized: try to add multiple rows)
            # Calculate optimal k to get closer to target
            diff = n - t

            # QUADRATIC JUMP: For large differences, approximate optimal k
            # We want: 2k*r_b + k² ≈ diff
            # Solving: k² + 2r_b*k - diff ≈ 0
            # Using quadratic formula: k ≈ (-2r_b + sqrt(4r_b² + 4*diff)) / 2
            # Simplified: k ≈ -r_b + sqrt(r_b² + diff)
            # But we want to avoid square roots, so we use integer search around an estimate

            best_k = 1
            best_new_t = t + tiles_added_by_k_rows(r_b, 1)

            # For large differences, estimate k using integer arithmetic
            if diff > 100:
                # Estimate: k ≈ diff / (2*r_b) for large r_b
                # Then search around that estimate
                k_estimate = max(1, diff // (2 * r_b + 1))
                k_min = max(1, k_estimate - 2)
                k_max = min(k_estimate + 5, diff // r_b + 1)
            else:
                # For small differences, just try k=1-5
                k_min = 1
                k_max = min(5, diff // r_b + 1)

            # Try different k values to find the one that gets us closest to n
            for k in range(k_min, k_max + 1):
                new_t = t + tiles_added_by_k_rows(r_b, k)
                if abs(new_t - n) < abs(best_new_t - n):
                    best_k = k
                    best_new_t = new_t

            # Add best_k rows to bottom
            for _ in range(best_k):
                r_b += 1
                t += get_row_length(r_b)
                h += 1
                iterations += 1

                if verbose:
                    print(f"Step 2 (iter {iterations}): Add row {r_b} (length {l_b})")
                    print(f"  r_t={r_t}, r_b={r_b}, h={h}, t={t}")

            if t == n:
                break
        else:  # t > n
            # Step 3: Remove rows from top
            while t > n and r_t < r_b:  # Ensure r_t < r_b
                l_t = get_row_length(r_t)  # Length of current top row
                t -= l_t
                r_t += 1
                h -= 1
                iterations += 1

                if verbose:
                    print(
                        f"Step 3 (iter {iterations}): Remove row {r_t-1} (length {l_t})"
                    )
                    print(f"  r_t={r_t}, r_b={r_b}, h={h}, t={t}")

                if t == n:
                    break

        # Safety checks: prevent infinite loops and invalid states
        if r_t > r_b or h <= 0:
            if verbose:
                print(f"ERROR: Invalid state - r_t={r_t}, r_b={r_b}, h={h}")
            return None

        # Optimization: More aggressive height validation
        # If current height is not in our pre-computed valid heights, we know we won't succeed
        # Skip iterations that would keep us at invalid heights when we're close to target
        if valid_heights and abs(t - n) < 1000:
            # We're close to target, check if current height is valid
            if h not in valid_heights:
                # Current height is invalid - we need to adjust
                # Find nearest valid height
                nearest_valid = min(valid_heights, key=lambda v: abs(v - h))
                if abs(h - nearest_valid) > 20:
                    # We're far from any valid height and close to target
                    # This might indicate we're on the wrong path
                    if verbose:
                        print(
                            f"  Warning: Current height {h} is not valid, nearest valid is {nearest_valid}"
                        )
                # We're close but height is wrong - need to adjust
                # This shouldn't happen often, but if it does, continue to next iteration
                pass
            # If we're far from any valid height and making slow progress, consider early exit
            nearest_valid = min(valid_heights, key=lambda v: abs(v - h))
            if abs(h - nearest_valid) > 20 and iterations > 1000:
                # We've been iterating a lot and are far from any valid height
                # This might indicate we're stuck - but let's continue for now
                pass

        if iterations > 1000000:
            elapsed = time.time() - start_time
            if verbose:
                print(f"\nERROR: Too many iterations ({iterations:,}), stopping")
                print(f"   Elapsed time: {elapsed:.2f}s")
            return None

    # When t == n, we have found the factors
    if t != n:
        if verbose:
            print(f"ERROR: Failed to converge, t={t} != n={n}")
        return None

    # Calculate factors
    f_1 = h
    f_2 = n // h

    # Verification: For odd heights, f_2 equals the middle row length
    # For even heights, f_2 equals the average of the two middle row lengths
    # - If h is odd: f_2 = n/h (equals the middle row length)
    # - If h is even: f_2 = n/h (equals the average of the two middle row lengths)
    #   The two middle rows are at positions h/2 and h/2+1 from the top
    #   Their average length is: (2*r_t + h - 3 + 2*r_t + h - 1) / 2 = 2*r_t + h - 2
    #   But since t = n = h * (average row length), we have: average = n/h

    # For even heights, we can also calculate f_2 as the average of the two middle rows
    # This is mathematically equivalent to n/h, but provides geometric insight
    if h % 2 == 0 and h > 0:
        middle_row_1 = r_t + h // 2 - 1
        middle_row_2 = r_t + h // 2
        l_m1 = get_row_length(middle_row_1)
        l_m2 = get_row_length(middle_row_2)
        avg_middle = (l_m1 + l_m2) // 2
        if verbose:
            print(f"  Even height: middle rows {middle_row_1} and {middle_row_2}")
            print(f"  Middle row lengths: {l_m1} and {l_m2}, average: {avg_middle}")
            print(f"  f_2 = n/h = {n}/{h} = {f_2} (should equal average: {avg_middle})")

    if f_1 * f_2 != n:
        if verbose:
            print(f"ERROR: Factorization incorrect: {f_1} × {f_2} = {f_1 * f_2} != {n}")
        return None

    if verbose:
        print("\n✓ SUCCESS!")
        print(f"  f_1 = {f_1} (height)")
        print(f"  f_2 = {f_2} (average row length)")
        print(f"  {f_1} × {f_2} = {n}")
        print(f"  Iterations: {iterations:,}")

    return f_1, f_2, iterations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Factor a number using the interpolation method"
    )
    parser.add_argument("n", type=int, help="The number to factor")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument(
        "-t",
        "--timeout",
        type=int,
        default=None,
        help="Timeout in seconds (default: no timeout)",
    )
    parser.add_argument(
        "-l",
        "--log-interval",
        type=float,
        default=60.0,
        help="Status log interval in seconds (default: 60)",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=1,
        help="Number of threads to use (default: 1)",
    )

    args = parser.parse_args()

    if args.verbose:
        print(f"Factoring {args.n} using interpolation method")
        if args.timeout:
            print(f"Timeout: {args.timeout}s | Log interval: {args.log_interval}s")
        result = interpolate_factors(
            args.n,
            verbose=args.verbose,
            timeout=args.timeout,
            log_interval=args.log_interval,
            num_threads=args.threads,
        )
    else:
        result = interpolate_factors(
            args.n,
            verbose=False,
            timeout=args.timeout,
            log_interval=args.log_interval,
            num_threads=args.threads,
        )

    if result:
        f_1, f_2, iterations = result
        print(f"\n✓ SUCCESS!")
        print(f"  Factors: {f_1} × {f_2} = {args.n}")
        print(f"  Iterations: {iterations:,}")
    else:
        print(f"\n✗ FAILED")
        print(f"  Could not factor {args.n}")
