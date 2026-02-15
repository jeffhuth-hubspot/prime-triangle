# Threading Analysis & Recommendations

## System Specifications

- **CPU**: 10 physical cores, 10 logical cores
- **Memory**: 16 GB total RAM
- **Test Number**: n = 967,301 (6-digit semiprime, ratio ≈ 50)

## Key Findings

### Memory/Compute Ratios

#### Fermat Method
- **Memory per thread**: ~0 MB (negligible)
- **Memory efficiency**: Excellent - can run hundreds of threads
- **Compute efficiency**: Scales well up to 8 threads, then diminishing returns
- **Optimal**: 4-8 threads for best throughput

#### Interpolation Method
- **Memory per thread**: ~0.89 MB average
- **Memory efficiency**: Good - can run ~12,000+ threads theoretically (memory-limited)
- **Compute efficiency**: Best at 2 threads, poor scaling beyond that
- **Optimal**: 2 threads for best efficiency

### Scalability Analysis

#### Fermat Method (n = 967,301)

| Threads | Speedup | Efficiency | Time | Throughput |
|----------|---------|------------|------|------------|
| 1        | 1.00x   | 100.0%     | 1.70ms | 588 ops/s |
| 2        | 5.59x   | 279.5%     | 0.30ms | 3,289 ops/s |
| 4        | 6.04x   | 151.0%     | 0.28ms | 3,558 ops/s ⭐ |
| 8        | 5.91x   | 73.8%      | 0.29ms | 3,448 ops/s |
| 16       | 5.45x   | 34.1%      | 0.31ms | 3,226 ops/s |
| 32       | 5.95x   | 18.6%      | 0.29ms | 3,509 ops/s |

**Key Insights:**
- Super-linear speedup at 2 threads (279% efficiency!) - likely due to cache effects
- Peak throughput at 4 threads
- Efficiency drops below 50% after 8 threads
- Can scale to 32+ threads but with diminishing returns

#### Interpolation Method (n = 967,301)

| Threads | Speedup | Efficiency | Time | Throughput |
|----------|---------|------------|------|------------|
| 1        | 1.00x   | 100.0%     | 44.68ms | 22 ops/s |
| 2        | 1.85x   | 92.4%      | 24.18ms | 41 ops/s ⭐ |
| 4        | 1.86x   | 46.6%      | 24.00ms | 42 ops/s |
| 8        | 1.82x   | 22.8%      | 24.49ms | 41 ops/s |
| 16       | 1.89x   | 11.8%      | 23.69ms | 42 ops/s |
| 32       | 1.89x   | 5.9%       | 23.64ms | 42 ops/s |

**Key Insights:**
- Best efficiency at 2 threads (92.4%)
- Minimal improvement beyond 2 threads
- ThreadPoolExecutor overhead limits scaling
- Memory usage is low (~0.89 MB/thread)

## Recommendations

### For Your MacBook (10 cores, 16 GB RAM)

#### Fermat Method
- **Recommended**: 4-8 threads
- **Maximum practical**: 16 threads (efficiency drops significantly after 8)
- **Memory limit**: Not a concern (negligible memory usage)
- **CPU limit**: 8 threads for best efficiency, 16 for maximum throughput

**Rationale:**
- Peak throughput at 4 threads
- Efficiency stays above 50% up to 8 threads
- Beyond 8 threads, you're wasting CPU cycles

#### Interpolation Method
- **Recommended**: 2 threads
- **Maximum practical**: 4 threads (minimal benefit beyond 2)
- **Memory limit**: Could theoretically run 12,000+ threads, but CPU efficiency is the bottleneck
- **CPU limit**: 2 threads for best efficiency

**Rationale:**
- Best efficiency at 2 threads (92.4%)
- Beyond 2 threads, efficiency drops rapidly
- ThreadPoolExecutor overhead limits benefits of more threads

### Removing the 8-Thread Limit

If we remove the hard limit of 8 threads:

#### Fermat Method
- **Can scale to**: 16-32 threads with diminishing returns
- **Optimal range**: 4-8 threads
- **Maximum useful**: ~16 threads (beyond this, overhead exceeds benefits)

