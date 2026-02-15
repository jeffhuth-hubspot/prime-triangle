#!/usr/bin/env python3
"""
Analysis of interpolation factorization optimization opportunities.

Key insights:
1. Adding k rows to bottom adds: 2k*r_b + k² tiles
2. For odd composites, final height h must be odd
3. For semiprimes with n mod 6 ∈ {1,5}, h mod 6 ∈ {1,5}
4. We can calculate optimal k to jump closer to target
"""

import math
from sympy import factorint


def tiles_added_by_k_rows(r_b, k):
    """Calculate tiles added when adding k rows starting at r_b."""
    return 2 * k * r_b + k * k


def calculate_optimal_k(r_b, current_t, target_n, max_k=10):
    """Calculate optimal number of rows to add to get closest to target."""
    best_k = 1
    best_diff = abs((current_t + tiles_added_by_k_rows(r_b, 1)) - target_n)

    for k in range(2, max_k + 1):
        new_t = current_t + tiles_added_by_k_rows(r_b, k)
        diff = abs(new_t - target_n)
        if diff < best_diff:
            best_diff = diff
            best_k = k

    return best_k, best_diff


def is_valid_height(h, n):
    """Check if height h is valid for factorization of n."""
    # For odd composites, h must be odd
    if n % 2 == 1 and h % 2 == 0:
        return False

    # For semiprimes with n mod 6 ∈ {1,5}, h mod 6 ∈ {1,5}
    factors = factorint(n)
    if sum(factors.values()) == 2 and n % 6 in {1, 5}:
        if h % 6 not in {1, 5}:
            return False

    # h must divide n
    if n % h != 0:
        return False

    return True


def analyze_optimization_opportunities(n):
    """Analyze optimization opportunities for a given n."""
    r = math.ceil(math.sqrt(n))
    g = r * r - n
    x = math.ceil(math.sqrt(g)) if g > 0 else 0

    r_t = x + 1
    r_b = r
    h = r - x
    t = r_b * r_b - (r_t - 1) * (r_t - 1)

    print(f"\nAnalyzing n={n}:")
    print(f"  Initial: r_t={r_t}, r_b={r_b}, h={h}, t={t}")
    print(f"  Target: n={n}")
    print(f"  Difference: {abs(t - n)}")

    # Check valid heights
    print(
        f"\n  Valid heights (h must be odd, divide n, and for semiprimes mod6∈{{1,5}}):"
    )
    valid_heights = []
    for h_candidate in range(1, int(math.sqrt(n)) + 1):
        if n % h_candidate == 0:
            f2 = n // h_candidate
            if is_valid_height(h_candidate, n):
                valid_heights.append((h_candidate, f2))
                print(f"    h={h_candidate}, f2={f2} ✓")

    # Calculate optimal k
    if t < n:
        optimal_k, best_diff = calculate_optimal_k(r_b, t, n)
        print(
            f"\n  Optimal rows to add: k={optimal_k} (gets within {best_diff} of target)"
        )
        new_t = t + tiles_added_by_k_rows(r_b, optimal_k)
        print(f"    Would result in: t={new_t} (target: {n})")


if __name__ == "__main__":
    # Test with some examples
    test_numbers = [25, 35, 55, 209, 899]

    for n in test_numbers:
        analyze_optimization_opportunities(n)
        print()
