# Prime Triangle

An interactive visualization and analysis tool for exploring the Prime Triangle — a triangular arrangement of integers where each row ends on a perfect square, with numbers colored by their primality properties.

## Overview

The Prime Triangle arranges integers 1, 2, 3, ... in rows where:
- Row 1 contains integers 1 (ending at 1² = 1)
- Row 2 contains integers 2, 3, 4 (ending at 2² = 4)
- Row 3 contains integers 5, 6, 7, 8, 9 (ending at 3² = 9)
- Row n contains integers from (n-1)² + 1 to n²

Each number is colored based on its properties:
- **Yellow**: Square numbers
- **Red**: Prime numbers
- **Light Blue**: Semiprimes where n mod 6 = 1 or 5 (Semiprime*)
- **Light Green**: Other composite numbers

![Prime Triangle - 25 rows](prime_triangle_25.png)

## Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Prime Triangle Visualization

Generate an interactive or static visualization of the Prime Triangle.

```bash
# Interactive HTML - opens in browser with zoom/pan and hover tooltips
python main.py 25                                    # 25 rows, opens in browser
python main.py 50 --width 1800 --height 1200         # Larger view for more rows

# Export to PNG (used for README image)
python main.py 25 --export prime_triangle_25.png --width 1200 --height 800

# Export to other formats
python main.py 25 --export output.svg                # Vector SVG
python main.py 25 --export output.html               # Standalone interactive HTML

# Open exported HTML in browser
open prime_triangle_25.html                          # macOS
xdg-open prime_triangle_25.html                      # Linux
start prime_triangle_25.html                         # Windows
```

### Options

| Option | Description |
|--------|-------------|
| `rows` | Number of rows (max integer = rows²) |
| `--export, -e` | Export to file (.svg, .png, .html) |
| `--width, -W` | View width in pixels (default: 1400) |
| `--height, -H` | View height in pixels (default: 900) |
| `--size, -s` | Triangle size in pixels (default: 50) |
| `--font, -f` | Base font size (default: 14) |
| `--no-labels` | Hide number labels |

---

## Number Classification

Numbers are classified into four types:

| Type | Description | Color in Visualization |
|------|-------------|------------------------|
| **Prime** | Prime number | 🔴 Red |
| **Semiprime*** | Product of exactly 2 primes AND n mod 6 ∈ {1, 5} | 🔵 Light Blue |
| **Composite** | More than 2 prime factors | 🟢 Light Green |

The **Semiprime*** distinction (mod 6 = 1 or 5) is significant because these numbers share properties with primes in the prime triangle structure.

---

## Quadratic Sequences

The Prime Triangle reveals remarkable quadratic sequences along its vertical columns and diagonals. Four sequence types are supported:

### Sequence Types

| Type | Formula | Description | Best Base | %P+S |
|------|---------|-------------|-----------|------|
| **Vertical Right** | (base+n)² - n | Columns on right edge | 41 | 97.3% |
| **Vertical Left** | (base+n)² + (n+1) | Columns on left edge | 110 | 94.0% |
| **Diagonal Right** | (base+n)² - (2+3n) | Diagonals from right | 15 | 97.4% |
| **Diagonal Left** | (base+n)² + (1+3n) | Diagonals from left | 36 | 94.7% |

**Note**: Right-side sequences work best with **ODD** bases; left-side sequences work best with **EVEN** bases.

### Generate Sequence Terms

Use `quadratic_sequence.py` to generate and analyze terms:

```bash
# Vertical sequences
python quadratic_sequence.py 41 100                      # Vertical right (default, Euler polynomial!)
python quadratic_sequence.py 110 100 --vertical-left     # Vertical left

# Diagonal sequences
python quadratic_sequence.py 15 100 --diagonal-right     # Best diagonal (97.4%)
python quadratic_sequence.py 36 100 --diagonal-left      # Best left diagonal (94.7%)

# Export to CSV
python quadratic_sequence.py 41 1000 -o euler_primes.csv
```

### Output Example

```
Quadratic Sequence: (41 + n)² - n
Vertical Right (columns on right edge)
================================================================================
   n |      Value | mod 6 | Type         | Factorization
--------------------------------------------------------------------------------
   0 |       1681 |     5 | Prime        | 1681
   1 |       1763 |     5 | Prime        | 1763
   2 |       1847 |     5 | Prime        | 1847
...
================================================================================
Summary (100 terms):
  Primes:                      86 (86.0%)
  Semiprimes (mod 6=1 or 5):   14 (14.0%)
  Prime + Semiprime*:         100 (100.0%)
```

