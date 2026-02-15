#!/bin/bash
# Run RSA-100 factorization with both methods separately
# Designed for long-running batches (8 hours per method)
#
# Features:
# - Runs Interpolation and Fermat methods sequentially
# - Each method runs for 8 hours (configurable)
# - Extracts detailed metrics from log files (positions covered, operations, est. completion)
# - Compares both methods with comprehensive summary
# - Saves all results to timestamped directory
#
# Usage:
#   ./run_rsa100.sh
#
# To find optimal instance/thread configuration, use:
#   ./find_optimal_config.sh both    # Quick test (~30-60 min)
#   ./benchmark_configs.sh both      # Full 8-hour tests (~48 hours)

# RSA-100 value
RSA100=1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139

# Configuration
TIMEOUT=28800  # 8 hours in seconds
LOG_INTERVAL=300  # 5 minutes
FERMAT_INSTANCES=2
FERMAT_THREADS=4
INTERP_INSTANCES=2
INTERP_THREADS=4  # UPDATED: Optimal with caching (was 2 before caching)
# INTERP_THREADS=2  # Alternative: Best efficiency (137.4% - super-linear speedup)

# Output directory
OUTPUT_DIR="results/rsa100_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUTPUT_DIR"

echo "=================================================================================="
echo "RSA-100 Factorization Batch Run"
echo "=================================================================================="
echo "RSA-100: $RSA100"
echo "Timeout: $TIMEOUT seconds (8 hours)"
echo "Log interval: $LOG_INTERVAL seconds (5 minutes)"
echo "Output directory: $OUTPUT_DIR"
echo "=================================================================================="
echo ""

# Create input file with RSA-100
INPUT_FILE="$OUTPUT_DIR/rsa100_input.csv"
echo "n,f_1,f_2" > "$INPUT_FILE"
echo "$RSA100,0,0" >> "$INPUT_FILE"

# Run Interpolation method
echo "Starting Interpolation method..."
echo "  Instances: $INTERP_INSTANCES"
echo "  Threads per instance: $INTERP_THREADS"
echo "  Total threads: $((INTERP_INSTANCES * INTERP_THREADS))"
echo ""

python3 batch_factor.py \
    --method interpolation \
    --input "$INPUT_FILE" \
    --instances "$INTERP_INSTANCES" \
    --threads "$INTERP_THREADS" \
    --timeout "$TIMEOUT" \
    --log-interval "$LOG_INTERVAL" \
    --output "$OUTPUT_DIR/interpolation_rsa100.csv" \
    --log-file "$OUTPUT_DIR/interpolation.log" \
    2>&1 | tee "$OUTPUT_DIR/interpolation.log"

INTERP_EXIT=$?

echo ""
echo "Interpolation method completed (exit code: $INTERP_EXIT)"
echo ""

# Run Fermat method
echo "Starting Fermat method..."
echo "  Instances: $FERMAT_INSTANCES"
echo "  Threads per instance: $FERMAT_THREADS"
echo "  Total threads: $((FERMAT_INSTANCES * FERMAT_THREADS))"
echo ""

python3 batch_factor.py \
    --method fermat \
    --input "$INPUT_FILE" \
    --instances "$FERMAT_INSTANCES" \
    --threads "$FERMAT_THREADS" \
    --timeout "$TIMEOUT" \
    --log-interval "$LOG_INTERVAL" \
    --output "$OUTPUT_DIR/fermat_rsa100.csv" \
    --log-file "$OUTPUT_DIR/fermat.log" \
    2>&1 | tee "$OUTPUT_DIR/fermat.log"

FERMAT_EXIT=$?

echo ""
echo "Fermat method completed (exit code: $FERMAT_EXIT)"
echo ""

# Compare results
echo "=================================================================================="
echo "Comparing Results"
echo "=================================================================================="
echo ""

python3 -c "
import sys
sys.path.insert(0, '.')
from batch_factor import compare_methods_summary
compare_methods_summary(
    fermat_csv='$OUTPUT_DIR/fermat_rsa100.csv',
    interp_csv='$OUTPUT_DIR/interpolation_rsa100.csv',
    fermat_log='$OUTPUT_DIR/fermat.log',
    interp_log='$OUTPUT_DIR/interpolation.log'
)
" 2>&1 | tee "$OUTPUT_DIR/comparison.log"

echo ""
echo "=================================================================================="
echo "All runs completed!"
echo "Results in: $OUTPUT_DIR"
echo "=================================================================================="
