# Caching Optimizations for Interpolation Method

## Overview

Added caching to reduce overhead and improve threading performance, similar to how Fermat benefits from caching.

## Caching Implementations

### 1. Row Length Caching (`get_row_length`)

**What it caches:**
- Row length formula: `2*r - 1`
- Uses `@lru_cache(maxsize=10000)` for automatic memory management

**Why it helps:**
- Row lengths are computed **thousands of times** during iteration
- Each iteration adds/removes rows, recalculating `2*r_t - 1` and `2*r_b - 1`
- Caching eliminates redundant calculations

**Impact:**
- For 162 iterations (like n=995), saves ~324 redundant calculations
- For longer runs, saves thousands of calculations
- Especially beneficial in multithreaded scenarios where multiple threads access similar row ranges

### 2. Valid Height Check Caching (`is_valid_height`)

**What it caches:**
- Results of `is_valid_height(h, n)` checks
- Semiprime status per `n` (avoids repeated `factorint` calls)

**Why it helps:**
- `factorint(n)` is expensive (prime factorization)
- Called multiple times during `precompute_valid_heights`
- In multithreaded scenarios, multiple threads may check the same heights

**Impact:**
- Eliminates redundant `factorint` calls
- Speeds up `precompute_valid_heights` significantly
- Reduces overhead when multiple threads check overlapping height ranges

### 3. Tiles Added Calculation Caching (`tiles_added_by_k_rows`)

**What it caches:**
- Results of `tiles_added_by_k_rows(r_b, k)` calculations
- Uses `@lru_cache(maxsize=1000)`

**Why it helps:**
- Called during optimization when trying different `k` values
- Same `(r_b, k)` pairs may be evaluated multiple times
- Helps during "quadratic jump" optimization

**Impact:**
- Reduces redundant calculations during optimization phase
- Speeds up the selection of optimal `k` values

### 4. Row and Gap Caching (`get_row_and_gap`)

**What it caches:**
- Results of `get_row_and_gap(n)` calculations
- Uses `@lru_cache(maxsize=100)`

**Why it helps:**
- Called once per factorization, but may be called multiple times in:
  - Multithreaded scenarios (each thread may call it)
  - Batch processing (same `n` processed multiple times)
  - Testing/debugging scenarios

**Impact:**
- Eliminates redundant square root calculations
- Especially helpful for large numbers where `newton_isqrt` is expensive

## Threading Benefits

### Before Caching
- Each thread recalculated the same values independently
- High overhead from redundant computations
- Limited scalability due to computational overhead

### After Caching
- Shared cache benefits all threads
- Reduced computational overhead per thread
- Better scalability - threads spend more time on actual work, less on redundant calculations

## Memory Considerations

- **Row length cache**: Max 10,000 entries (~80 KB)
- **Valid height cache**: Grows with unique `(h, n)` pairs, but typically small
- **Tiles cache**: Max 1,000 entries (~8 KB)
- **Row/gap cache**: Max 100 entries (~0.8 KB)

**Total overhead**: < 100 KB typically, negligible compared to the benefits.

## Performance Impact

### Expected Improvements

1. **Single-threaded**: 5-10% faster due to reduced redundant calculations
2. **Multithreaded**: 10-20% faster due to:
   - Shared cache benefits
   - Reduced overhead per thread
   - Better CPU utilization

### When Caching Helps Most

- **Long-running factorizations**: More iterations = more cache hits
- **Multithreaded runs**: Multiple threads benefit from shared cache
- **Batch processing**: Same numbers processed multiple times
- **Large numbers**: More expensive calculations benefit more from caching

## Comparison with Fermat

Fermat benefits from caching because:
- Pattern lookups are cached
- Square root calculations are cached
- Mod-16 pattern checks are fast lookups

Interpolation now benefits similarly:
- Row length calculations are cached
- Valid height checks are cached
- Initial state calculations are cached

This should help Interpolation scale better with threading, similar to Fermat.
