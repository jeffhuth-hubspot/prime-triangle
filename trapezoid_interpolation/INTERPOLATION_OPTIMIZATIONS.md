# Interpolation Factorization Optimizations

## Key Patterns and Formulas

### Row Addition Formula
When adding **k rows** to the bottom starting at row `r_b`:
- **Tiles added**: `2k*r_b + k²`
- This is a quadratic relationship: `k² + 2r_b*k`

### Height Constraints

For **odd composites**:
- Final height `h` must be **odd**
- `h` must divide `n`

For **semiprimes** where `n mod 6 ∈ {1, 5}`:
- `h mod 6 ∈ {1, 5}` (from MOD6_OPTIMIZATION.md)
- This eliminates 67% of invalid heights for `n mod 6 = 5`
- This eliminates 33% of invalid heights for `n mod 6 = 1`

### Convergence Pattern

The algorithm oscillates between:
1. Adding rows to bottom (increases `t` and `h`)
2. Removing rows from top (decreases `t` and `h`)

The goal is to reach `t = n` with a valid height `h`.

## Optimization Concepts Explained

### 1. Pre-computation of Valid Heights ✅ IMPLEMENTED

**What it does:**
- Before starting iterations, compute all divisors `h` of `n` that satisfy:
  - `h` is odd (for odd composites)
  - `h mod 6 ∈ {1,5}` (for semiprimes with `n mod 6 ∈ {1,5}`)
  - `h` divides `n`

**Benefits:**
- We know exactly which heights can succeed
- Can prioritize steps that lead to valid heights
- Can detect when we're on a path that won't succeed

**Example:** For `n=995`:
- Valid heights: `[1, 5, 199, 995]`
- Target height is `5` (since 995 = 5 × 199)
- Algorithm can prioritize steps that move toward `h=5`

### 2. More Aggressive Height Validation ✅ IMPLEMENTED

**What it means:**
- **Current approach**: Check if height is valid at the end
- **Aggressive approach**:
  - Skip iteration paths that lead to invalid heights
  - Calculate what height we'd end up at before committing to a step
  - Reject steps that would take us far from any valid height
  - Steer toward nearest valid height when possible

**Implementation:**
- Pre-compute valid heights upfront
- When choosing `k` (rows to add), prefer `k` values that lead to valid heights
- Add scoring: valid heights get bonus points, invalid heights get penalties
- Skip iterations that would keep us at invalid heights when close to target

**Example:**
- Current `h=26` (invalid for n=995, valid heights are [1,5,199,995])
- When choosing how many rows to add, prefer `k` that moves us toward `h=5`
- If we're at `h=24` and target is `h=5`, we need to remove rows (decrease h)

### 3. Quadratic Jump for Large Differences ✅ IMPLEMENTED

**What it means:**
- For large differences `diff = n - t`, instead of adding rows one-by-one:
  - Solve the quadratic equation to estimate optimal `k`
  - Equation: `2k*r_b + k² ≈ diff`
  - Rearranged: `k² + 2r_b*k - diff ≈ 0`
  - Solution: `k ≈ -r_b + sqrt(r_b² + diff)`

**Challenge:** We want to avoid square roots!

**Solution:** Use integer arithmetic to estimate `k`:
- For large `diff`: `k ≈ diff / (2*r_b)` (first-order approximation)
- Then search around that estimate (e.g., `k_estimate ± 2`)
- This avoids square roots while getting close to optimal `k`

**Example:**
- `n=995`, `t=988`, `r_b=32`, `diff=7`
- Estimate: `k ≈ 7 / (2*32) ≈ 0.1` → try `k=1`
- For larger diff like `diff=1000`, `r_b=100`:
  - Estimate: `k ≈ 1000 / 200 = 5`
  - Search `k ∈ {3,4,5,6,7}` to find best

**Benefits:**
- Reduces iterations for large differences
- Still avoids expensive square roots (uses integer division + small search)

## Multithreading Strategy Recommendation

### Recommended: **Strategy B - Parallel Height Search** ⭐

**Why Strategy B is best:**

1. **Clear division of work**: Each thread targets a specific valid height
   - Thread 1: Try to converge to `h = valid_heights[0]`
   - Thread 2: Try to converge to `h = valid_heights[1]`
   - Thread 3: Try to converge to `h = valid_heights[2]`
   - etc.

2. **No wasted work**: Each thread searches for a different solution
   - Unlike Strategy A where multiple threads might try similar approaches
   - Unlike Strategy C where binary search might require square roots

3. **Natural parallelism**:
   - For `n=995` with valid heights `[1, 5, 199, 995]`
   - 4 threads can work in parallel, each targeting one height
   - First to succeed wins

4. **Scales well**:
   - More valid heights = more parallel opportunities
   - Each thread has a clear, independent goal

**Implementation approach:**
```python
def interpolate_to_height(n, target_h, r_t_start, r_b_start, h_start, t_start):
    """Try to converge to a specific target height."""
    # Adjust algorithm to prefer steps that move toward target_h
    # Return when h == target_h and t == n
    pass

# Main multithreaded function
with ProcessPoolExecutor(max_workers=len(valid_heights)) as executor:
    futures = {
        executor.submit(interpolate_to_height, n, h, r_t, r_b, h_init, t_init): h
        for h in valid_heights
    }
    # First to succeed wins
```

**Why not Strategy A (Parallel Step Sizes)?**
- Multiple threads trying different `k` values might do redundant work
- Hard to know which `k` is best without trying them
- Less clear division of work

**Why not Strategy C (Different Convergence Strategies)?**
- Binary search on height might require square roots (defeats the purpose)
- Remove-then-add is just the reverse of add-then-remove
- Direct calculation only works for small differences

### Alternative: Hybrid Approach

For very large numbers, combine strategies:
- **Strategy B** for the main search (parallel height targeting)
- **Strategy A** within each thread (try different `k` values in parallel)
- This gives nested parallelism: heights × step sizes

## Implementation Status

✅ **Implemented:**
- Pre-computation of valid heights
- Newton's method for large number square roots (from fermat_factor.py)
- Batch row addition with quadratic jump estimation
- Height validation with scoring (prefers valid heights)
- Even number handling (mod 4 = 2 returns immediately)

🔄 **To Implement:**
- Multithreading with Strategy B (parallel height search)
- More aggressive early exit when far from valid heights
- Better quadratic jump for very large differences

## Performance Impact

**Expected improvements:**
- Pre-computation: Minimal overhead, helps guide search
- Quadratic jump: 10-30% reduction in iterations for large differences
- Height validation: 20-40% reduction by avoiding invalid paths
- Multithreading: Near-linear speedup (4 threads ≈ 4x faster for 4 valid heights)

**Example: n=995**
- Current: 162 iterations
- With optimizations: Potentially 50-100 iterations (targeting h=5 directly)
- With 4 threads: Could be 4x faster if targeting all 4 valid heights in parallel
