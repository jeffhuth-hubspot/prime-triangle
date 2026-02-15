#!/bin/bash
# Benchmark different instance/thread combinations to find optimal configuration
# Runs RSA-100 for 8 hours with each configuration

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
TIMEOUT=28800  # 8 hours
LOG_INTERVAL=300  # 5 minutes

# Configurations to test (instances, threads_per_instance)
# Format: "instances:threads"
CONFIGS=(
    "1:8"      # 1 instance, 8 threads
    "2:4"      # 2 instances, 4 threads each
    "4:2"      # 4 instances, 2 threads each
    "8:1"      # 8 instances, 1 thread each
    "2:2"      # 2 instances, 2 threads each
    "4:4"      # 4 instances, 4 threads each (if CPU supports)
)

METHOD="${1:-both}"  # "fermat", "interpolation", or "both"

OUTPUT_BASE="results/benchmark_configs_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUTPUT_BASE"

INPUT_FILE="$OUTPUT_BASE/rsa100_input.csv"
echo "n,f_1,f_2" > "$INPUT_FILE"
echo "$RSA100,0,0" >> "$INPUT_FILE"

echo "=================================================================================="
echo "Benchmarking Instance/Thread Configurations"
echo "=================================================================================="
echo "RSA-100: $RSA100"
echo "Timeout: $TIMEOUT seconds (8 hours per configuration)"
echo "Log interval: $LOG_INTERVAL seconds (5 minutes)"
echo "Method: $METHOD"
echo "Output directory: $OUTPUT_BASE"
echo "Configurations to test: ${#CONFIGS[@]}"
echo "=================================================================================="
echo ""

# Function to run a single configuration
run_config() {
    local method=$1
    local instances=$2
    local threads=$3
    local config_name="${instances}i_${threads}t"
    local output_dir="$OUTPUT_BASE/${method}_${config_name}"

    mkdir -p "$output_dir"

    echo "=========================================="
    echo "Testing: $method - $instances instances × $threads threads = $((instances * threads)) total threads"
    echo "Config: $config_name"
    echo "Output: $output_dir"
    echo "=========================================="
    echo ""

    python3 batch_factor.py \
        --method "$method" \
        --input "$INPUT_FILE" \
        --instances "$instances" \
        --threads "$threads" \
        --timeout "$TIMEOUT" \
        --log-interval "$LOG_INTERVAL" \
        --output "$output_dir/${method}_rsa100.csv" \
        --log-file "$output_dir/${method}.log" \
        2>&1 | tee "$output_dir/${method}.log"

    local exit_code=$?

    echo ""
    echo "Completed: $method - $config_name (exit code: $exit_code)"
    echo ""

    # Extract summary metrics
    if [ -f "$output_dir/${method}.log" ]; then
        echo "Summary for $method - $config_name:" >> "$OUTPUT_BASE/summary.txt"
        python3 -c "
import sys
sys.path.insert(0, '.')
from batch_factor import _extract_thread_metrics_from_log
import os

log_file = '$output_dir/${method}.log'
if os.path.exists(log_file):
    metrics = _extract_thread_metrics_from_log(log_file, '${method^}')
    print(f\"  Positions Covered: {metrics.get('total_positions_covered', 'N/A'):,}\")
    if '${method}' == 'fermat':
        print(f\"  Total Checks: {metrics.get('total_checks_from_log', metrics.get('total_checks', 'N/A')):,}\")
    else:
        print(f\"  Total Iterations: {metrics.get('total_iterations_from_log', metrics.get('total_iterations', 'N/A')):,}\")
    if 'avg_progress_pct' in metrics:
        print(f\"  Avg Progress: {metrics['avg_progress_pct']:.8f}%\")
" >> "$OUTPUT_BASE/summary.txt"
        echo "" >> "$OUTPUT_BASE/summary.txt"
    fi

    return $exit_code
}

# Run benchmarks
for config in "${CONFIGS[@]}"; do
    IFS=':' read -r instances threads <<< "$config"

    if [ "$METHOD" = "fermat" ] || [ "$METHOD" = "both" ]; then
        run_config "fermat" "$instances" "$threads"
    fi

    if [ "$METHOD" = "interpolation" ] || [ "$METHOD" = "both" ]; then
        run_config "interpolation" "$instances" "$threads"
    fi

    echo "Waiting 10 seconds before next configuration..."
    sleep 10
done

echo "=================================================================================="
echo "All benchmark configurations completed!"
echo "Results in: $OUTPUT_BASE"
echo "Summary: $OUTPUT_BASE/summary.txt"
echo "=================================================================================="

# Print summary
if [ -f "$OUTPUT_BASE/summary.txt" ]; then
    echo ""
    echo "Summary of Results:"
    echo "==================="
    cat "$OUTPUT_BASE/summary.txt"
fi
