# Results Directory

This directory contains benchmark and factorization results.

## Directory Structure

### RSA-100 Runs
RSA-100 factorization runs are stored in timestamped directories:
```
rsa100_YYYYMMDD_HHMMSS/
├── fermat.log              # Fermat method output log
├── interpolation.log       # Interpolation method output log
├── comparison.log          # Comparison output log
├── fermat_rsa100.csv       # Fermat results (CSV)
├── interpolation_rsa100.csv # Interpolation results (CSV)
├── comparison.csv          # Side-by-side comparison (CSV)
└── rsa100_input.csv        # Input file used
```

Each run is self-contained with all logs and results.

### Archive
Old test runs and benchmark files are stored in `archive/`:
- `benchmark_*.csv` - Old benchmark test runs
- `batch_*.csv` - Old batch processing test runs
- `compare_*.csv` - Old comparison test runs
- `profile_*.csv` - Old profiling results

These can be deleted if not needed.

## Current Active Runs

To find the most recent RSA-100 run:
```bash
ls -td rsa100_* | head -1
```

To monitor a run in real-time:
```bash
LATEST=$(ls -td rsa100_* | head -1)
tail -f "$LATEST/interpolation.log"  # or fermat.log
```

## Cleanup

To clean up old archived files:
```bash
# Remove archived files older than 30 days
find archive/ -type f -mtime +30 -delete
```

To remove all archived files:
```bash
rm -rf archive/*
```
