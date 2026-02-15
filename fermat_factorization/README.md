# Fermat Factorization

Fermat factorization method using Prime Triangle geometry and mod-16 optimization.

## Overview

For a semiprime `n = f_1 × f_2`, if we can find squares `a²` and `b²` such that:
```
a² - n = b²  (i.e., the distance from n to a² is also a perfect square)
```

Then: `n = a² - b² = (a-b)(a+b)`, so `f_1 = a-b` and `f_2 = a+b`

This implementation uses the Prime Triangle to efficiently iterate through successive squares, with mod-16/mod-10/mod-9 filters to eliminate non-square distances quickly.

## Features

- **Mod-16 Optimization**: Uses pattern lookup table to filter ~99.4% of non-squares
- **Multi-threading**: Parallel processing for faster factorization
- **RSA Challenge Support**: Built-in support for RSA challenge numbers
- **Timeout & Logging**: Configurable timeouts and progress logging

## Installation

```bash
# From project root
cd fermat_factorization
pip install -r ../requirements.txt
```

## Usage

### Factor a Single Number

```bash
# Basic usage
python fermat_factor.py -n 209

# Verbose output
python fermat_factor.py -n 209 -v

# With timeout
python fermat_factor.py -n 209 --timeout 60
```

### Factor a Range

```bash
# Test range of numbers
python fermat_factor.py --start 25 --end 500

# Verbose output
python fermat_factor.py --start 25 --end 500 -v
```

### RSA Challenge Numbers

```bash
# List available RSA numbers
python fermat_factor.py --list-rsa

# Attempt to factor RSA-100
python fermat_factor.py --rsa RSA-100 --timeout 3600 --threads 8
```

### Multi-threading

```bash
# Use 4 parallel processes
python fermat_factor.py -n 209 --threads 4

# With status logging every 5 minutes
python fermat_factor.py --rsa RSA-100 --threads 8 --log-interval 300
```

## Options

- `-n, --number`: Single number to factor
- `--start`: Start of range to analyze
- `--end`: End of range to analyze
- `-v, --verbose`: Show detailed output
- `--csv`: Path to mod-16 pattern lookup CSV (default: `data/mod_row_bin_hex_lookup.csv`)
- `--list-rsa`: List available RSA challenge numbers
- `--rsa`: Attempt to factor an RSA number (e.g., RSA-100)
- `--timeout`: Timeout in seconds for RSA factoring attempts
- `-t, --threads`: Number of parallel processes (1-8, default: 1)
- `--log-interval`: Status log interval in seconds (default: 300)

## Data Files

- `data/mod_row_bin_hex_lookup.csv` - Mod-16 pattern lookup table for optimization
- `data/rsa_numbers.csv` - RSA challenge numbers

## Documentation

- `MOD6_OPTIMIZATION.md` - Details on mod-6 based optimizations

## Algorithm

1. Start with `a = ceil(√n)` (row number in Prime Triangle)
2. Calculate `d = a² - n` (gap to next square)
3. Check if `d` is a perfect square using fast filters:
   - Mod-16 filter (bitwise AND - fastest)
   - Mod-10, mod-9, mod-7, mod-11, mod-13 filters
   - Mod-9 refinement based on `n mod 6`
4. If `d = b²`, then `n = (a-b)(a+b)`
5. Otherwise, increment `a` and repeat

## Performance

- Combined filters eliminate ~99.4% of non-squares before expensive sqrt
- Multi-threading provides near-linear speedup for large numbers
- Pattern lookup table enables fast mod-16 filtering
