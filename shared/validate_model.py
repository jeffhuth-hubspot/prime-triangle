#!/usr/bin/env python3
"""
Test the star-density model (star_formula.py) against a large star list from
star_search.py.

    python star_search.py 300000 -o stars_300k.npy
    python validate_model.py stars_300k.npy 300000

Tests:
  1. total count vs the row-by-row expectation (z-score)
  2. count per row-range
  3. the (S mod 30, pos mod 30) classes equally likely
  4. mod 7 / 11 / 13 classes equally likely (chi-square)
  5. which hexagon positions hold 5, 7, 11, 13 (predicted vs observed patterns)
  6. n-th star: predicted vs actual row
"""

import math
import sys
from collections import Counter

import numpy as np

import star_formula as sf


def chi_square(observed: Counter, classes, expected_each: float):
    chi2 = sum((observed[c] - expected_each) ** 2 / expected_each for c in classes)
    df = len(classes) - 1
    return chi2, df, (chi2 - df) / math.sqrt(2 * df)


def hexagon(p1: int, s: int):
    return [p1 + 2 * s - 1, p1 + 2 * s, p1 + 2 * s + 1, p1 + 4 * s + 1, p1 + 4 * s + 2, p1 + 4 * s + 3]


def main() -> None:
    path = sys.argv[1]
    max_row = int(sys.argv[2])
    arr = np.load(path)
    stars = [(int(a), int(b), int(c)) for a, b, c in arr]
    stars = [s for s in stars if s[1] <= max_row]
    n = len(stars)
    print(f"{n} stars in rows 1..{max_row}\n")

    # 1/2. totals and row ranges ----------------------------------------------
    cum = sf.expected_cumulative(max_row)
    exp_total = cum[max_row]
    print(f"1. Total: expected {exp_total:.0f}, observed {n}, z = {(n - exp_total) / math.sqrt(exp_total):+.2f}")
    print("\n2. By row range (expected is the model's row-by-row sum):")
    print(f"   {'rows':>16} {'expected':>9} {'observed':>9} {'z':>6}")
    edges = [0, 1000, 5000, 20000, 50000, 100000, 200000, max_row]
    row_counts = Counter(s[1] for s in stars)
    for a, b in zip(edges, edges[1:]):
        e = cum[b] - cum[a]
        o = sum(v for r, v in row_counts.items() if a < r <= b)
        print(f"   {a + 1:>7}-{b:<8} {e:>9.1f} {o:>9} {(o - e) / math.sqrt(e):>+6.2f}")

    # 3. the 10 mod-30 classes ------------------------------------------------
    pair30 = Counter((s[1] % 30, s[2] % 30) for s in stars)
    classes30 = [(s, r) for s, rs in sf.R30.items() for r in rs]
    chi2, df, z = chi_square(pair30, classes30, n / len(classes30))
    print(f"\n3. {len(classes30)} classes (S mod 30, pos mod 30), expect {n / len(classes30):.0f} each: chi2={chi2:.1f}, df={df}, z={z:+.2f}")
    print("   " + ", ".join(f"{c}:{pair30[c]}" for c in classes30))

    # 4. residues mod 7, 11, 13 -------------------------------------------------
    print("\n4. (S mod q, P1 mod q) classes equally likely?")
    for q in (7, 11, 13):
        adm = [
            (s, x)
            for s in range(q)
            for x in range(q)
            if all(v % q for v in sf.points(x, s))
        ]
        obs = Counter((s[1] % q, s[0] % q) for s in stars)
        chi2, df, z = chi_square(obs, adm, n / len(adm))
        print(f"   q={q:>2}: {len(adm):>3} classes, chi2={chi2:7.1f}, df={df:>3}, z={z:+.2f}")

    # 5. where do 5, 7, 11, 13 sit in the hexagon? ------------------------------
    print("\n5. Hexagon: stars with NO factor q anywhere in the 6 center tiles")
    for q in (5, 7, 11, 13):
        adm = [
            (s, x)
            for s in range(q)
            for x in range(q)
            if all(v % q for v in sf.points(x, s))
        ]
        none = sum(1 for s, x in adm if all(c % q for c in hexagon(x, s)))
        pr = none / len(adm)
        obs = sum(1 for p, s, _ in stars if all(c % q for c in hexagon(p, s)))
        sd = math.sqrt(n * pr * (1 - pr)) or 1
        print(f"   q={q:>2}: predicted {n * pr:8.0f} ({pr:.3f}), observed {obs:6}, z={(obs - n * pr) / sd:+.2f}")

    print("\n   Positions (1-3 top, 4-6 bottom) holding a factor 5 - predicted 20% each pair:")
    pat5 = Counter()
    for p, s, _ in stars:
        pat5[tuple(i + 1 for i, c in enumerate(hexagon(p, s)) if c % 5 == 0)] += 1
    for k, v in sorted(pat5.items(), key=lambda x: -x[1]):
        print(f"     {k}: {v:>6}  {v / n:6.1%}   z={(v - n / 5) / math.sqrt(n * 0.2 * 0.8):+.2f}")

    print("\n   Positions holding a factor 7 - predicted share from mod 7 classes:")
    adm7 = [
        (s, x)
        for s in range(7)
        for x in range(7)
        if all(v % 7 for v in sf.points(x, s))
    ]
    pred7 = Counter(tuple(i + 1 for i, c in enumerate(hexagon(x, s)) if c % 7 == 0) for s, x in adm7)
    obs7 = Counter(tuple(i + 1 for i, c in enumerate(hexagon(p, s)) if c % 7 == 0) for p, s, _ in stars)
    print(f"     {'positions':>10} {'predicted':>10} {'observed':>9} {'z':>6}")
    for k in sorted(set(pred7) | set(obs7), key=lambda k: (-pred7[k], k)):
        pr = pred7[k] / len(adm7)
        e = n * pr
        sd = math.sqrt(n * pr * (1 - pr)) or 1
        print(f"     {str(k):>10} {e:>10.0f} {obs7[k]:>9} {(obs7[k] - e) / sd:>+6.2f}")

    # 6. n-th star ---------------------------------------------------------------
    print(f"\n6. n-th star: actual row vs predicted row")
    cum_full = sf.expected_cumulative(max_row)
    print(f"   {'n':>6} {'actual row':>11} {'pred row':>9} {'error':>7}")
    for k in (100, 500, 1000, 2000, 4000, 6000, 8000, 10000):
        if k > n:
            break
        pred = int(np.searchsorted(cum_full, k - 0.5))
        act = stars[k - 1][1]
        print(f"   {k:>6} {act:>11} {pred:>9} {(pred - act) / act:>+7.1%}")


if __name__ == "__main__":
    main()
