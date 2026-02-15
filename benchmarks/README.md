# Factorization Benchmark Suite

Comprehensive benchmarking suite to compare Fermat Factorization and Trapezoid Interpolation methods for semiprimes where `n mod 6 = 1` or `5`.

## Overview

This suite provides:
1. **Test Data Generation**: Create semiprime test cases with different factor ratios
2. **Benchmarking**: Compare both methods on the same test cases
3. **Analysis**: Generate statistics and identify performance patterns

## Setup

### Virtual Environment

The project uses a Python virtual environment. From the project root:

```bash
# Activate the virtual environment
source venv/bin/activate

# Or if you're in the benchmarks directory:
source ../venv/bin/activate
```

If the virtual environment doesn't exist, create it:

```bash
# From project root
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Verify Installation

```bash
python --version  # Should show Python 3.x
pip list  # Should show bokeh, sympy, numpy, matplotlib
```

## Quick Start

### 1. Generate Test Data

```bash
cd benchmarks

# Generate semiprimes with default settings
python generate_test_data.py

# Custom ranges and ratios
python generate_test_data.py \
    --min-size 1000 \
    --max-size 1000000 \
    --ratios 1.0 2.0 5.0 10.0 20.0 50.0 100.0 \
    --count 20
```

### 2. Run Benchmarks

```bash
# Basic benchmark
python benchmark.py

# With custom timeout and threading
python benchmark.py \
    --timeout 120 \
    --fermat-threads 4 \
    --interp-threads 4 \
    --limit 50
```

### 3. Analyze Results

Results are saved to `results/benchmark_YYYYMMDD_HHMMSS.csv` and include:
- Success rates for each method
- Execution times
- Iteration/check counts
- Winner for each test case

## Test Data Generation

### Using Generated Primes

The script can generate primes on the fly (slower but no dependencies):

```bash
python generate_test_data.py \
    --min-size 100 \
    --max-size 100000 \
    --ratios 1.0 5.0 10.0 \
    --count 10
```

### Using Prime Lists from GitHub

For larger test cases, download prime lists from GitHub:

```bash
# Example: Download first 10,000 primes
curl -o data/primes_10k.txt https://raw.githubusercontent.com/kimwalisch/primesieve/master/primes.txt

# Or use a CSV format
# Format: one prime per line, or comma-separated
```

Then use the prime file:

```bash
python generate_test_data.py \
    --prime-file data/primes_10k.txt \
    --min-size 10000 \
    --max-size 10000000 \
    --ratios 1.0 2.0 5.0 10.0 20.0 50.0 100.0 \
    --count 20
```

### Recommended Prime Sources

1. **primesieve** (GitHub: kimwalisch/primesieve)
   - Large prime lists in various formats
   - URL: `https://github.com/kimwalisch/primesieve`
   - Direct download: `https://raw.githubusercontent.com/kimwalisch/primesieve/master/primes.txt`

2. **Download Helper Script**
   ```bash
   # List available sources
   python download_primes.py --list

   # Download primes
   python download_primes.py primes_10k --output data/primes_10k.txt
   ```

3. **Generate locally with sympy**
   - The script can generate primes on the fly
   - Slower but no external dependencies
   - No download required

## Benchmark Options

```bash
python benchmark.py --help
```

Key options:
- `--input`: Input CSV with test cases (default: `data/semiprimes.csv`)
- `--output`: Output CSV for results (default: auto-generated timestamp)
- `--timeout`: Timeout per test case in seconds (default: 60)
- `--fermat-threads`: Threads for Fermat method (1-8, default: 1)
- `--interp-threads`: Threads for Interpolation method (1-8, default: 1)
- `--limit`: Limit number of test cases (for quick testing)
- `-v, --verbose`: Verbose output

## Understanding Results

### Success Rate
- Percentage of test cases each method successfully factored
- Methods may fail due to timeout or algorithm limitations

### Execution Time
- Wall-clock time for each factorization
- Includes all overhead (imports, setup, etc.)

### Performance Metrics
- **Fermat**: Number of square checks (`fermat_checks`) and square index (`fermat_s_index`)
- **Interpolation**: Number of iterations (`interp_iterations`)

### Winner
- Determined by fastest successful factorization
- "Tie" if times are equal (within floating point precision)

## Factor Ratio Analysis

The benchmark focuses on semiprimes with different factor ratios:
- **Ratio = 1.0**: Factors are equal (perfect square of a prime)
- **Ratio = 2.0-5.0**: Factors are close
- **Ratio = 10.0-50.0**: Factors are moderately far apart
- **Ratio = 100.0+**: Factors are very far apart (challenging cases)

## Expected Patterns

Based on algorithm characteristics:

### Fermat Method
- **Fast** when factors are close (small ratio)
- **Slower** when factors are far apart (large ratio)
- Performance depends on distance to nearest square

### Interpolation Method
- **Consistent** performance across ratios
- May be faster for unbalanced factors
- Performance depends on number of valid heights

