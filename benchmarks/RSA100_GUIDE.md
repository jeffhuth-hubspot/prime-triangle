# RSA-100 Factorization Guide

## Overview

RSA-100 is a 100-digit semiprime that was factored in 1991. Running factorization attempts on it provides a good benchmark for comparing Fermat and Interpolation methods over long periods (4-8 hours).

**RSA-100 value:**
```
1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139
```

## Recommendation: Run Separately

**For long-running batches (4-8 hours), run each method separately:**

### Advantages of Separate Runs

1. **Full resource dedication**: Each method gets 100% of CPU/memory
2. **No interference**: Methods don't compete for resources
3. **Easier monitoring**: Clean logs per method
4. **Flexible restart**: Can restart one method without affecting the other
5. **Method-specific optimization**: Can tune threads/instances per method

### When to Use Combined Runs

- Quick comparisons on small test cases
- When you want both methods to share resources equally
- For automated testing with same conditions

## Setup for 4-8 Hour Runs

### Option 1: Automated Script (Recommended)

```bash
# Run both methods separately with optimal settings
./run_rsa100.sh
```

This script:
- Runs Fermat with 2 instances × 4 threads = 8 total threads
- Runs Interpolation with 2 instances × 2 threads = 4 total threads
- Sets 8-hour timeout
- Logs progress every 5 minutes
- Automatically compares results at the end

### Option 2: Manual Separate Runs

**Fermat Method:**
```bash
python batch_factor.py --method fermat \
    --numbers 1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139 \
    --instances 2 --threads 4 \
    --timeout 28800 --log-interval 300 \
    --output results/fermat_rsa100.csv
```

**Interpolation Method:**
```bash
python batch_factor.py --method interpolation \
    --numbers 1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139 \
    --instances 2 --threads 2 \
    --timeout 28800 --log-interval 300 \
    --output results/interpolation_rsa100.csv
```

**Compare Results:**
```bash
python compare_separate_batches.py \
    --fermat results/fermat_rsa100.csv \
    --interp results/interpolation_rsa100.csv \
    --output results/rsa100_comparison.csv
```

## Configuration Recommendations

### For Your MacBook (10 cores, 16 GB RAM)

**Fermat Method:**
- Instances: 2
- Threads per instance: 4
- Total threads: 8
- Memory: ~0 MB per thread (negligible)

**Interpolation Method:**
- Instances: 2
- Threads per instance: 2
- Total threads: 4
- Memory: ~0.89 MB per thread (~3.6 MB total)

**Total System Load:**
- If running separately: 8 threads (Fermat) or 4 threads (Interpolation)
- If running concurrently: 12 threads total (within your 10-core limit with hyperthreading)

### Timeout Settings

- **8 hours**: `--timeout 28800` (recommended for overnight)
- **4 hours**: `--timeout 14400` (faster test)
- **No timeout**: Remove `--timeout` (will run until completion or manual stop)

### Logging Settings

- **5 minutes**: `--log-interval 300` (recommended for long runs)
- **1 minute**: `--log-interval 60` (more frequent updates)
- **10 minutes**: `--log-interval 600` (less frequent)

## What to Expect

### Progress Indicators

**Batch-level logs** (every 5 minutes):
```
📊 [2025-01-17 12:45:00] Batch Status Update #1
   Elapsed: 5.0 min
   Completed: 0/1
   Remaining: 1
   Success rate: 0.0%
```

**Individual method logs** (if verbose):
- Fermat: Shows checks performed, current square index
- Interpolation: Shows iterations, current height being tested

### Success Criteria

- **Success**: Factors found (`f_1` and `f_2` in results)
- **Partial progress**: Method completed checks/iterations but didn't find factors
- **Timeout**: Method hit timeout limit

### Comparison Metrics

After both runs complete, the comparison tool shows:
- Which method succeeded (if either)
- Time taken by each method
- Number of checks/iterations performed
- Winner determination

## Monitoring Long Runs

### Check Progress

```bash
# View latest log
tail -f results/rsa100_*/fermat.log
tail -f results/rsa100_*/interpolation.log

# Check if processes are still running
ps aux | grep batch_factor
```

### Resource Usage

```bash
# Monitor CPU and memory
top -pid $(pgrep -f batch_factor)
```

### Early Termination

If you need to stop early:
```bash
# Find and kill processes
pkill -f "batch_factor.py.*rsa100"
```

## Results Analysis

### After Completion

1. **Check individual results:**
   ```bash
   cat results/rsa100_*/fermat_rsa100.csv
   cat results/rsa100_*/interpolation_rsa100.csv
   ```

2. **View comparison:**
   ```bash
   cat results/rsa100_*/comparison.csv
   ```

3. **Review logs:**
   ```bash
   less results/rsa100_*/fermat.log
   less results/rsa100_*/interpolation.log
   ```

### Understanding Results

- **Success**: Method found factors (very unlikely for RSA-100 in 8 hours)
- **Timeout**: Method ran for full duration without finding factors
- **Progress**: Number of checks/iterations indicates how far method got

## Tips

1. **Start both methods at similar times** for fair comparison
2. **Use same timeout** for both methods
3. **Monitor system resources** to ensure no other heavy processes
4. **Save logs** for later analysis
5. **Run overnight** when system is idle for best performance

## Expected Outcomes

For RSA-100 (100 digits), both methods are unlikely to succeed in 4-8 hours, but you can compare:
- **Progress rate**: How many checks/iterations per hour
- **Resource efficiency**: CPU/memory usage
- **Scalability**: How well each method uses multiple threads

This helps determine which method might be better for even larger numbers or longer runs.