---

## Find Candidates

Use `find_candidates.py` to scan for bases that produce mostly prime/semiprime sequences:

```bash
# Scan vertical sequences (default)
python find_candidates.py 1 100                      # Strict: all terms prime/semiprime

# Allow some composites
python find_candidates.py 1 500 -n 18 -t 2          # 18 terms, allow 2 composites

# Specific sequence types
python find_candidates.py 1 500 --vertical-right    # Vertical right only
python find_candidates.py 1 500 --vertical-left     # Vertical left only
python find_candidates.py 1 500 --diagonal-right    # Diagonal right only
python find_candidates.py 1 500 --diagonal-left     # Diagonal left only
python find_candidates.py 1 500 --all               # All four types
```

### Options

| Option | Description |
|--------|-------------|
| `start` | Starting base value |
| `end` | Ending base value (inclusive) |
| `-n, --terms` | Number of terms to check (default: 12) |
| `-t, --tolerance` | Composites allowed (default: 0 = strict) |
| `-vr, --vertical-right` | Check vertical right: (base+n)²-n |
| `-vl, --vertical-left` | Check vertical left: (base+n)²+(n+1) |
| `-dr, --diagonal-right` | Check diagonal right: (base+n)²-(2+3n) |
| `-dl, --diagonal-left` | Check diagonal left: (base+n)²+(1+3n) |
| `--all` | Check all four sequence types |

---

## Candidate Tables (First 1000 Terms)

Candidates found by checking first 18 terms with ≤2 composites allowed, scanning bases 1-500.

**Legend**: **Bold** = top performer, ★ = 85%+ Prime+Semiprime rate

### Vertical Right Candidates (ODD bases)

| Base | Formula | Primes | Semi* | Comp | %Prime | %Semi* | %Comp | %P+S |
|------|---------|--------|-------|------|--------|--------|-------|------|
| 1 | (1+n)²-n | 189 | 315 | 495 | 18.90% | 31.50% | 49.50% | 50.40% |
| 11 | (11+n)²-n | 281 | 462 | 257 | 28.10% | 46.20% | 25.70% | 74.30% |
| 17 | (17+n)²-n | 355 | 491 | 154 | 35.50% | 49.10% | 15.40% | 84.60% |
| **41** | **(41+n)²-n** | **558** | **415** | **27** | **55.80%** | **41.50%** | **2.70%** | **97.30%** ★ |
| 47 | (47+n)²-n | 272 | 483 | 245 | 27.20% | 48.30% | 24.50% | 75.50% |
| 59 | (59+n)²-n | 313 | 484 | 203 | 31.30% | 48.40% | 20.30% | 79.70% |
| 101 | (101+n)²-n | 417 | 473 | 110 | 41.70% | 47.30% | 11.00% | 89.00% ★ |
| 107 | (107+n)²-n | 430 | 466 | 104 | 43.00% | 46.60% | 10.40% | 89.60% ★ |
| 137 | (137+n)²-n | 311 | 479 | 210 | 31.10% | 47.90% | 21.00% | 79.00% |
| 311 | (311+n)²-n | 346 | 469 | 185 | 34.60% | 46.90% | 18.50% | 81.50% |
| 347 | (347+n)²-n | 353 | 483 | 164 | 35.30% | 48.30% | 16.40% | 83.60% |

### Vertical Left Candidates (EVEN bases)

