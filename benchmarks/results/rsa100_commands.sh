#!/bin/bash
# Generated RSA-100 test commands
# Generated: 2026-01-17 14:20:10

# RSA-100 Factorization Commands
# Timeout: 8 hours (28800 seconds)
# Log interval: 5 minutes (300 seconds)

RSA100=1522605027922533360535618378132637429718068114961380688657908494580122963258952897654000350692006139
TIMEOUT=28800
LOG_INTERVAL=300

# FERMAT METHOD (Recommended Configuration)
python batch_factor.py --method fermat \
    --numbers $RSA100 \
    --instances 2 \
    --threads 4 \
    --timeout $TIMEOUT \
    --log-interval $LOG_INTERVAL \
    --output results/fermat_rsa100_recommended.csv

# INTERPOLATION METHOD (Recommended Configuration)
python batch_factor.py --method interpolation \
    --numbers $RSA100 \
    --instances 2 \
    --threads 4 \
    --timeout $TIMEOUT \
    --log-interval $LOG_INTERVAL \
    --output results/interpolation_rsa100_recommended.csv

# COMPARE RESULTS
python compare_separate_batches.py \
    --fermat results/fermat_rsa100_recommended.csv \
    --interp results/interpolation_rsa100_recommended.csv \
    --output results/rsa100_comparison.csv

# OR USE AUTOMATED SCRIPT
./run_rsa100.sh
