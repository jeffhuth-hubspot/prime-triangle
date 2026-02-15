# Batch Processing Guide

## Overview

The batch processing tools allow you to run multiple factorization instances concurrently without interference, with results automatically aggregated.

## Tools

### 1. `batch_factor.py` - Single Method Batch Processing

Run multiple instances of one method (Fermat or Interpolation) concurrently.

**Key Features:**
- Process isolation (each instance in separate process)
- Automatic result aggregation
- Summary statistics
- CSV output with timestamps

**Usage:**
```bash
# Basic usage
python batch_factor.py --method fermat --input data/semiprimes.csv --instances 4 --threads 2

# With specific numbers
python batch_factor.py --method interpolation --numbers 209 899 995 --instances 3 --threads 2

# Limit number of test cases
python batch_factor.py --method fermat --input data/semiprimes.csv --instances 4 --threads 2 --limit 20
```

**Options:**
- `--method`: `fermat` or `interpolation`
- `--input`: CSV file with test cases
- `--numbers`: Specific numbers to factor (alternative to --input)
- `--instances`: Number of concurrent instances (default: 1)
- `--threads`: Threads per instance (default: 1)
- `--timeout`: Timeout per case in seconds (default: no timeout)
- `--log-interval`: Status log interval in seconds for batch progress (default: no batch-level logging)
- `--output`: Output CSV file (default: auto-generated)
- `--limit`: Limit number of test cases

### 2. `compare_batch.py` - Comparative Batch Processing

Run both methods on the same test cases and compare results.

**Key Features:**
- Runs both Fermat and Interpolation
- Side-by-side comparison
- Winner determination
- Combined CSV output

**Usage:**
```bash
# Compare with optimal thread counts
python compare_batch.py --input data/semiprimes.csv \
    --fermat-instances 4 --fermat-threads 4 \
    --interp-instances 2 --interp-threads 2

# Quick test
python compare_batch.py --numbers 209 899 995 \
    --fermat-instances 2 --fermat-threads 4 \
    --interp-instances 2 --interp-threads 2
```

**Options:**
- `--input`: CSV file with test cases
- `--numbers`: Specific numbers to factor
- `--fermat-instances`: Number of Fermat instances (default: 2)
- `--fermat-threads`: Threads per Fermat instance (default: 4)
- `--interp-instances`: Number of Interpolation instances (default: 2)
- `--interp-threads`: Threads per Interpolation instance (default: 2)
- `--timeout`: Timeout per case in seconds (default: no timeout)
- `--log-interval`: Status log interval in seconds for batch progress (default: no batch-level logging)
- `--output-dir`: Output directory (default: results)
- `--limit`: Limit number of test cases

## Recommended Configurations

### For Your MacBook (10 cores, 16 GB RAM)

#### Fermat Method
```bash
# Optimal: 2 instances × 4 threads = 8 total threads
python batch_factor.py --method fermat --input data/semiprimes.csv \
    --instances 2 --threads 4

# Maximum: 2 instances × 8 threads = 16 total threads
python batch_factor.py --method fermat --input data/semiprimes.csv \
    --instances 2 --threads 8
```

#### Interpolation Method (WITH CACHING)
```bash
# Optimal: 2 instances × 4 threads = 8 total threads (best throughput)
python batch_factor.py --method interpolation --input data/semiprimes.csv \
    --instances 2 --threads 4

# Efficiency-focused: 2 instances × 2 threads = 4 total threads (137.4% efficiency!)
python batch_factor.py --method interpolation --input data/semiprimes.csv \
    --instances 2 --threads 2

# Maximum: 2 instances × 8 threads = 16 total threads (uses hyperthreading)
python batch_factor.py --method interpolation --input data/semiprimes.csv \
    --instances 2 --threads 8
```

#### Comparative
```bash
# Recommended: 2 Fermat (4 threads each) + 2 Interpolation (4 threads each) = 16 total
python compare_batch.py --input data/semiprimes.csv \
    --fermat-instances 2 --fermat-threads 4 \
    --interp-instances 2 --interp-threads 4

# Efficiency-focused: 2 Fermat (4 threads each) + 2 Interpolation (2 threads each) = 12 total
python compare_batch.py --input data/semiprimes.csv \
    --fermat-instances 2 --fermat-threads 4 \
    --interp-instances 2 --interp-threads 2
```

## Output Files

### Batch Results
- `results/batch_{method}_{timestamp}.csv`: Individual method results
- Contains: instance_id, n, method, success, time, f_1, f_2, threads, method-specific metrics

### Comparison Results
- `results/compare_fermat_{timestamp}.csv`: Fermat results
- `results/compare_interpolation_{timestamp}.csv`: Interpolation results
- `results/compare_combined_{timestamp}.csv`: Side-by-side comparison with winner

