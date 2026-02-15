# Trapezoid Interpolation Factorization

Iterative interpolation method for factorization using Prime Triangle geometry.

## Overview

For a composite number `n = f_1 × f_2`, this method uses an iterative interpolation approach:

1. Start with a triangle section of `r` rows (from 1 to r², where `r = ceil(√n)`)
2. Remove `x = ceil(√g)` rows from the top (where `g = r² - n` is the gap)
3. This creates an isosceles trapezoid with height `h = r - x`
4. Iteratively adjust by:
   - Adding rows to the bottom if `t < n`
   - Removing rows from the top if `t > n`
5. When `t = n`, the factors are:
   - `f_1 = h` (height of the trapezoid)
   - `f_2 = n/h` (average row length)

## Key Insight

After the initial square root calculation, we only need addition and subtraction operations — no more expensive square roots!

## Features

- **Works for all composites**: Odd composites (n mod 6 can be 1, 3, or 5) and even composites
- **Multi-threading**: Strategy B - Parallel Height Search (each thread targets a different valid height)
- **Optimizations**: Batch row additions, height validation, quadratic jumps
- **Timeout & Logging**: Configurable timeouts and progress logging

## Installation

```bash
# From project root
cd trapezoid_interpolation
pip install -r ../requirements.txt
```

## Usage

### Factor a Single Number

```bash
# Basic usage
python interpolation_factor.py -n 209

# Verbose output
python interpolation_factor.py -n 209 -v

# With timeout
python interpolation_factor.py -n 209 --timeout 60
```

### Factor a Range

```bash
# Test range of numbers
python interpolation_factor.py --start 25 --end 500

# Only semiprimes
python interpolation_factor.py --start 25 --end 500 --semiprime-only
```

### Multi-threading

```bash
# Use 4 parallel processes (Strategy B: each targets a different valid height)
python interpolation_factor.py -n 995 --threads 4 -v

# With status logging
python interpolation_factor.py -n 995 --threads 4 --log-interval 60
```

## Options

- `-n, --number`: Single number to factor
- `--start`: Start of range to test
- `--end`: End of range to test (inclusive)
- `-v, --verbose`: Verbose output
- `--semiprime-only`: Only test semiprimes (exactly 2 prime factors)
- `--timeout`: Timeout in seconds (default: no timeout)
- `--log-interval`: Status log interval in seconds (default: 60)
- `-t, --threads`: Number of parallel processes (1-8, default: 1). Uses Strategy B: each thread targets a different valid height.

## Project Structure

```
trapezoid_interpolation/
├── interpolation_factor.py    # Main factorization implementation
├── analysis/                   # Analysis tools
│   └── interpolation_optimization_analysis.py
└── INTERPOLATION_OPTIMIZATIONS.md  # Optimization documentation
```

## Algorithm Details

### Step 1: Initial Setup
- Calculate `r = ceil(√n)` (row number)
- Calculate `g = r² - n` (gap to next square)
- Remove `x = ceil(√g)` rows from the top
- Initialize trapezoid: `r_t = x + 1`, `r_b = r`, `h = r - x`

### Step 2: Add Rows (if `t < n`)
- Add rows to the bottom of the trapezoid
- Optimized: Try adding multiple rows (k=1-5) to get closer to target
- Prefer heights that are valid divisors of `n`

### Step 3: Remove Rows (if `t > n`)
- Remove rows from the top of the trapezoid
- Continue until `t <= n`

### Convergence
- When `t = n`, factors are `f_1 = h` and `f_2 = n/h`
- For even heights, `f_2` equals the average of the two middle row lengths

## Multi-threading Strategy

**Strategy B: Parallel Height Search**
- Pre-compute all valid heights (divisors of `n` that satisfy constraints)
- Each thread targets a different valid height
- First thread to converge wins
- Cancels remaining threads when solution is found

## Even Number Handling

- **n mod 4 = 2**: Returns `(2, n/2)` immediately (algorithm doesn't converge)
- **n mod 4 = 0**: Algorithm converges normally

## Documentation

- `INTERPOLATION_OPTIMIZATIONS.md` - Detailed optimization strategies and analysis
