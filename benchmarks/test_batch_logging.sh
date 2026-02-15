#!/bin/bash
# Test script for batch logging (both Fermat and Interpolation)
# Tests 2 instances × 4 threads = 8 threads total with 10s log interval

# Check if venv is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  WARNING: Virtual environment not activated!"
    echo "Please activate your venv first:"
    echo "  source venv/bin/activate  # or your venv path"
    echo ""
    echo "Continuing anyway (may fail if dependencies missing)..."
    echo ""
fi

RSA100=1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139
TIMEOUT=60
LOG_INTERVAL=10

OUTPUT_DIR="results/test_batch_logging_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUTPUT_DIR"

INPUT_FILE="$OUTPUT_DIR/test_input.csv"
echo "n,f_1,f_2" > "$INPUT_FILE"
echo "$RSA100,0,0" >> "$INPUT_FILE"

echo "=========================================="
echo "Testing Batch Logging"
echo "  Instances: 2"
echo "  Threads per instance: 4"
echo "  Total threads: 8"
echo "  Timeout: $TIMEOUT seconds"
echo "  Log interval: $LOG_INTERVAL seconds"
echo "  Output directory: $OUTPUT_DIR"
echo "=========================================="
echo ""

# Test Interpolation method
echo "=========================================="
echo "TEST 1: Interpolation Method"
echo "=========================================="
python3 batch_factor.py \
    --method interpolation \
    --input "$INPUT_FILE" \
    --instances 2 \
    --threads 4 \
    --timeout "$TIMEOUT" \
    --log-interval "$LOG_INTERVAL" \
    --output "$OUTPUT_DIR/interpolation_test.csv" \
    --log-file "$OUTPUT_DIR/interpolation_test.log" \
    2>&1 | tee "$OUTPUT_DIR/interpolation_test.log"

echo ""
echo "Interpolation test completed. Check '$OUTPUT_DIR/interpolation_test.log'"
echo ""

# Test Fermat method
echo "=========================================="
echo "TEST 2: Fermat Method"
echo "=========================================="
python3 batch_factor.py \
    --method fermat \
    --input "$INPUT_FILE" \
    --instances 2 \
    --threads 4 \
    --timeout "$TIMEOUT" \
    --log-interval "$LOG_INTERVAL" \
    --output "$OUTPUT_DIR/fermat_test.csv" \
    --log-file "$OUTPUT_DIR/fermat_test.log" \
    2>&1 | tee "$OUTPUT_DIR/fermat_test.log"

echo ""
echo "Fermat test completed. Check '$OUTPUT_DIR/fermat_test.log'"
echo ""

# Compare methods
echo "=========================================="
echo "METHOD COMPARISON"
echo "=========================================="
python3 -c "
import sys
sys.path.insert(0, '.')
from batch_factor import compare_methods_summary
compare_methods_summary(
    fermat_csv='$OUTPUT_DIR/fermat_test.csv',
    interp_csv='$OUTPUT_DIR/interpolation_test.csv',
    fermat_log='$OUTPUT_DIR/fermat_test.log',
    interp_log='$OUTPUT_DIR/interpolation_test.log'
)
"

echo ""
echo "=========================================="
echo "All tests completed!"
echo "Check logs in: $OUTPUT_DIR"
echo "=========================================="
