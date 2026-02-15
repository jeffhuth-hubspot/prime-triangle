#!/bin/bash
# Quick test script to verify interpolation logging works
# Uses a short timeout and log interval for quick testing

RSA100=1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139

# Create test input file
TEST_INPUT="test_interpolation_input.csv"
echo "n,f_1,f_2" > "$TEST_INPUT"
echo "$RSA100,0,0" >> "$TEST_INPUT"

echo "Testing interpolation logging with:"
echo "  Timeout: 60 seconds"
echo "  Log interval: 10 seconds"
echo "  Instances: 1"
echo "  Threads: 1"
echo ""

python3 batch_factor.py \
    --method interpolation \
    --input "$TEST_INPUT" \
    --instances 1 \
    --threads 1 \
    --timeout 60 \
    --log-interval 10 \
    --output test_interpolation_output.csv \
    2>&1 | tee test_interpolation.log

echo ""
echo "Test complete. Check test_interpolation.log for output."