| Base | Formula | Primes | Semi* | Comp | %Prime | %Semi* | %Comp | %P+S |
|------|---------|--------|-------|------|--------|--------|-------|------|
| 2 | (2+n)²+(n+1) | 313 | 453 | 234 | 31.30% | 45.30% | 23.40% | 76.60% |
| 6 | (6+n)²+(n+1) | 157 | 293 | 550 | 15.70% | 29.30% | 55.00% | 45.00% |
| 14 | (14+n)²+(n+1) | 237 | 425 | 338 | 23.70% | 42.50% | 33.80% | 66.20% |
| 20 | (20+n)²+(n+1) | 258 | 461 | 281 | 25.80% | 46.10% | 28.10% | 71.90% |
| 44 | (44+n)²+(n+1) | 348 | 471 | 181 | 34.80% | 47.10% | 18.10% | 81.90% |
| 50 | (50+n)²+(n+1) | 268 | 455 | 277 | 26.80% | 45.50% | 27.70% | 72.30% |
| 74 | (74+n)²+(n+1) | 401 | 488 | 111 | 40.10% | 48.80% | 11.10% | 88.90% ★ |
| 104 | (104+n)²+(n+1) | 319 | 471 | 210 | 31.90% | 47.10% | 21.00% | 79.00% |
| **110** | **(110+n)²+(n+1)** | **444** | **496** | **60** | **44.40%** | **49.60%** | **6.00%** | **94.00%** ★ |
| 152 | (152+n)²+(n+1) | 310 | 440 | 250 | 31.00% | 44.00% | 25.00% | 75.00% |
| 170 | (170+n)²+(n+1) | 421 | 487 | 92 | 42.10% | 48.70% | 9.20% | 90.80% ★ |
| 194 | (194+n)²+(n+1) | 347 | 492 | 161 | 34.70% | 49.20% | 16.10% | 83.90% |
| 272 | (272+n)²+(n+1) | 277 | 470 | 253 | 27.70% | 47.00% | 25.30% | 74.70% |
| 284 | (284+n)²+(n+1) | 455 | 471 | 74 | 45.50% | 47.10% | 7.40% | 92.60% ★ |
| 314 | (314+n)²+(n+1) | 408 | 500 | 92 | 40.80% | 50.00% | 9.20% | 90.80% ★ |
| 324 | (324+n)²+(n+1) | 262 | 329 | 409 | 26.20% | 32.90% | 40.90% | 59.10% |
| 380 | (380+n)²+(n+1) | 317 | 486 | 197 | 31.70% | 48.60% | 19.70% | 80.30% |
| 404 | (404+n)²+(n+1) | 305 | 462 | 233 | 30.50% | 46.20% | 23.30% | 76.70% |
| 440 | (440+n)²+(n+1) | 366 | 476 | 158 | 36.60% | 47.60% | 15.80% | 84.20% |
| 464 | (464+n)²+(n+1) | 321 | 507 | 172 | 32.10% | 50.70% | 17.20% | 82.80% |
| 470 | (470+n)²+(n+1) | 337 | 476 | 187 | 33.70% | 47.60% | 18.70% | 81.30% |

### Diagonal Right Candidates (ODD bases)

