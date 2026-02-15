# Benchmarks Folder Organization

## Recent Updates

### New Scripts

1. **`cleanup_old_results.sh`**
   - Archives old test result directories
   - Keeps the 5 most recent test runs
   - Moves older directories to `results/archive/`
   - Run periodically to keep folder organized

2. **`find_optimal_config.sh`** (Recommended for quick testing)
   - Tests different instance/thread combinations quickly
   - Runs each configuration for 5 minutes
   - Generates summary and recommends best configuration
   - Usage:
     ```bash
     ./find_optimal_config.sh both      # Test both methods (~30-60 min)
     ./find_optimal_config.sh fermat    # Test only Fermat (~15-30 min)
     ./find_optimal_config.sh interpolation  # Test only Interpolation (~15-30 min)
     ```

3. **`benchmark_configs.sh`** (For full 8-hour tests)
   - Tests different instance/thread combinations
   - Runs each configuration for 8 hours
   - Generates summary of positions covered, operations, and progress
   - Usage:
     ```bash
     ./benchmark_configs.sh both      # Test both methods (~48 hours)
     ./benchmark_configs.sh fermat    # Test only Fermat (~24 hours)
     ./benchmark_configs.sh interpolation  # Test only Interpolation (~24 hours)
     ```

### Updated Scripts

1. **`run_rsa100.sh`**
   - Now includes `--log-file` parameter for detailed metrics extraction
   - Uses new comparison function with comprehensive metrics
   - Shows estimated completion times in comparison

2. **`test_batch_logging.sh`**
   - Already updated with `--log-file` parameter
   - Includes method comparison with detailed metrics

## Folder Structure

```
benchmarks/
├── results/
│   ├── archive/              # Archived old test results
│   ├── rsa100_*/            # RSA-100 benchmark runs
│   └── test_batch_logging_*/ # Quick test runs
├── batch_factor.py          # Main batch processing script
├── run_rsa100.sh           # Long-running RSA-100 benchmarks
├── test_batch_logging.sh   # Quick test script
├── benchmark_configs.sh    # Configuration testing script
├── cleanup_old_results.sh  # Cleanup utility
└── README.md               # Main documentation
```

## Best Practices

1. **Regular Cleanup**: Run `./cleanup_old_results.sh` periodically to archive old test results
2. **Find Optimal Configuration**:
   - Use `find_optimal_config.sh` for quick testing (~30-60 min) to find best config
   - Then use `run_rsa100.sh` with optimal settings for full 8-hour runs
   - Or use `benchmark_configs.sh` for full 8-hour tests of all configs (~48 hours)
3. **Long Runs**: Use `run_rsa100.sh` for 8-hour benchmark runs with optimal configuration
4. **Quick Tests**: Use `test_batch_logging.sh` for quick validation

## Metrics Available

All batch runs now extract and display:
- **Total Positions Covered**: Sum of positions across all threads
- **Total Operations**: Checks (Fermat) or iterations (Interpolation)
- **Average Progress**: Average progress percentage
- **Estimated Completion Time**: Calculated from current progress rate and remaining search space

These metrics are available in:
- Detailed summary after each method run
- Method comparison table
- Log file analysis
