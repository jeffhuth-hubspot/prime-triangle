#!/usr/bin/env python3
"""
Formulas for Stars of Prime (pure-prime stars): where candidates are, how likely
each candidate is to be a star, and where the n-th star should be.

Model
-----
A star is fixed by (row S, position pos), with P1 = (S-1)^2 + pos and points
    P1, P1+2S-2, P1+2S+2, P1+4S, P1+4S+4, P1+6S+6.

1. CANDIDATES (series formula).  Requiring no point to be divisible by 2, 3 or 5
   (and P1 on an up-pointing triangle, i.e. an odd position) leaves exactly 5 residue
   classes of (S mod 30, pos mod 30). So for a row S:

       candidate positions:  pos = r + 30k,   r in R(S mod 30),   1 <= pos <= 2S-1
       candidate P1:         P1  = (S-1)^2 + r + 30k

   with R = {11:[19], 17:[25], 29:[7,13,19]}
   and R empty for every other S mod 30 (so S = 5 mod 6 is necessary).
   Candidates per row ~ |R| (2S-1)/30; up to row N about N^2/180 in total.

2. PROBABILITY a candidate is a star.  Each of the six points has passed the
   mod 2,3,5 sieve, so it is prime with probability (1/(1/2*2/3*4/5))/ln x =
   3.75/ln x.  Higher primes q >= 7 correct for joint admissibility, giving
   a constant G (Hardy-Littlewood singular-series style):

       P(star | candidate at P1 ~ x) ~ G * (3.75 / ln x)^6

3. PER-ROW expectation for row S (x ~ S^2):

       E(S) = |R(S mod 30)| * (2S-1)/30 * G * (3.75 / ln(S^2 + 3S))^6
       P(row S has a star) ~ 1 - exp(-E(S))

4. STAR NUMBER.  Number of stars with P1 <= X:

       N(X) ~ C * integral_3^X dt / ln(t)^6,    C = (3.75^6 / 180) * G

   For small X the integral over-counts (1/ln^6 is huge near 3), so the n-th star is
   predicted instead by summing E(S) row by row until it reaches n - 1/2.  For large
   n the two agree: P1_n ~ n ln^6(P1_n) / C.

Usage:
    python star_formula.py            # validate against the first 500 stars
    python star_formula.py 200        # validate against the first 200 stars
"""

import math
import sys
from collections import Counter
from typing import Dict, List

import numpy as np
from sympy import primerange

PRIMES_FOR_G = list(primerange(7, 600))


def points(p1: int, s: int) -> List[int]:
    return [p1, p1 + 2 * s - 2, p1 + 2 * s + 2, p1 + 4 * s, p1 + 4 * s + 4, p1 + 6 * s + 6]


def admissible_residues(modulus: int = 30) -> Dict[int, List[int]]:
    """{S mod m: [pos mod m, ...]}: odd positions, no point divisible by 2, 3 or 5."""
    table: Dict[int, List[int]] = {}
    for s in range(modulus):
        for pos in range(modulus):
            p1 = (s - 1) ** 2 + pos
            if pos % 2 == 1 and all(v % q for v in points(p1, s) for q in (2, 3, 5)):
                table.setdefault(s, []).append(pos)
    return table


R30 = admissible_residues(30)


def _admissible_count(q: int) -> int:
    return sum(
        1
        for s in range(q)
        for pos in range(q)
        if all(v % q for v in points((s - 1) ** 2 + pos, s))
    )


def singular_constant_beyond_5() -> float:
    """G = prod_{q>=7} (fraction of (S,pos) mod q admissible) / (1-1/q)^6."""
    g = 1.0
    for q in PRIMES_FOR_G:
        g *= (_admissible_count(q) / q**2) / (1 - 1 / q) ** 6
    return g


G = singular_constant_beyond_5()
C = (3.75**6 / 180) * G


def candidates_in_row(s: int) -> List[int]:
    """All candidate P1 values in row s (series formula)."""
    out = []
    for r in R30.get(s % 30, []):
        first = r if r >= 1 else r + 30
        out.extend((s - 1) ** 2 + pos for pos in range(first, 2 * s, 30))
    return out


def candidate_probability(x: float) -> float:
    """P(star | candidate with top point near x)."""
    return G * (3.75 / math.log(x)) ** 6


def expected_in_row(s: int) -> float:
    k = len(R30.get(s % 30, []))
    return k * (2 * s - 1) / 30 * candidate_probability(s * s + 3 * s)


def expected_up_to_p1(x_max: float) -> float:
    """N(X) ~ C * integral dt / ln^6 t."""
    xs = np.geomspace(3, x_max, 400001)
    return C * float(np.trapezoid(1 / np.log(xs) ** 6, xs))