| Base | Formula | Primes | Semi* | Comp | %Prime | %Semi* | %Comp | %P+S |
|------|---------|--------|-------|------|--------|--------|-------|------|
| 3 | (3+n)²-(2+3n) | 164 | 366 | 470 | 16.40% | 36.60% | 47.00% | 53.00% |
| 5 | (5+n)²-(2+3n) | 285 | 458 | 257 | 28.50% | 45.80% | 25.70% | 74.30% |
| 7 | (7+n)²-(2+3n) | 363 | 487 | 150 | 36.30% | 48.70% | 15.00% | 85.00% ★ |
| 9 | (9+n)²-(2+3n) | 194 | 396 | 410 | 19.40% | 39.60% | 41.00% | 59.00% |
| 11 | (11+n)²-(2+3n) | 222 | 417 | 361 | 22.20% | 41.70% | 36.10% | 63.90% |
| **15** | **(15+n)²-(2+3n)** | **574** | **400** | **26** | **57.40%** | **40.00%** | **2.60%** | **97.40%** ★ |
| 17 | (17+n)²-(2+3n) | 283 | 481 | 236 | 28.30% | 48.10% | 23.60% | 76.40% |
| 21 | (21+n)²-(2+3n) | 324 | 484 | 192 | 32.40% | 48.40% | 19.20% | 80.80% |
| 27 | (27+n)²-(2+3n) | 239 | 433 | 328 | 23.90% | 43.30% | 32.80% | 67.20% |
| 33 | (33+n)²-(2+3n) | 256 | 447 | 297 | 25.60% | 44.70% | 29.70% | 70.30% |
| 35 | (35+n)²-(2+3n) | 439 | 460 | 101 | 43.90% | 46.00% | 10.10% | 89.90% ★ |
| 37 | (37+n)²-(2+3n) | 441 | 464 | 95 | 44.10% | 46.40% | 9.50% | 90.50% ★ |
| 43 | (43+n)²-(2+3n) | 290 | 466 | 244 | 29.00% | 46.60% | 24.40% | 75.60% |
| 47 | (47+n)²-(2+3n) | 327 | 481 | 192 | 32.70% | 48.10% | 19.20% | 80.80% |
| 51 | (51+n)²-(2+3n) | 243 | 457 | 300 | 24.30% | 45.70% | 30.00% | 70.00% |
| 55 | (55+n)²-(2+3n) | 344 | 479 | 177 | 34.40% | 47.90% | 17.70% | 82.30% |
| 57 | (57+n)²-(2+3n) | 269 | 460 | 271 | 26.90% | 46.00% | 27.10% | 72.90% |
| 61 | (61+n)²-(2+3n) | 263 | 487 | 250 | 26.30% | 48.70% | 25.00% | 75.00% |
| 65 | (65+n)²-(2+3n) | 284 | 464 | 252 | 28.40% | 46.40% | 25.20% | 74.80% |
| 75 | (75+n)²-(2+3n) | 424 | 456 | 120 | 42.40% | 45.60% | 12.00% | 88.00% ★ |
| 77 | (77+n)²-(2+3n) | 421 | 469 | 110 | 42.10% | 46.90% | 11.00% | 89.00% ★ |
| 81 | (81+n)²-(2+3n) | 300 | 467 | 233 | 30.00% | 46.70% | 23.30% | 76.70% |
| 85 | (85+n)²-(2+3n) | 328 | 480 | 192 | 32.80% | 48.00% | 19.20% | 80.80% |
| 87 | (87+n)²-(2+3n) | 324 | 473 | 203 | 32.40% | 47.30% | 20.30% | 79.70% |
| 103 | (103+n)²-(2+3n) | 222 | 418 | 360 | 22.20% | 41.80% | 36.00% | 64.00% |
| 105 | (105+n)²-(2+3n) | 364 | 481 | 155 | 36.40% | 48.10% | 15.50% | 84.50% |
| 111 | (111+n)²-(2+3n) | 232 | 430 | 338 | 23.20% | 43.00% | 33.80% | 66.20% |
| 117 | (117+n)²-(2+3n) | 380 | 482 | 138 | 38.00% | 48.20% | 13.80% | 86.20% ★ |
| 119 | (119+n)²-(2+3n) | 349 | 455 | 196 | 34.90% | 45.50% | 19.60% | 80.40% |
| 121 | (121+n)²-(2+3n) | 367 | 473 | 160 | 36.70% | 47.30% | 16.00% | 84.00% |
| 127 | (127+n)²-(2+3n) | 389 | 495 | 116 | 38.90% | 49.50% | 11.60% | 88.40% ★ |
| 131 | (131+n)²-(2+3n) | 387 | 473 | 140 | 38.70% | 47.30% | 14.00% | 86.00% ★ |
| 145 | (145+n)²-(2+3n) | 340 | 469 | 191 | 34.00% | 46.90% | 19.10% | 80.90% |
| 175 | (175+n)²-(2+3n) | 246 | 482 | 272 | 24.60% | 48.20% | 27.20% | 72.80% |
| 185 | (185+n)²-(2+3n) | 360 | 466 | 174 | 36.00% | 46.60% | 17.40% | 82.60% |
| 187 | (187+n)²-(2+3n) | 314 | 479 | 207 | 31.40% | 47.90% | 20.70% | 79.30% |
| 197 | (197+n)²-(2+3n) | 385 | 491 | 124 | 38.50% | 49.10% | 12.40% | 87.60% ★ |
| 205 | (205+n)²-(2+3n) | 328 | 471 | 201 | 32.80% | 47.10% | 20.10% | 79.90% |
| 215 | (215+n)²-(2+3n) | 325 | 503 | 172 | 32.50% | 50.30% | 17.20% | 82.80% |
| 245 | (245+n)²-(2+3n) | 341 | 502 | 157 | 34.10% | 50.20% | 15.70% | 84.30% |
| 253 | (253+n)²-(2+3n) | 268 | 461 | 271 | 26.80% | 46.10% | 27.10% | 72.90% |
| 285 | (285+n)²-(2+3n) | 296 | 454 | 250 | 29.60% | 45.40% | 25.00% | 75.00% |
| 287 | (287+n)²-(2+3n) | 378 | 473 | 149 | 37.80% | 47.30% | 14.90% | 85.10% ★ |
| 295 | (295+n)²-(2+3n) | 396 | 464 | 140 | 39.60% | 46.40% | 14.00% | 86.00% ★ |
| 315 | (315+n)²-(2+3n) | 407 | 471 | 122 | 40.70% | 47.10% | 12.20% | 87.80% ★ |
| 317 | (317+n)²-(2+3n) | 288 | 477 | 235 | 28.80% | 47.70% | 23.50% | 76.50% |
| 327 | (327+n)²-(2+3n) | 340 | 489 | 171 | 34.00% | 48.90% | 17.10% | 82.90% |
| 351 | (351+n)²-(2+3n) | 285 | 482 | 233 | 28.50% | 48.20% | 23.30% | 76.70% |
| 355 | (355+n)²-(2+3n) | 274 | 467 | 259 | 27.40% | 46.70% | 25.90% | 74.10% |
| 357 | (357+n)²-(2+3n) | 317 | 466 | 217 | 31.70% | 46.60% | 21.70% | 78.30% |
| 367 | (367+n)²-(2+3n) | 307 | 455 | 238 | 30.70% | 45.50% | 23.80% | 76.20% |
| 407 | (407+n)²-(2+3n) | 337 | 481 | 182 | 33.70% | 48.10% | 18.20% | 81.80% |
| 427 | (427+n)²-(2+3n) | 387 | 482 | 131 | 38.70% | 48.20% | 13.10% | 86.90% ★ |
| 467 | (467+n)²-(2+3n) | 352 | 463 | 185 | 35.20% | 46.30% | 18.50% | 81.50% |
| 495 | (495+n)²-(2+3n) | 404 | 500 | 96 | 40.40% | 50.00% | 9.60% | 90.40% ★ |
| 497 | (497+n)²-(2+3n) | 353 | 484 | 163 | 35.30% | 48.40% | 16.30% | 83.70% |