## Example Workflow

```bash
# 1. Generate test data with various ratios
python generate_test_data.py \
    --min-size 1000 \
    --max-size 100000 \
    --ratios 1.0 2.0 5.0 10.0 20.0 50.0 \
    --count 15

# 2. Run benchmark
python benchmark.py \
    --timeout 30 \
    --limit 50

# 3. Review results
cat results/benchmark_*.csv | tail -20
```

## Output Files

- `data/semiprimes.csv`: Generated test cases
- `results/benchmark_*.csv`: Benchmark results with timestamps

## Batch Processing

For running multiple factorizations concurrently with process isolation:

### Single Method Batch

```bash
# Run 4 Fermat instances, 2 threads each (8 total threads)
python batch_factor.py --method fermat --input data/semiprimes.csv --instances 4 --threads 2

# Run 5 Interpolation instances, 2 threads each (10 total threads)
python batch_factor.py --method interpolation --input data/semiprimes.csv --instances 5 --threads 2

# With detailed logging (positions covered, operations, estimated completion)
python batch_factor.py \
    --method interpolation \
    --input data/semiprimes.csv \
    --instances 2 \
    --threads 4 \
    --log-file results/interpolation.log \
    --output results/interpolation.csv
```

### Compare Both Methods

```bash
# Quick comparison script (recommended)
./test_batch_logging.sh

# Or manually compare with detailed metrics
python3 -c "
import sys
sys.path.insert(0, '.')
from batch_factor import compare_methods_summary
compare_methods_summary(
    fermat_csv='results/fermat_test.csv',
    interp_csv='results/interpolation_test.csv',
    fermat_log='results/fermat_test.log',
    interp_log='results/interpolation_test.log'
)
"
```

The comparison includes:
- Success rates
- Total time and mean time
- Total operations (checks/iterations)
- Total positions covered
- Estimated completion time (based on progress through thread ranges)
- Average progress percentage

See `BATCH_PROCESSING.md` for detailed documentation.

## RSA-100 Factorization

### Long-Running Benchmarks (8 hours)

```bash
# Run both methods for 8 hours with comparison
./run_rsa100.sh

# This will:
# - Run Interpolation for 8 hours
# - Run Fermat for 8 hours
# - Compare results with detailed metrics
# - Save all logs and results to timestamped directory
```

### Finding Optimal Configuration

**Quick Test (Recommended):** Run short tests (5 minutes each) to find the best configuration:

```bash
# Test all configurations for both methods (~30-60 minutes total)
./find_optimal_config.sh both

# Test only Fermat configurations (~15-30 minutes)
./find_optimal_config.sh fermat

# Test only Interpolation configurations (~15-30 minutes)
./find_optimal_config.sh interpolation
```

This will test:
- 1 instance × 8 threads
- 2 instances × 4 threads
- 4 instances × 2 threads
- 8 instances × 1 thread
- 2 instances × 2 threads
- 4 instances × 4 threads

Each configuration runs for 5 minutes to get meaningful metrics. The script will:
- Extract positions covered, operations, and progress rate
- Rank configurations by performance (positions per second)
- Recommend the best configuration for your hardware
- Save all results for review

**Long-Running Test (Optional):** If you want to run full 8-hour tests for each configuration:

```bash
# Test all configurations for both methods (takes ~48 hours total)
./benchmark_configs.sh both
```

Use the quick test first to find the optimal configuration, then run that specific configuration for the full 8 hours using `run_rsa100.sh`.

## Maintenance

### Cleanup Old Results

Keep the benchmarks folder organized by archiving old test results:

```bash
# Archive old test_batch_logging directories (keeps last 5)
./cleanup_old_results.sh
```

This moves old test directories to `results/archive/` while keeping the 5 most recent.

## Detailed Logging and Metrics

The batch processing system now provides comprehensive metrics:

### Log File Analysis

When using `--log-file`, the system extracts:
- **Total Positions Covered**: Sum of all thread positions covered
- **Total Operations**: Total checks (Fermat) or iterations (Interpolation)
- **Average Progress**: Average progress percentage across all threads
- **Estimated Completion Time**: Calculated from current progress rate and remaining search space

### Comparison Summary

The comparison function (`compare_methods_summary`) provides side-by-side metrics:
- Success rates
- Execution times
- Operation counts
- Positions covered
- Estimated completion times (for comparing how far each method would need to go)

This helps identify which method and configuration is most efficient for your hardware.

## Notes

- Both methods are tested on the same semiprimes for fair comparison
- Only semiprimes where `n mod 6 = 1` or `5` are included
- Timeouts prevent individual test cases from running indefinitely
- Multi-threading can significantly improve performance for large numbers
- Batch processing uses process isolation to prevent interference
- Estimated completion times are calculated from thread ranges and current progress rates
- Log files are parsed to extract metrics even when processes are terminated early
