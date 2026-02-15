# Fermat Factorization with Prime Triangle Optimization

This document describes a method for factoring semiprimes using **Fermat's Difference of Squares** combined with geometric insights from the **Prime Triangle**.

## The Core Idea

For any composite number `n = f₁ × f₂` where `f₁ ≤ f₂`, we can write:

```
n = a² - b²  where  a = (f₁ + f₂) / 2  and  b = (f₂ - f₁) / 2
```

This means: **if we find a perfect square `a²` such that `a² - n` is also a perfect square `b²`, then we can factor `n`.**

```
f₁ = a - b
f₂ = a + b
```

## Prime Triangle Geometry

The Prime Triangle naturally organizes integers by their relationship to perfect squares:

- **Row `r`** contains integers from `(r-1)² + 1` to `r²`
- Each integer `n` has a **gap** = `r² - n` (distance to the next perfect square)
- The row number is simply: `r = ⌈√n⌉` (ceiling of square root)

### Key Properties

For any `n`:
- **Row**: `r = ceil(sqrt(n))`
- **Position**: `p = n - (r-1)²`
- **Gap**: `g = r² - n` (this is the distance to check first!)

The gap tells us **exactly where to start checking** for Fermat factorization.

## The Algorithm

1. **Get row and gap** for `n`:
   ```python
   r = ceil(sqrt(n))
   gap = r² - n
   ```

2. **Check successive squares** `s₁, s₂, s₃, ...`:
   - `s₁ = r²` (distance = gap)
   - `s₂ = (r+1)²` (distance = gap + 2r + 1)
   - `s₃ = (r+2)²` (distance = gap + 2r + 1 + 2r + 3)
   - etc.

3. **For each square**, check if the distance is a perfect square:
   - If `sᵢ - n = b²`, then `n = (√sᵢ - b)(√sᵢ + b)`

---

## Optimization Layers

The key to fast factorization is eliminating non-square candidates **before** the expensive integer square root check. We apply multiple filtering layers in order of computational cost.

### Layer 1: Mod-16 Binary Pattern (75% filtered)

Based on `n mod 16` and `row mod 8`, we pre-compute which of the next 8 `a` values could possibly yield a square `d = a² - n`.

| Mod-16 Residue | Is Potential Square? |
|----------------|---------------------|
| 0, 1, 4, 9 | ✓ Yes |
| 2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15 | ✗ No |

**Implementation**: `d & 15 not in {0, 1, 4, 9}` → skip (bitwise, very fast)

See `mod_row_bin_hex_lookup.csv` for the complete pattern lookup table.

### Layer 2: Mod-10 Last Digit (40% filtered)

Perfect squares only end in certain digits.

| Last Digit | Is Potential Square? |
|------------|---------------------|
| 0, 1, 4, 5, 6, 9 | ✓ Yes |
| 2, 3, 7, 8 | ✗ No |

**Implementation**: `d % 10 not in {0, 1, 4, 5, 6, 9}` → skip

### Layer 3: Mod-9 Digit Sum (56% filtered)

The digit sum of a perfect square, when reduced mod 9, is always in {0, 1, 4, 7}.

| d mod 9 | Is Potential Square? |
|---------|---------------------|
| 0, 1, 4, 7 | ✓ Yes |
| 2, 3, 5, 6, 8 | ✗ No |

**Implementation**: `d % 9 not in {0, 1, 4, 7}` → skip

### Layer 4: Mod-6 Factor Constraints (33-67% filtered)

Based on `n mod 6`, we can constrain which `a` values are valid and refine the mod-9 check.

| N mod 6 | Factor Relationship | a Constraint | Valid d mod 9 |
|---------|---------------------|--------------|---------------|
| 1 | Both factors same residue | a ≢ 0 (mod 3) | **{0} only** |
| 5 | Factors differ in residue | a ≡ 0 (mod 3) | **{1, 4, 7} only** |

**Implementation**:
```python
if n % 6 == 1 and a % 3 == 0: continue  # Skip 33% of a values
if n % 6 == 5 and a % 3 != 0: continue  # Skip 67% of a values
```

See [MOD6_OPTIMIZATION.md](MOD6_OPTIMIZATION.md) for the full mathematical derivation.

### Layer 5: Additional Modular Checks

| Test | Quadratic Residues | Pass Rate |
|------|-------------------|-----------|
| mod 7 | {0, 1, 2, 4} | 57% |
| mod 11 | {0, 1, 3, 4, 5, 9} | 55% |
| mod 13 | {0, 1, 3, 4, 9, 10, 12} | 54% |

### Combined Filtering Power

| Layer | Filter | Cumulative Pass Rate |
|-------|--------|---------------------|
| 1 | mod-16 | 25% |
| 2 | mod-10 | 15% |
| 3 | mod-9 (generic) | 6.7% |
| 3' | mod-9 (refined by mod-6) | **1.7% - 5%** |
| 4 | mod-7, 11, 13 | **~0.6%** |

**Result**: Only ~0.6% of candidates require the expensive integer square root check!

### Layer 6: Newton's Integer Square Root

For very large numbers (100+ digits), we use Newton's method instead of `sympy.integer_nthroot`:

```python
def newton_isqrt(n):
    x = 1 << ((n.bit_length() + 1) >> 1)  # Initial guess
    while True:
        x1 = (x + n // x) >> 1
        if x1 >= x:
            return x
        x = x1
```