### Diagonal Left Candidates (EVEN bases)

| Base | Formula | Primes | Semi* | Comp | %Prime | %Semi* | %Comp | %P+S |
|------|---------|--------|-------|------|--------|--------|-------|------|
| 2 | (2+n)²+(1+3n) | 199 | 388 | 413 | 19.90% | 38.80% | 41.30% | 58.70% |
| 4 | (4+n)²+(1+3n) | 239 | 427 | 334 | 23.90% | 42.70% | 33.40% | 66.60% |
| 6 | (6+n)²+(1+3n) | 260 | 462 | 278 | 26.00% | 46.20% | 27.80% | 72.20% |
| 8 | (8+n)²+(1+3n) | 202 | 420 | 378 | 20.20% | 42.00% | 37.80% | 62.20% |
| 14 | (14+n)²+(1+3n) | 360 | 470 | 170 | 36.00% | 47.00% | 17.00% | 83.00% |
| 16 | (16+n)²+(1+3n) | 278 | 454 | 268 | 27.80% | 45.40% | 26.80% | 73.20% |
| 24 | (24+n)²+(1+3n) | 414 | 484 | 102 | 41.40% | 48.40% | 10.20% | 89.80% ★ |
| 26 | (26+n)²+(1+3n) | 256 | 438 | 306 | 25.60% | 43.80% | 30.60% | 69.40% |
| 30 | (30+n)²+(1+3n) | 190 | 429 | 381 | 19.00% | 42.90% | 38.10% | 61.90% |
| 34 | (34+n)²+(1+3n) | 331 | 472 | 197 | 33.10% | 47.20% | 19.70% | 80.30% |
| **36** | **(36+n)²+(1+3n)** | **465** | **482** | **53** | **46.50%** | **48.20%** | **5.30%** | **94.70%** ★ |
| 46 | (46+n)²+(1+3n) | 272 | 466 | 262 | 27.20% | 46.60% | 26.20% | 73.80% |
| 50 | (50+n)²+(1+3n) | 325 | 438 | 237 | 32.50% | 43.80% | 23.70% | 76.30% |
| 52 | (52+n)²+(1+3n) | 235 | 441 | 324 | 23.50% | 44.10% | 32.40% | 67.60% |
| 56 | (56+n)²+(1+3n) | 432 | 487 | 81 | 43.20% | 48.70% | 8.10% | 91.90% ★ |
| 64 | (64+n)²+(1+3n) | 369 | 486 | 145 | 36.90% | 48.60% | 14.50% | 85.50% ★ |
| 66 | (66+n)²+(1+3n) | 308 | 477 | 215 | 30.80% | 47.70% | 21.50% | 78.50% |
| 80 | (80+n)²+(1+3n) | 293 | 450 | 257 | 29.30% | 45.00% | 25.70% | 74.30% |
| 84 | (84+n)²+(1+3n) | 310 | 451 | 239 | 31.00% | 45.10% | 23.90% | 76.10% |
| 94 | (94+n)²+(1+3n) | 470 | 476 | 54 | 47.00% | 47.60% | 5.40% | 94.60% ★ |
| 104 | (104+n)²+(1+3n) | 442 | 480 | 78 | 44.20% | 48.00% | 7.80% | 92.20% ★ |
| 116 | (116+n)²+(1+3n) | 288 | 467 | 245 | 28.80% | 46.70% | 24.50% | 75.50% |
| 124 | (124+n)²+(1+3n) | 303 | 485 | 212 | 30.30% | 48.50% | 21.20% | 78.80% |
| 134 | (134+n)²+(1+3n) | 326 | 471 | 203 | 32.60% | 47.10% | 20.30% | 79.70% |
| 136 | (136+n)²+(1+3n) | 288 | 484 | 228 | 28.80% | 48.40% | 22.80% | 77.20% |
| 140 | (140+n)²+(1+3n) | 339 | 487 | 174 | 33.90% | 48.70% | 17.40% | 82.60% |
| 146 | (146+n)²+(1+3n) | 390 | 480 | 130 | 39.00% | 48.00% | 13.00% | 87.00% ★ |
| 154 | (154+n)²+(1+3n) | 353 | 501 | 146 | 35.30% | 50.10% | 14.60% | 85.40% ★ |
| 156 | (156+n)²+(1+3n) | 364 | 481 | 155 | 36.40% | 48.10% | 15.50% | 84.50% |
| 184 | (184+n)²+(1+3n) | 252 | 430 | 318 | 25.20% | 43.00% | 31.80% | 68.20% |
| 204 | (204+n)²+(1+3n) | 384 | 474 | 142 | 38.40% | 47.40% | 14.20% | 85.80% ★ |
| 206 | (206+n)²+(1+3n) | 492 | 443 | 65 | 49.20% | 44.30% | 6.50% | 93.50% ★ |
| 214 | (214+n)²+(1+3n) | 284 | 465 | 251 | 28.40% | 46.50% | 25.10% | 74.90% |
| 224 | (224+n)²+(1+3n) | 387 | 477 | 136 | 38.70% | 47.70% | 13.60% | 86.40% ★ |
| 234 | (234+n)²+(1+3n) | 408 | 492 | 100 | 40.80% | 49.20% | 10.00% | 90.00% ★ |
| 254 | (254+n)²+(1+3n) | 409 | 465 | 126 | 40.90% | 46.50% | 12.60% | 87.40% ★ |
| 276 | (276+n)²+(1+3n) | 423 | 467 | 110 | 42.30% | 46.70% | 11.00% | 89.00% ★ |
| 294 | (294+n)²+(1+3n) | 464 | 464 | 72 | 46.40% | 46.40% | 7.20% | 92.80% ★ |
| 326 | (326+n)²+(1+3n) | 232 | 439 | 329 | 23.20% | 43.90% | 32.90% | 67.10% |
| 332 | (332+n)²+(1+3n) | 304 | 452 | 244 | 30.40% | 45.20% | 24.40% | 75.60% |
| 346 | (346+n)²+(1+3n) | 383 | 484 | 133 | 38.30% | 48.40% | 13.30% | 86.70% ★ |
| 354 | (354+n)²+(1+3n) | 352 | 469 | 179 | 35.20% | 46.90% | 17.90% | 82.10% |
| 356 | (356+n)²+(1+3n) | 332 | 477 | 191 | 33.20% | 47.70% | 19.10% | 80.90% |
| 374 | (374+n)²+(1+3n) | 316 | 480 | 204 | 31.60% | 48.00% | 20.40% | 79.60% |
| 388 | (388+n)²+(1+3n) | 262 | 449 | 289 | 26.20% | 44.90% | 28.90% | 71.10% |
| 414 | (414+n)²+(1+3n) | 385 | 486 | 129 | 38.50% | 48.60% | 12.90% | 87.10% ★ |
| 434 | (434+n)²+(1+3n) | 361 | 496 | 143 | 36.10% | 49.60% | 14.30% | 85.70% ★ |
| 444 | (444+n)²+(1+3n) | 334 | 472 | 194 | 33.40% | 47.20% | 19.40% | 80.60% |
| 456 | (456+n)²+(1+3n) | 297 | 464 | 239 | 29.70% | 46.40% | 23.90% | 76.10% |
| 490 | (490+n)²+(1+3n) | 354 | 456 | 190 | 35.40% | 45.60% | 19.00% | 81.00% |
| 496 | (496+n)²+(1+3n) | 322 | 494 | 184 | 32.20% | 49.40% | 18.40% | 81.60% |