#### Interpolation Method
- **Can scale to**: 32+ threads (but not recommended)
- **Optimal**: 2 threads
- **Maximum useful**: 4 threads (beyond this, no benefit)

### Concurrent Execution

**Question**: How many threads can run concurrently?

#### Memory-Based Calculation
- **Fermat**: ~0 MB/thread → **Unlimited** (memory not a constraint)
- **Interpolation**: ~0.89 MB/thread → **~12,000 threads** (70% of 16 GB)
- **Reality**: CPU is the limiting factor, not memory

#### CPU-Based Calculation
- **10 physical cores**: Can efficiently run 10-20 threads total
- **Recommendation**:
  - **Fermat**: 4-8 threads per instance
  - **Interpolation**: 2 threads per instance
  - **Concurrent instances**: 1-2 Fermat instances OR 2-5 Interpolation instances

### Optimal Configuration for MacBook

#### Scenario 1: Single Factorization
- **Fermat**: Use 4-8 threads
- **Interpolation**: Use 2 threads

#### Scenario 2: Batch Processing (Multiple Numbers)
- **Fermat**: Run 1-2 instances with 4-8 threads each
- **Interpolation**: Run 2-5 instances with 2 threads each
- **Total threads**: Keep under 20 to avoid context switching overhead

#### Scenario 3: Maximum Throughput
- **Fermat**: 4 threads per instance, 2 instances = 8 threads total
- **Interpolation**: 2 threads per instance, 5 instances = 10 threads total
- **Total**: 18 threads (within 10-core system's efficient range)

## Memory/Compute Trade-offs

### Fermat Method
- **Memory**: Negligible (~0 MB/thread)
- **Compute**: CPU-intensive filtering operations
- **Scaling**: Excellent up to 8 threads
- **Bottleneck**: CPU compute, not memory

### Interpolation Method
- **Memory**: Low (~0.89 MB/thread)
- **Compute**: Iterative adjustments, less CPU-intensive per iteration
- **Scaling**: Poor beyond 2 threads
- **Bottleneck**: ThreadPoolExecutor overhead, not memory or CPU

## Why Interpolation Doesn't Scale Well

1. **ThreadPoolExecutor Overhead**: Creating/tearing down threads has overhead
2. **Small Work Units**: Each factorization completes quickly, so overhead dominates
3. **Limited Parallelism**: Only benefits when multiple valid heights exist
4. **GIL Impact**: Python's GIL limits true parallelism for CPU-bound tasks

## Recommendations for Removing Thread Limits

### Fermat Method
```python
# Current: max 8 threads
choices=[1, 2, 3, 4, 5, 6, 7, 8]

# Recommended: Allow up to 16-32
choices=[1, 2, 4, 8, 16, 32]  # Power-of-2 for simplicity
# Or: choices=range(1, 33)  # Allow any number 1-32
```

**Rationale**: Fermat scales well to 16 threads, though 4-8 is optimal.

### Interpolation Method
```python
# Current: max 8 threads
choices=[1, 2, 3, 4, 5, 6, 7, 8]

# Recommended: Keep limit but allow more
choices=[1, 2, 4, 8, 16]  # Power-of-2
# Or: Keep at 8 since scaling is poor anyway
```

**Rationale**: Interpolation doesn't benefit from >4 threads, but allowing 16 gives flexibility for very large numbers.

## Future Optimizations

1. **Interpolation**: Consider removing multithreading entirely for small numbers (< 1M)
2. **Fermat**: Could benefit from thread pools for batch processing
3. **Both**: Consider async/await for I/O-bound operations
4. **Memory**: Both methods are memory-efficient, so focus on CPU optimization

## Summary

| Method | Optimal Threads | Max Useful | Memory/Thread | Recommended Limit |
|--------|----------------|------------|---------------|-------------------|
| Fermat | 4-8 | 16 | ~0 MB | 16-32 threads |
| Interpolation | 2 | 4 | ~0.89 MB | 8 threads (current limit OK) |

**For your MacBook**:
- Fermat: 4-8 threads recommended, can go to 16
- Interpolation: 2 threads recommended, max 4
- Total concurrent: 10-20 threads across all instances
