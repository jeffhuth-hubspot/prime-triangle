#!/bin/bash
# Quick benchmark to find optimal instance/thread configuration
# Runs short tests (2-5 minutes) to determine best configuration for RSA-100
# Then you can run the optimal config for the full 8 hours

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
TIMEOUT=300  # 5 minutes per configuration (enough to get meaningful metrics)
LOG_INTERVAL=60  # 1 minute

# Configurations to test (instances, threads_per_instance)
# Format: "instances:threads"
CONFIGS=(
    "1:8"      # 1 instance, 8 threads
    "2:4"      # 2 instances, 4 threads each
    "4:2"      # 4 instances, 2 threads each
    "8:1"      # 8 instances, 1 thread each
    "2:2"      # 2 instances, 2 threads each
    "4:4"      # 4 instances, 4 threads each
)

METHOD="${1:-both}"  # "fermat", "interpolation", or "both"

OUTPUT_BASE="results/optimal_config_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUTPUT_BASE"

INPUT_FILE="$OUTPUT_BASE/rsa100_input.csv"
echo "n,f_1,f_2" > "$INPUT_FILE"
echo "$RSA100,0,0" >> "$INPUT_FILE"

echo "=================================================================================="
echo "Finding Optimal Instance/Thread Configuration"
echo "=================================================================================="
echo "RSA-100: $RSA100"
echo "Test duration: $TIMEOUT seconds (5 minutes) per configuration"
echo "Log interval: $LOG_INTERVAL seconds (1 minute)"
echo "Method: $METHOD"
echo "Output directory: $OUTPUT_BASE"
echo "Configurations to test: ${#CONFIGS[@]}"
echo "Total time: ~$(( ${#CONFIGS[@]} * TIMEOUT / 60 )) minutes"
echo "=================================================================================="
echo ""

# Function to run a single configuration and extract metrics
run_config() {
    local method=$1
    local instances=$2
    local threads=$3
    local config_name="${instances}i_${threads}t"
    local output_dir="$OUTPUT_BASE/${method}_${config_name}"

    mkdir -p "$output_dir"

    echo "Testing: $method - $instances instances × $threads threads = $((instances * threads)) total threads"
    echo "  (Running for $TIMEOUT seconds - progress will be shown below)"
    echo ""

    # Use tee to show output while also saving to log file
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

    # Wait a moment for log file to be fully written
    sleep 1

    # Extract metrics from log
    echo "  Extracting metrics..."
    python3 -c "
import sys
sys.path.insert(0, '.')
from batch_factor import _extract_thread_metrics_from_log
import os
import time

log_file = '$output_dir/${method}.log'
# Wait for log file to exist and be readable
max_wait = 5
waited = 0
while not os.path.exists(log_file) and waited < max_wait:
    time.sleep(0.5)
    waited += 0.5

if os.path.exists(log_file):
    try:
        metrics = _extract_thread_metrics_from_log(log_file, '${method^}')
        positions = metrics.get('total_positions_covered', 0)
        if '${method}' == 'fermat':
            operations = metrics.get('total_checks_from_log', metrics.get('total_checks', 0))
        else:
            operations = metrics.get('total_iterations_from_log', metrics.get('total_iterations', 0))
        progress = metrics.get('avg_progress_pct', 0)

        # Calculate rate (positions per second)
        rate = positions / $TIMEOUT if positions > 0 and $TIMEOUT > 0 else 0

        print(f\"  ✓ Positions: {positions:,}\")
        print(f\"  ✓ Operations: {operations:,}\")
        print(f\"  ✓ Progress: {progress:.6f}%\")
        print(f\"  ✓ Rate: {rate:,.0f} positions/sec\")

        # Save to summary file
        with open('$OUTPUT_BASE/summary.txt', 'a') as f:
            f.write(f\"${method.upper()}: ${instances}i×${threads}t = {positions:,} positions, {operations:,} ops, {rate:,.0f} pos/sec\\n\")
    except Exception as e:
        print(f\"  ⚠ Error extracting metrics: {e}\")
else:
    print(f\"  ⚠ Log file not found: {log_file}\")
" || echo "  ⚠ Error extracting metrics"

    return $exit_code
}

# Clear summary file
> "$OUTPUT_BASE/summary.txt"

# Run benchmarks
echo "Starting quick benchmarks..."
echo ""

for config in "${CONFIGS[@]}"; do
    IFS=':' read -r instances threads <<< "$config"

    if [ "$METHOD" = "fermat" ] || [ "$METHOD" = "both" ]; then
        run_config "fermat" "$instances" "$threads"
        echo ""
    fi

    if [ "$METHOD" = "interpolation" ] || [ "$METHOD" = "both" ]; then
        run_config "interpolation" "$instances" "$threads"
        echo ""
    fi

    echo "---"
    echo ""
done

echo "=================================================================================="
echo "Benchmark Complete!"
echo "=================================================================================="
echo ""

# Analyze results and recommend best configuration
python3 -c "
import sys
sys.path.insert(0, '.')
import re

summary_file = '$OUTPUT_BASE/summary.txt'
if not os.path.exists(summary_file):
    print('No summary file found')
    sys.exit(1)

results = {}
with open(summary_file) as f:
    for line in f:
        # Parse: FERMAT: 2i×4t = 123,456 positions, 789,012 ops, 1,234 pos/sec
        match = re.match(r'(\w+):\s*(\d+)i×(\d+)t\s*=\s*([\d,]+)\s*positions,\s*([\d,]+)\s*ops,\s*([\d,]+)\s*pos/sec', line)
        if match:
            method, instances, threads, positions, ops, rate = match.groups()
            key = f'{method}_{instances}i_{threads}t'
            results[key] = {
                'method': method,
                'instances': int(instances),
                'threads': int(threads),
                'positions': int(positions.replace(',', '')),
                'operations': int(ops.replace(',', '')),
                'rate': int(rate.replace(',', ''))
            }

if not results:
    print('No results found')
    sys.exit(1)

# Find best for each method
methods = set(r['method'].lower() for r in results.values())
for method in sorted(methods):
    method_results = [r for r in results.values() if r['method'].lower() == method]
    if not method_results:
        continue

    # Best by rate (positions per second)
    best_rate = max(method_results, key=lambda x: x['rate'])

    print(f'{method.upper()} Method:')
    print(f'  Best configuration: {best_rate[\"instances\"]} instances × {best_rate[\"threads\"]} threads')
    print(f'  Rate: {best_rate[\"rate\"]:,} positions/sec')
    print(f'  Positions covered: {best_rate[\"positions\"]:,}')
    print(f'  Operations: {best_rate[\"operations\"]:,}')
    print()

    # Show all results sorted by rate
    print('  All configurations (sorted by rate):')
    sorted_results = sorted(method_results, key=lambda x: x['rate'], reverse=True)
    for r in sorted_results:
        print(f'    {r[\"instances\"]}i×{r[\"threads\"]}t: {r[\"rate\"]:,} pos/sec ({r[\"positions\"]:,} positions)')
    print()

print('================================================================================')
print('RECOMMENDATION:')
print('================================================================================')
print('Use the best configuration above for your 8-hour RSA-100 run.')
print('Update run_rsa100.sh with the recommended settings.')
print('================================================================================')
" 2>/dev/null || {
    echo "Summary of results:"
    cat "$OUTPUT_BASE/summary.txt"
}

echo ""
echo "Results saved to: $OUTPUT_BASE"
echo "Review the logs to see detailed metrics for each configuration."