---

## Stars of Prime

> *"Stars of Wonder, Stars of Prime,* <br>
> *Triangles at Christmas Time."* <br>

A fascinating pattern in the Prime Triangle: hexagonal arrangements where 6 composite tiles form the center and 6 prime/semiprime "points" surround them, creating a six-pointed star.

This analysis was inspired by my 2025 Holiday card, where I created an equilateral triangle Christmas tree of Prime and Composite triangles and discovered a pattern of green hexagon "ornaments" and occasional six-pointed Stars of David within. A mathematical pattern that works beautifully for both **Christmas** and **Hanukkah!**

| Pure Prime Star ⭐ | Pure Semiprime Star ✦ |
|:------------------:|:---------------------:|
| ![Prime Star](star_prime_281.png) | ![Semiprime Star](star_semiprime_1199.png) |
| P1=281: All 6 points prime | P1=1199: All 6 points semiprime* |

### Star Structure

A star is identified by its top point (P1). The 6 points are calculated as:

```
S = ceil(sqrt(P1))
P1 = top point
P2 = P1 + 2S - 2
P3 = P1 + 2S + 2
P4 = P1 + 4S
P5 = P1 + 4S + 4
P6 = P1 + 6S + 6
```

### Star Categories

| Category | Symbol | Description |
|----------|--------|-------------|
| **Pure Prime** | ⭐ | All 6 points are prime |
| **Pure Semiprime** | ✦ | All 6 points are semiprime* |
| **Mixed** | ◆ | Mix of primes and semiprimes (no composites) |
| **Partial** | ○ | Some points are composite |

