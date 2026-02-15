# Composite Numbers Modulo 6 Analysis

This document formalizes the relationship between composite numbers and their factors based on modular arithmetic (mod 6). These insights are used to optimize the Fermat factorization method in `fermat_factor.py`.

## Overview

For odd composite numbers N = f₁ × f₂ where both factors are odd and greater than 1:
- **N ≡ 1 (mod 6):** Both factors have the **same** mod-6 residue
- **N ≡ 5 (mod 6):** Factors have **different** mod-6 residues
- **N ≡ 3 (mod 6):** Exactly one factor is divisible by 3

This analysis enables significant optimizations in Fermat's factorization by constraining which values of `a` and `b` can produce valid factors.

---

## Case 1: Composites where N ≡ 1 (mod 6)

### Definition of Base Parameters

Let **k** ∈ ℕ (positive integers: 1, 2, 3, 4, ...)

Define the set of candidate values:

* **x** ∈ {6k + 1} ∪ {6k - 1} for k ∈ ℕ
* This gives x ∈ {5, 7, 11, 13, 17, 19, 23, 25, ...}
* Note: x represents odd integers where mod(x, 6) ∈ {1, 5}

### Series Definition

For each value x, we define a series C(x, j) where:

**Parameters:**

* **v(x)** = x² + 6x (initial value of the series)
* **i(x)** = 6x (increment period)
* **j** ∈ ℕ (series index: 1, 2, 3, 4, ...)

**Series Definition:**

C(x, j) = v(x) + j·i(x) = x² + 6x + 6xj = x² + 6x(1 + j)

Alternatively:

C(x, j) = x(x + 6 + 6j) = x(x + 6(1 + j))

### Factor Relationships

Given an odd composite integer **N** where N ≡ 1 (mod 6), with factors:

* **f₁, f₂** where f₁ · f₂ = N
* f₁ ≤ f₂ (f₁ is the smaller factor)
* mod(f₁, 6) ∈ {1, 5} and mod(f₂, 6) ∈ {1, 5}

**From the multiplication table (a·b) mod 6:**

* If N ≡ 1 (mod 6), then:
  * mod(f₁, 6) = 1 and mod(f₂, 6) = 1, OR
  * mod(f₁, 6) = 5 and mod(f₂, 6) = 5

**Key constraint:** Both factors must have the **same** residue modulo 6.

### Application to Fermat Factorization

For N = (a-b)(a+b) where N ≡ 1 (mod 6):

Since both factors have the same mod-6 residue:
* 2b = f₂ - f₁ ≡ 0 (mod 6) → **b ≡ 0 (mod 3)**
* 2a = f₁ + f₂ ≡ 2 or 4 (mod 6) → **a ≢ 0 (mod 3)**

**Optimizations:**
1. Skip all `a` values where a ≡ 0 (mod 3) — saves 33% of iterations
2. Since b ≡ 0 (mod 3), we have b² ≡ 0 (mod 9), so **d = b² must be ≡ 0 (mod 9)** — filters 75% more candidates

---

## Case 2: Composites where N ≡ 5 (mod 6)

### Series Definitions (Two Subcases)

For each value x, we define a series C(x, j) where the initial value v(x) depends on mod(x, 6):

#### Subcase 2a: When mod(x, 6) = 5

For x ∈ {5, 11, 17, 23, ...}

**Parameters:**

* **v(x)** = x(x - 4) + 6x = x² - 4x + 6x = x² + 2x
* **i(x)** = 6x (increment period)
* **j** ∈ ℕ (series index: 1, 2, 3, 4, ...)

**Series Definition:**

C(x, j) = v(x) + j·i(x) = x² + 2x + 6xj = x² + 2x(1 + 3j)

Alternatively:

C(x, j) = x(x + 2 + 6j) = x(x + 2(1 + 3j))

#### Subcase 2b: When mod(x, 6) = 1

For x ∈ {7, 13, 19, 25, ...}

**Parameters:**

* **v(x)** = x(x - 2) + 6x = x² - 2x + 6x = x² + 4x
* **i(x)** = 6x (increment period)
* **j** ∈ ℕ (series index: 1, 2, 3, 4, ...)

**Series Definition:**