---

## Benchmarks

Tested on RSA challenge numbers with 8 parallel processes:

| Number | Digits | N mod 6 | Rate | Notes |
|--------|--------|---------|------|-------|
| RSA-100 | 100 | 1 | ~11M checks/s | Mod-6 saves 33% of iterations |
| RSA-110 | 110 | 1 | ~17M checks/s | Full 2-hour run: 72B checks |

### Throughput by Thread Count

| Threads | Checks/Second | Speedup |
|---------|---------------|---------|
| 1 | ~2M/s | 1x |
| 2 | ~4M/s | 2x |
| 4 | ~8M/s | 4x |
| 8 | ~16M/s | 8x |

### Wall-Clock Speedup from Optimizations

| Optimization | N ≡ 1 (mod 6) | N ≡ 5 (mod 6) |
|--------------|---------------|---------------|
| Mod-3 filter on `a` | ~1.2x | ~1.5x |
| Refined mod-9 | +10-15% | +5-10% |
| Newton's sqrt | ~same for <100 digits, faster for 100+ |

---

## Usage

### Factor a Single Number

```bash
python fermat_factor.py -n 209 -v
```

Output:
```
n=209, row=15, gap=16, key=1-1-1,7
Binary pattern: 10100000, valid indices: [0, 2]
N mod 6 = 5, mod9 residues: {1, 4, 7}
  s_1: a=15, s=225, d=16, sqrt check: True, b=4

✓ SUCCESS!
  Found at s_1: 15² - 209 = 4²
  15² - 4² = (15-4)(15+4)
  = 11 × 19 = 209
  Checks performed: 1
```

### Analyze a Range

```bash
python fermat_factor.py --start 25 --end 1000
```

### Attempt RSA Numbers

```bash
# List available RSA numbers
python fermat_factor.py --list-rsa

# Attempt factorization with timeout and parallelism
python fermat_factor.py --rsa RSA-100 --timeout 3600 --threads 8 --log-interval 300
```

Output includes periodic status updates:
```
📊 [2026-01-16 13:15:00] Status Update #1
   Elapsed: 5.0 min | Remaining: 55.0 min
   Checks: 3000.00M | Rate: 17.37M/s
   Cycles completed: 1,500,000,000
```

### Example Results

| n | row | gap | pattern | s_i | a | b | f₁ | f₂ | checks |
|---|-----|-----|---------|-----|---|---|----|----|--------|
| 35 | 6 | 1 | 10001000 | 1 | 6 | 1 | 5 | 7 | 1 |
| 209 | 15 | 16 | 10100000 | 1 | 15 | 4 | 11 | 19 | 1 |
| 899 | 30 | 1 | 10001000 | 1 | 30 | 1 | 29 | 31 | 1 |
| 995 | 32 | 29 | 00100010 | 71 | 102 | 97 | 5 | 199 | 18 |

---

## When Fermat Works Well

Fermat factorization is **most efficient when factors are close together**:

| Factor Relationship | Efficiency |
|--------------------| -----------|
| `f₁ ≈ f₂` (balanced) | Very fast (1-2 checks) |
| `f₁ << f₂` (unbalanced) | Slow (many checks) |

For semiprimes `p × q` where `p ≈ q ≈ √n`, this method excels.

## RSA Numbers

The [RSA Factoring Challenge](https://en.wikipedia.org/wiki/RSA_numbers) provides famous semiprimes. See `rsa_numbers.csv` for a list.

**Note**: RSA numbers are specifically chosen to have factors that are far apart AND very large, making them resistant to Fermat factorization. The method here is educational and works well for smaller semiprimes with balanced factors.

---

## Files

| File | Description |
|------|-------------|
| `fermat_factor.py` | Main factorization tool with multi-threading |
| `mod_row_bin_hex_lookup.csv` | Mod-16 pattern lookup table (128 entries) |
| `rsa_numbers.csv` | RSA challenge numbers for testing |
| `square_filter.py` | Analysis of square number filtering tests |
| [MOD6_OPTIMIZATION.md](MOD6_OPTIMIZATION.md) | Mathematical derivation of mod-6 constraints |

---

## Mathematical Notes

### Row from n (Integer Square Root)

```python
row = math.ceil(math.sqrt(n))
# Or equivalently:
row = math.isqrt(n - 1) + 1  # for n > 0
```

### Position from n

```python
row = ceil(sqrt(n))
position = n - (row - 1)**2
```

Note: `position` is related to the integer square root remainder:
- `isqrt(n) = row - 1` when `n` is not a perfect square
- The remainder is `n - isqrt(n)²` = `n - (row-1)²` = `position`

### Gap from n

```python
gap = row**2 - n = row**2 - ((row-1)**2 + position) = 2*row - 1 - position
```

Or simply:
```python
gap = row**2 - n
```

The gap is the "complement" of position within the row.

### Why Mod-6 Matters

For odd semiprimes N = f₁ × f₂ (where both factors are odd primes > 3):

- If N ≡ 1 (mod 6): f₁ ≡ f₂ (mod 6) — both factors have same residue
- If N ≡ 5 (mod 6): f₁ ≢ f₂ (mod 6) — factors have different residues

This constrains the parity of `a` and the mod-9 residue of `b²`, enabling significant filtering before expensive sqrt checks.