### Finding Stars

```bash
python stars_of_prime.py 100                    # Search up to row 100
python stars_of_prime.py 500 --pure-only        # Only pure prime/semiprime stars
python stars_of_prime.py 500 --mixed            # Include mixed stars
python stars_of_prime.py 1000 -o stars.csv      # Export to CSV
python stars_of_prime.py 300 -q                 # Quiet mode (summary only)
```

### Known Pure Prime Stars ⭐

Only 4 Pure Prime stars exist up to row 310 (96,100 integers):

| P1 | Row | Pos | Points (all prime) |
|----|-----|-----|-------------------|
| **281** | 17 | 25 | 281, 313, 317, 349, 353, 389 |
| **27611** | 167 | 55 | 27611, 27943, 27947, 28279, 28283, 28619 |
| **38651** | 197 | 235 | 38651, 39043, 39047, 39439, 39443, 39839 |
| **89003** | 299 | 259 | 89003, 89599, 89603, 90199, 90203, 90803 |

Pure Semiprime stars (✦) are much more common, with 18 found in the same range.

---

## Project Structure

```
prime-triangle/
├── main.py                    # Triangle visualization CLI
├── quadratic_sequence.py      # Generate sequence terms
├── find_candidates.py         # Scan for good bases
├── stars_of_prime.py          # Find star patterns
├── prime_triangle/
│   ├── __init__.py           # Package exports
│   ├── model.py              # TriangleTile dataclass
│   ├── geometry.py           # Triangle geometry calculations
│   ├── visualization.py      # Bokeh interactive visualization
│   └── static_export.py      # Matplotlib static export
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

---

## Historical Note

The famous **Euler prime-generating polynomial** n² + n + 41 is closely related to the vertical right sequence with base 41. For n = 0 to 39, this polynomial produces 40 consecutive primes — one of the longest known prime-generating polynomial runs.

The diagonal right sequence with base 15 achieves an even higher prime+semiprime rate (97.4%) over 1000 terms, making it an excellent candidate for further number-theoretic study.

---

## License

MIT License