## Process Isolation

Each instance runs in a separate process using `ProcessPoolExecutor`, ensuring:
- No shared state conflicts
- Independent memory spaces
- True parallelism (not limited by Python GIL)
- Clean error isolation (one failure doesn't affect others)

## Memory Considerations

- **Fermat**: ~0 MB per thread → Can run many instances
- **Interpolation**: ~0-27 MB per thread (with caching) → Still very efficient
- **Cache overhead**: < 100 KB total (negligible)

**Example**: With 16 GB RAM, you could theoretically run:
- Fermat: 1000+ instances (memory not a constraint)
- Interpolation: ~12,000 instances (but CPU is the real limit)

**Reality**: CPU efficiency is the limiting factor, not memory.

## Status Logging and Timeouts

### Timeouts
- **Per-case timeout**: Use `--timeout` to set maximum time per test case
- Prevents individual cases from running indefinitely
- Recommended: 60-300 seconds depending on number size

### Status Logging
- **Batch-level logging**: Use `--log-interval` to get periodic progress updates
- Shows: elapsed time, completed/remaining cases, success rate
- Recommended: 60-300 seconds for long-running batches
- Individual instances may also log internally if timeout is long

**Example:**
```bash
# With timeout and status logging
python batch_factor.py --method fermat \
    --input data/semiprimes.csv \
    --instances 4 --threads 2 \
    --timeout 120 --log-interval 60
```

## Performance Tips

1. **Match instances to cores**: Don't exceed 2× physical cores for total threads
2. **Use optimal thread counts**:
   - Fermat: 4-8 threads per instance
   - Interpolation: 4 threads per instance (with caching), or 2 for maximum efficiency
3. **Batch size**: Process 10-50 cases per batch for good throughput
4. **Timeout**: Set reasonable timeouts to avoid hanging on difficult cases
5. **Logging**: Use `--log-interval` for long batches to monitor progress
6. **Caching benefits**: Interpolation now scales better with caching - use 4 threads for best throughput

## Separate vs Combined Runs

### When to Run Separately
- **Long-running batches** (hours): Better resource isolation
- **Different timeout needs**: Each method may need different time limits
- **Overnight runs**: Easier to monitor and restart if one fails
- **RSA-100 or large numbers**: Want to maximize resources per method

**Advantages:**
- Full CPU/memory dedicated to one method
- Can restart one method without affecting the other
- Easier to monitor progress separately
- Can run at different times

### When to Run Combined
- **Quick comparisons**: Same test cases, same conditions
- **Small batches**: Fast enough that overhead doesn't matter
- **Resource sharing**: When you want both methods to share CPU

**Advantages:**
- Single command to run both
- Automatic comparison
- Same execution environment

### Comparing Separate Runs

Use `compare_separate_batches.py` to compare results from separate batch runs:

```bash
# Compare separate Fermat and Interpolation batch results
python compare_separate_batches.py \
    --fermat results/batch_fermat_20250117_120000.csv \
    --interp results/batch_interpolation_20250117_120000.csv
```

This provides the same comparison analysis as `compare_batch.py` but works with results from separate runs.

## Example Workflows

### Large Batch Processing
```bash
# Process 100 semiprimes with Fermat
python batch_factor.py --method fermat \
    --input data/test_large_balanced.csv \
    --instances 2 --threads 4 \
    --timeout 60
```

### Quick Comparison
```bash
# Compare methods on 20 test cases
python compare_batch.py \
    --input data/test_medium.csv \
    --fermat-instances 2 --fermat-threads 4 \
    --interp-instances 2 --interp-threads 2 \
    --limit 20
```

### Long-Running RSA-100 (Separate Runs)
```bash
# Run both methods separately for 8 hours
./run_rsa100.sh

# Or manually:
# Fermat
python batch_factor.py --method fermat \
    --numbers 1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139 \
    --instances 2 --threads 4 \
    --timeout 28800 --log-interval 300 \
    --output results/fermat_rsa100.csv

# Interpolation (UPDATED: 4 threads per instance with caching optimizations)
python batch_factor.py --method interpolation \
    --numbers 1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139 \
    --instances 2 --threads 4 \
    --timeout 28800 --log-interval 300 \
    --output results/interpolation_rsa100.csv

# Compare
python compare_separate_batches.py \
    --fermat results/fermat_rsa100.csv \
    --interp results/interpolation_rsa100.csv
```

### Stress Test
```bash
# Test maximum concurrent load
python batch_factor.py --method fermat \
    --input data/test_unbalanced.csv \
    --instances 4 --threads 8 \
    --timeout 120
```