def expected_cumulative(max_row: int = 1_000_000) -> np.ndarray:
    """Cumulative expected number of stars through row s (index s), s <= max_row."""
    s = np.arange(max_row + 1, dtype=np.float64)
    k = np.zeros(max_row + 1)
    for c, rs in R30.items():
        k[c::30] = len(rs)
    k[0] = 0
    x = s * s + 3 * s
    x[x < 3] = 3
    e = k * (2 * s - 1) / 30 * G * (3.75 / np.log(x)) ** 6
    e[0] = 0
    return np.cumsum(e)


_CUM = expected_cumulative()


def predict_nth_row(n: int) -> int:
    """Row where the cumulative expected star count first reaches n - 0.5."""
    if n - 0.5 > _CUM[-1]:
        raise ValueError(f"n={n} is beyond row {len(_CUM) - 1} (about {_CUM[-1]:.0f} stars)")
    return int(np.searchsorted(_CUM, n - 0.5))


def predict_nth_p1(n: int) -> float:
    """Predicted P1 of the n-th star: the middle of the predicted row's span."""
    s = predict_nth_row(n)
    return (s - 1) ** 2 + s


def main() -> None:
    from stars_of_prime import first_pure_prime_stars

    n_stars = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    stars = first_pure_prime_stars(n_stars)
    last_row = stars[-1][1] - 1  # rows fully covered by the search
    stars = [s for s in stars if s[1] <= last_row]

    print(f"G (primes >= 7) = {G:.4f}    C = {C:.3f}")
    print(f"Admissible (S mod 30 -> pos mod 30): {R30}")
    print(f"Candidates per row ~ |R|(2S-1)/30; up to row N ~ N^2/180 total\n")

    # --- candidate count sanity check ---------------------------------------
    actual_cands = sum(len(candidates_in_row(s)) for s in range(1, last_row + 1))
    print(f"Candidates in rows 1..{last_row}: {actual_cands:,}  (N^2/180 = {last_row**2/180:,.0f})")
    print(f"Stars in those rows: {len(stars)}  -> {len(stars)/actual_cands:.2e} per candidate\n")

    # --- per-class: expected vs observed ------------------------------------
    exp_by_class: Counter = Counter()
    for s in range(1, last_row + 1):
        if s % 30 in R30:
            exp_by_class[s % 30] += expected_in_row(s)
    obs_by_class = Counter(s[1] % 30 for s in stars)
    print("Per row-class (S mod 30): rows have |R| candidate residues each")
    print(f"{'S mod 30':>9} {'|R|':>4} {'expected':>9} {'observed':>9}")
    for c in sorted(R30):
        print(f"{c:>9} {len(R30[c]):>4} {exp_by_class[c]:>9.1f} {obs_by_class[c]:>9}")
    print(f"{'total':>9} {'':>4} {sum(exp_by_class.values()):>9.1f} {len(stars):>9}\n")

    # --- per residue class (S mod 30, pos mod 30) ----------------------------
    obs_pairs = Counter((s[1] % 30, s[2] % 30) for s in stars)
    print("Per (S mod 30, pos mod 30) class - all should be about equally likely:")
    print("  " + ", ".join(f"{k}:{obs_pairs[k]}" for k in sorted(obs_pairs)) + "\n")

    # --- nth star prediction -------------------------------------------------
    all_stars = first_pure_prime_stars(n_stars)
    print(f"{'n':>5} {'actual P1':>14} {'actual row':>11} {'pred row':>9} {'ratio':>6}")
    for n in sorted({1, 5, 10, 25, 50, 100, 200, 300, 400, 500} & set(range(1, n_stars + 1))):
        actual = all_stars[n - 1][0]
        prow = predict_nth_row(n)
        print(f"{n:>5} {actual:>14,} {all_stars[n-1][1]:>11} {prow:>9} {prow/all_stars[n-1][1]:>6.2f}")

    # --- row-level probability by size ---------------------------------------
    print("\nP(row has a star) by row size (class-average), predicted vs observed:")
    star_rows = Counter(s[1] for s in stars)
    print(f"{'rows':>14} {'#rows':>7} {'pred P(row)':>12} {'obs rows w/ star':>17} {'obs frac':>9}")
    edges = [1, 1000, 3000, 8000, 15000, 25000, last_row + 1]
    for a, b in zip(edges, edges[1:]):
        rows = [s for s in range(a, b) if s % 30 in R30]
        pred = sum(1 - math.exp(-expected_in_row(s)) for s in rows)
        obs = sum(1 for s in rows if star_rows[s] > 0)
        print(f"{a:>6}-{b-1:<7} {len(rows):>7} {pred/len(rows):>12.4f} {obs:>17} {obs/len(rows):>9.4f}")


if __name__ == "__main__":
    main()
