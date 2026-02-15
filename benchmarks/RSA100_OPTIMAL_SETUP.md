# RSA-100 Optimal Batch Setup

## Summary

Based on threading analysis and caching optimizations, here are the optimal configurations for RSA-100 factorization attempts.

## Optimal Configurations

### Recommended Setup (Maximum Throughput)

**Both methods use the same configuration:**
- **Instances**: 2
- **Threads per instance**: 4
- **Total threads**: 8 per method
- **Rationale**: Best throughput, stays within 10 cores, good efficiency (68.9% for Interpolation)

```bash
# Fermat: 2 instances × 4 threads = 8 total
FERMAT_INSTANCES=2
FERMAT_THREADS=4

# Interpolation: 2 instances × 4 threads = 8 total (UPDATED with caching)
INTERP_INSTANCES=2
INTERP_THREADS=4
```

### Alternative: Efficiency-Focused

**For maximum efficiency (lower resource usage):**
- **Fermat**: 2 instances × 4 threads = 8 total (unchanged)
- **Interpolation**: 2 instances × 2 threads = 4 total (137.4% efficiency - super-linear!)

```bash
# Fermat: 2 instances × 4 threads = 8 total
FERMAT_INSTANCES=2
FERMAT_THREADS=4

# Interpolation: 2 instances × 2 threads = 4 total (maximum efficiency)
INTERP_INSTANCES=2
INTERP_THREADS=2
```

### Maximum Parallelism

**For maximum throughput (uses hyperthreading):**
- **Fermat**: 2 instances × 8 threads = 16 total
- **Interpolation**: 2 instances × 8 threads = 16 total (efficiency drops to 32.8%)

```bash
# Fermat: 2 instances × 8 threads = 16 total
FERMAT_INSTANCES=2
FERMAT_THREADS=8

# Interpolation: 2 instances × 8 threads = 16 total
INTERP_INSTANCES=2
INTERP_THREADS=8
```

## Why These Configurations?

### Fermat Method
- **Optimal**: 4-8 threads per instance
- **Peak throughput**: 4 threads (151.0% efficiency)
- **Efficiency stays above 50%**: Up to 8 threads
- **Recommended**: 2 instances × 4 threads = 8 total

### Interpolation Method (WITH CACHING)
- **Optimal throughput**: 4 threads per instance (68.9% efficiency)
- **Best efficiency**: 2 threads per instance (137.4% - super-linear!)
- **Efficiency stays above 50%**: Up to 4 threads
- **Recommended**: 2 instances × 4 threads = 8 total
- **Alternative**: 2 instances × 2 threads = 4 total (for maximum efficiency)

### Why Caching Changed Recommendations

**Before Caching:**
- Interpolation optimal: 2 threads
- Max useful: 4 threads (46.6% efficiency)

**After Caching:**
- Interpolation optimal: 4 threads (68.9% efficiency)
- Best efficiency: 2 threads (137.4% - super-linear!)
- Caching enables better "divide and conquer" through shared cache benefits

## Timeout and Logging

**Recommended Settings:**
- **Timeout**: 28,800 seconds (8 hours)
- **Log interval**: 300 seconds (5 minutes)
- **Rationale**: Long enough for meaningful progress, frequent enough for monitoring

## Execution Strategy

**Run methods separately** (recommended):
- Better resource isolation
- Full CPU/memory dedication per method
- Easier monitoring and restart
- Can run at different times

**Script**: `run_rsa100.sh` handles this automatically

## Expected Resource Usage

**With Recommended Setup (2×4 threads each):**
- **Fermat**: 8 threads, ~0 MB memory
- **Interpolation**: 8 threads, ~0-27 MB memory (with caching)
- **Total**: 16 threads (uses hyperthreading on 10-core system)
- **Cache overhead**: < 100 KB (negligible)

**With Efficiency Setup (2×4 + 2×2 threads):**
- **Fermat**: 8 threads
- **Interpolation**: 4 threads (137.4% efficiency!)
- **Total**: 12 threads (well within 10 cores)

## Script Status

✅ **`run_rsa100.sh` is ready to go!**

**Current Configuration:**
- Fermat: 2 instances × 4 threads = 8 total ✓
- Interpolation: 2 instances × 4 threads = 8 total ✓ (updated with caching)
- Timeout: 8 hours ✓
- Log interval: 5 minutes ✓
- Automatic result comparison ✓

**To run:**
```bash
cd benchmarks
./run_rsa100.sh
```

The script will:
1. Create timestamped output directory
2. Run Fermat method (8 threads total)
3. Run Interpolation method (8 threads total)
4. Compare results automatically
5. Save all logs and results

## Estimation Tool

Use `estimate_factorization.py` to get rough time estimates:

```bash
python estimate_factorization.py --method both \
    --instances 2 --fermat-threads 4 --interp-threads 4
```

**Note**: Estimates are very rough for RSA-100 scale numbers and may need calibration from actual runs.
