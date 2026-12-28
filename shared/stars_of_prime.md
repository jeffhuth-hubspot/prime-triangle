# Stars of Prime

A **star of prime** is a hexagon of 6 composite tiles in the Prime Triangle, surrounded
by 6 points that are all prime. This document describes the geometry, the rules that
say where stars can occur, the model for how often they occur, and the scripts.

## 1. Geometry

Row `S` of the triangle holds the integers `(S-1)^2 + 1 ... S^2` (`2S-1` numbers).
Odd positions are **up-pointing** triangles and even positions are **down-pointing**.
A star is identified by its top point `P1`, at position `pos` in row `S`:

```
P1 = (S-1)^2 + pos            S = ceil(sqrt(P1))
```

The six center tiles are the six triangles that meet at one lattice vertex; the six
points are the triangles across the hexagon's six outer edges:

```
 row S      :            P1                       P1 = up-pointing
 row S+1    :      P2  [c1  c2  c3]  P3           c1 up, c2 down, c3 up
 row S+2    :      P4  [c4  c5  c6]  P5           c4 down, c5 up, c6 down
 row S+3    :            P6

 P2 = P1 + 2S - 2     P3 = P1 + 2S + 2     P4 = P1 + 4S
 P5 = P1 + 4S + 4     P6 = P1 + 6S + 6
```

Center tiles (hexagon positions 1-3 top, 4-6 bottom):

| 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| P1+2S-1 | P1+2S | P1+2S+1 | P1+4S+1 | P1+4S+2 | P1+4S+3 |

**Orientation rule.** These formulas describe a hexagon only when `P1` is an up-pointing
triangle, i.e. `pos` is **odd**. If `P1` is down-pointing the six center tiles read
down, up, down / up, down, up, which is not a hexagon around a vertex, so the formula
points are just six numbers and not a star (see the counter-example below).

Categories (`stars_of_prime.py`): **Pure Prime** (all 6 points prime), Pure Semiprime,
Mixed (primes and semiprimes, no composites), Partial. Everything below is about
**pure-prime** stars.

### Examples

Colors: red = prime, blue = semiprime that is 1 or 5 (mod 6), green = any other number. In
each star the six red points surround the six green hexagon tiles.

**Star 1** - P1 = 281, row 17, position 25. Points 281, 313, 317, 349, 353, 389.
Hexagon 314, 315, 316 / 350, 351, 352.

![Star 1: P1 = 281](images/star_01_281.png)

**Star 2** - P1 = 27611, row 167, position 55. Points 27611, 27943, 27947, 28279, 28283,
28619.

![Star 2: P1 = 27611](images/star_02_27611.svg)

**Not a star** - P1 = 98453, row 314, position 484. All six formula points are prime
(98453, 99079, 99083, 99709, 99713, 100343) and the center is composite, but P1 is on a
down-pointing triangle (even position), so the six center tiles do not form a hexagon
around a vertex. An earlier version of this project counted such numbers as a second
class of stars; they are excluded.

![Not a star: P1 = 98453](images/not_a_star_98453.svg)

Regenerate any picture with `python render_star.py <P1> -o images/<name>.svg`.

## 2. Where stars can occur (the rules)

**mod 6.** Points must be 1 or 5 (mod 6). With P1 on an up-pointing triangle this forces
`P1 = 5 (mod 6)` and `S = 5 (mod 6)`, `pos = 1 (mod 6)`: stars occur only in rows 11, 17,
23, 29, ... at positions 1, 7, 13, ...

**The hexagon is forced composite.** `2S = 4` and `4S = 2 (mod 6)`, so the six center
tiles are always `2, 3, 4, 2, 3, 4 (mod 6)`: positions 1, 3, 4, 6 are even and positions
2, 5 are multiples of 3. No separate condition is needed.

**mod 5.** Avoiding 5 in all six points leaves 5 of 25 residue pairs `(S, P1) mod 5`, and
each pair puts a factor 5 on exactly **one top and one bottom** center tile:
(1,4), (2,5), (3,6), (1,5), (2,4), each about 20%.

**mod 7, 11, 13** work the same way (17, 65, 101 admissible classes) and decide where 7, 11,
13 land in the hexagon. A prime q >= 5 divides at most one tile per row (three consecutive
numbers), so each such prime appears at most once in the top half and once in the bottom.

**Candidate series.** Combining 2, 3, 5 with the odd-position rule gives exactly 5 classes
of (S mod 30, pos mod 30):

| S mod 30 | pos mod 30 |
|---|---|
| 11 | 19 |
| 17 | 25 |
| 29 | 7, 13, 19 |

so the candidates in row S are `pos = r + 30k` (1 <= pos <= 2S-1), `P1 = (S-1)^2 + pos`.
Adding 7, 11, 13 gives modulus 30030 and keeps about 1 in 1600 of all (row, pos) pairs.

## 3. How often stars occur (the model)