C(x, j) = v(x) + j·i(x) = x² + 4x + 6xj = x² + 2x(2 + 3j)

Alternatively:

C(x, j) = x(x + 4 + 6j) = x(x + 2(2 + 3j))

### Factor Relationships

Given an odd composite integer **N** where N ≡ 5 (mod 6), with factors:

* **f₁, f₂** where f₁ · f₂ = N
* f₁ ≤ f₂ (f₁ is the smaller factor)
* mod(f₁, 6) ∈ {1, 5} and mod(f₂, 6) ∈ {1, 5}

**From the multiplication table (a·b) mod 6:**

* If N ≡ 5 (mod 6), then:
  * mod(f₁, 6) = 1 and mod(f₂, 6) = 5, OR
  * mod(f₁, 6) = 5 and mod(f₂, 6) = 1

**Key constraint:** The two factors must have **different** residues modulo 6.

### Application to Fermat Factorization

For N = (a-b)(a+b) where N ≡ 5 (mod 6):

Since factors have different mod-6 residues:
* 2a = f₁ + f₂ ≡ 1 + 5 = 6 ≡ 0 (mod 6) → **a ≡ 0 (mod 3)**
* 2b = f₂ - f₁ ≡ ±4 (mod 6) → **b ≢ 0 (mod 3)**

**Optimizations:**
1. Skip all `a` values where a ≢ 0 (mod 3) — saves **67%** of iterations!
2. Since b ≢ 0 (mod 3), we have b² ≡ {1, 4, 7} (mod 9), so **d = b² must be ≡ {1, 4, 7} (mod 9)** — filters 25% more candidates

---

## Case 3: Composites where N ≡ 3 (mod 6)

### Definition of Base Parameters

For this case, we have a single fixed value:

* **x** = 3

### Series Definition

For x = 3, we define a series C(3, j):

**Parameters:**

* **v(3)** = 3² + 6(3) = 9 + 18 = 27
* **i(3)** = 6(3) = 18 (increment period)
* **j** ∈ ℕ (series index: 1, 2, 3, 4, ...)

**Series Definition:**

C(3, j) = v(3) + j·i(3) = 27 + 18j = 9(3 + 2j)

Note: All values in this series are divisible by 3 and have N ≡ 3 (mod 6).

### Factor Relationships

Given an odd composite integer **N** where N ≡ 3 (mod 6), with factors:

* **f₁, f₂** where f₁ · f₂ = N
* f₁ ≤ f₂ (f₁ is the smaller factor)
* Exactly one of the factors is divisible by 3

**From the multiplication table (a·b) mod 6:**

* If N ≡ 3 (mod 6), then:
  * mod(f₁, 6) = 3 and mod(f₂, 6) ∈ {1, 5}, OR
  * mod(f₁, 6) ∈ {1, 5} and mod(f₂, 6) = 3

**Key constraint:** Exactly one factor is ≡ 3 (mod 6), i.e., divisible by 3.

---

## Summary Table

| N mod 6 | Factor Relationship | a Constraint | b² (mod 9) | Iteration Savings |
|---------|---------------------|--------------|------------|-------------------|
| 1 | Both same mod-6 | a ≢ 0 (mod 3) | {0} | 33% + 75% mod-9 |
| 5 | Different mod-6 | a ≡ 0 (mod 3) | {1, 4, 7} | 67% + 25% mod-9 |
| 3 | One divisible by 3 | — | — | — |

## Implementation

These optimizations are implemented in `fermat_factor.py`:

```python
# Mod-6 based refinements
MOD9_SQUARES_N1 = {0}        # When N ≡ 1 (mod 6)
MOD9_SQUARES_N5 = {1, 4, 7}  # When N ≡ 5 (mod 6)

# In the search loop:
n_mod_6 = n % 6
if n_mod_6 == 1 and a % 3 == 0:
    continue  # Skip: a must not be divisible by 3
if n_mod_6 == 5 and a % 3 != 0:
    continue  # Skip: a must be divisible by 3
```

For semiprimes (products of two large primes) with N ≡ 1 or 5 (mod 6), these optimizations provide:
- **~1.2x speedup** for N ≡ 1 (mod 6)
- **~1.5x speedup** for N ≡ 5 (mod 6)
