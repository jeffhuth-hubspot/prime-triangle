# Monitoring RSA-100 Factorization Runs

## Where to Find Status Logs

When you run `./run_rsa100.sh`, all logs are saved to a timestamped directory:

```
results/rsa100_YYYYMMDD_HHMMSS/
```

### Log Files

1. **`fermat.log`** - Complete output from Fermat method run
2. **`interpolation.log`** - Complete output from Interpolation method run
3. **`comparison.log`** - Results comparison output
4. **`fermat_rsa100.csv`** - Fermat results (CSV)
5. **`interpolation_rsa100.csv`** - Interpolation results (CSV)
6. **`comparison.csv`** - Side-by-side comparison (CSV)

## Real-Time Monitoring

### Option 1: Watch the Terminal
The script uses `tee` to display output in real-time. You'll see:
- Batch-level status updates every 5 minutes (300 seconds)
- Individual instance progress (if timeout is long)
- Final results and comparison

### Option 2: Tail the Log Files

**Find the most recent run:**
```bash
cd benchmarks
LATEST=$(ls -td results/rsa100_* | head -1)
echo "Monitoring: $LATEST"
```

**Watch Fermat logs in real-time:**
```bash
tail -f "$LATEST/fermat.log"
```

**Watch Interpolation logs in real-time:**
```bash
tail -f "$LATEST/interpolation.log"
```

**Watch both simultaneously (in separate terminals):**
```bash
# Terminal 1
tail -f "$LATEST/fermat.log"

# Terminal 2
tail -f "$LATEST/interpolation.log"
```

### Option 3: Check Status Periodically

**View last 50 lines of Fermat log:**
```bash
tail -50 "$LATEST/fermat.log"
```

**View last 50 lines of Interpolation log:**
```bash
tail -50 "$LATEST/interpolation.log"
```

**Check if still running:**
```bash
ps aux | grep -E "(batch_factor|run_rsa100)" | grep -v grep
```

## Status Update Format

Every 5 minutes, you'll see batch-level status updates like:

```
📊 [2026-01-17 14:30:00] Batch Status Update #1
   Elapsed: 5.0 min
   Completed: 0/1
   Remaining: 1
   Success rate: 0.0%
```

Individual instances may also log progress if the timeout is long enough.

## Quick Commands

**Find latest run directory:**
```bash
cd benchmarks
ls -td results/rsa100_* | head -1
```

**View latest Fermat log:**
```bash
tail -f $(ls -td results/rsa100_* | head -1)/fermat.log
```

**View latest Interpolation log:**
```bash
tail -f $(ls -td results/rsa100_* | head -1)/interpolation.log
```

**Check current status (one-liner):**
```bash
cd benchmarks && LATEST=$(ls -td results/rsa100_* | head -1) && echo "=== FERMAT ===" && tail -10 "$LATEST/fermat.log" && echo -e "\n=== INTERPOLATION ===" && tail -10 "$LATEST/interpolation.log" 2>/dev/null || echo "Not started yet"
```

## Expected Behavior

1. **Fermat runs first** (8 threads total: 2 instances × 4 threads)
   - Logs to: `$OUTPUT_DIR/fermat.log`
   - Results to: `$OUTPUT_DIR/fermat_rsa100.csv`

2. **Interpolation runs second** (8 threads total: 2 instances × 4 threads)
   - Logs to: `$OUTPUT_DIR/interpolation.log`
   - Results to: `$OUTPUT_DIR/interpolation_rsa100.csv`

3. **Comparison runs automatically**
   - Logs to: `$OUTPUT_DIR/comparison.log`
   - Results to: `$OUTPUT_DIR/comparison.csv`

## Troubleshooting

**If logs aren't updating:**
- Check if the process is still running: `ps aux | grep batch_factor`
- Check disk space: `df -h .`
- Verify the output directory exists and is writable

**If you need to stop the run:**
```bash
# Find and kill the process
pkill -f "batch_factor.py"
# Or more specifically:
pkill -f "batch_factor.py.*fermat"
pkill -f "batch_factor.py.*interpolation"
```