After the sieve, each of the six points is prime with probability about `3.75 / ln x`
(`3.75 = 1 / (1/2 * 2/3 * 4/5)`). Primes q >= 7 contribute a joint-admissibility
constant `G` (about 0.737):

```
P(candidate at P1 ~ x is a star)  ~  G * (3.75 / ln x)^6
E(row S)  =  |R(S mod 30)| * (2S-1)/30 * G * (3.75 / ln(S^2 + 3S))^6
P(row S has a star)  ~  1 - exp(-E(S))
n-th star: the row where the running sum of E(S) reaches n - 1/2
```

This is a Hardy-Littlewood-style heuristic, not a proof: it treats the six points as
independent random primes after the sieve.

**Tested** against the 33,251 stars in rows 1 to 1,000,000 (`validate_model.py`):

| test | result |
|---|---|
| total count | 33,251 observed vs 33,155 expected (z = +0.53) |
| the 5 mod-30 classes equally likely | chi2 5.2 on 4 df |
| mod 7 / mod 13 classes equally likely | chi2 18.9 on 16 df / 96.7 on 100 df |
| mod 11 classes equally likely | chi2 94.5 on 64 df (z = +2.7), see below |
| factor 5 on one top + one bottom tile | each of the 5 pairs 19.7% to 20.4% (predicted 20%) |
| n-th star, predicted vs actual row | +8.0% (n=100), +4.9% (500), +1.2% (1000), +0.6% (10000) |

**Open item:** the mod 11 result is the one test that looks off. It sits almost entirely in
rows above 300,000 (chi2 about 102 on 64 df) and not below 500,000 (about 53). It was found
by splitting the data after the fact, so it is a flag and not a finding. The fast search was
cross-checked against the independent sieve in rows 300,000 to 303,500 (102 stars, identical),
so it does not look like a search error.

## 4. Scripts and logic flow

| File | Role |
|---|---|
| `stars_of_prime.py` | Original finder and CLI. Row search over rows 6k+5 (`rows`), exhaustive scan over odd positions (`--all`), and the sieve mode `--first N` that writes `output.txt`. Also holds the segmented-sieve cross-check. |
| `star_search.py` | Fast candidate-based search (sieve 2,3,5,7,11,13, odd positions, vectorised primality test). Rows 1 to 1,000,000 only. |
| `star_formula.py` | The model: candidate table, `G`, per-row expectation, n-th star prediction. `python star_formula.py 500` compares it with the first 500 stars. |
| `validate_model.py` | Statistical tests of the model against a star list from `star_search.py`. |
| `render_star.py` | Draws the neighborhood of a star as an SVG (the pictures above). |

```
              rules (section 2)                       model (section 3)
  mod 2,3,5,7,11,13 residue classes  ---->  candidate series  ---->  star_formula.py
  + P1 on an up-pointing triangle                  |                       |
          |                                        v                       |
          |                              star_search.py  (fast)           |
          |                                        |                       |
  stars_of_prime.py --first N  (sieve cross-check, writes output.txt)     |
          |                                        |                       |
          +------------------> star list <---------+                       |
                                    |                                      |
                                    +----------> validate_model.py <-------+
```

`star_search.py` and the sieve in `stars_of_prime.py` are independent implementations. They
return identical star lists for rows 1 to 10,000 and for rows 300,000 to 303,500.

### Commands

```bash
python stars_of_prime.py 320                  # row search (rows 6k+5), summary + stars
python stars_of_prime.py 320 --all            # every odd position (slow)
python stars_of_prime.py --first 500          # first 500 pure-prime stars -> output.txt
python stars_of_prime.py --first 500 --residues   # plus residue-class analysis
python star_search.py 300000 -o stars.npy     # all stars in rows 1..300000 (~20 s)
python star_formula.py 500                    # model vs first 500 stars
python validate_model.py stars.npy 300000     # statistical tests
python render_star.py 27611 -o images/star_02_27611.svg   # draw a star
```

## 5. `output.txt` columns

Tab-separated, one star per line, written by `--first N` (the file starts with a comment
block describing the columns).

| column | meaning |
|---|---|
| n | star number, in order of P1 |
| P1 | top point (prime) |
| row | row of P1 (S) |
| pos | 1-indexed position of P1 in its row (always odd) |
| class | (row mod 6, pos mod 6), always (5,1) |
| points | the 6 prime points |
| center | the 6 hexagon tiles as `[value,[distinct prime factors]]`, top row left to right then bottom row |
| pos5 | hexagon positions (1-6) whose tile has factor 5 |
| pos7 | hexagon positions whose tile has factor 7 (`[]` = none) |

The first four stars are P1 = 281, 27611, 38651, 89003; the 500th is P1 = 3,165,872,981
(row 56,267).

## 6. Known limits

- `star_search.py` stops at row 1,000,000 (its primality test needs numbers below 2^40).
- The model predicts counts, not which candidates are stars.
- Only pure-prime stars are covered by the model and `--first`; semiprime and mixed
  stars are only found by the row search / `--all`.
