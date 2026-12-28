#!/usr/bin/env python3
"""
Fast pure-prime star search using extra sieving (primes 2,3,5,7,11,13).

Instead of sieving every integer, this walks the candidate series row by row:
only positions whose six points all avoid 2,3,5,7,11,13 are generated
(about 1 in 1600 of all (row, position) pairs, odd positions only), then tested for primality with a
vectorised base-2 strong-probable-prime test and confirmed with sympy.

    P1 = (S-1)^2 + pos,   pos = r + M*k,   r in TABLE[S mod M],   M = 30030

Usage:
    python star_search.py 300000            # all stars with P1 in rows 1..300000
    python star_search.py 300000 -o stars.npy
Row limit is 1,000,000 (the vectorised test needs numbers < 2^40).
"""

import argparse
import math
import time
from typing import Dict, List, Tuple

import numpy as np
from sympy import isprime

SIEVE_PRIMES = (2, 3, 5, 7, 11, 13)
M = math.prod(SIEVE_PRIMES)  # 30030
MAX_ROW = 1_000_000
BATCH = 4_000_000


def _points(p1: int, s: int) -> List[int]:
    return [p1, p1 + 2 * s - 2, p1 + 2 * s + 2, p1 + 4 * s, p1 + 4 * s + 4, p1 + 6 * s + 6]


def build_table() -> Dict[int, np.ndarray]:
    """{S mod M: array of pos residues mod M} with no point divisible by a sieve prime."""
    allowed = {}
    for q in SIEVE_PRIMES:
        a = np.zeros((q, q), dtype=bool)
        for s in range(q):
            for pos in range(q):
                a[s, pos] = all(v % q for v in _points((s - 1) ** 2 + pos, s))
        allowed[q] = a
    table: Dict[int, np.ndarray] = {}
    for s in range(M):
        if not all(allowed[q][s % q].any() for q in SIEVE_PRIMES):
            continue
        mask = np.arange(M) % 2 == 1  # P1 must be an up-pointing triangle (odd position)
        for q in SIEVE_PRIMES:
            mask &= np.tile(allowed[q][s % q], M // q)
        table[s] = np.nonzero(mask)[0].astype(np.int64)
    return table


def _mulmod(a: np.ndarray, b: np.ndarray, n: np.ndarray) -> np.ndarray:
    """a*b mod n for uint64 arrays with n < 2^40 (no overflow)."""
    r = (a * (b >> np.uint64(20))) % n
    r = (r << np.uint64(20)) % n
    return (r + a * (b & np.uint64(0xFFFFF))) % n


def sprp2(n: np.ndarray) -> np.ndarray:
    """Vectorised strong probable prime test, base 2, for odd n > 2, n < 2^40."""
    n = n.astype(np.uint64)
    d = n - np.uint64(1)
    s = np.zeros(len(n), dtype=np.int64)
    for _ in range(40):
        even = (d & np.uint64(1)) == 0
        if not even.any():
            break
        d = np.where(even, d >> np.uint64(1), d)
        s += even
    x = np.ones(len(n), dtype=np.uint64)
    for bit in range(39, -1, -1):
        x = _mulmod(x, x, n)
        x = np.where((d >> np.uint64(bit)) & np.uint64(1) == 1, (x * np.uint64(2)) % n, x)
    nm1 = n - np.uint64(1)
    ok = (x == 1) | (x == nm1)
    for i in range(1, int(s.max()) if len(s) else 0):
        x = _mulmod(x, x, n)
        ok |= (x == nm1) & (i < s)
    return ok


def _test_batch(p1: np.ndarray, s: np.ndarray) -> List[Tuple[int, int, int]]:
    for a, b in ((0, 0), (2, -2), (2, 2), (4, 0), (4, 4), (6, 6)):  # offset = a*S + b
        if len(p1) == 0:
            break
        keep = sprp2(p1 + a * s + b)
        p1, s = p1[keep], s[keep]
    out = []
    for a, b in zip(p1.tolist(), s.tolist()):
        if all(isprime(v) for v in _points(a, b)):
            out.append((a, b, a - (b - 1) ** 2))
    return out


def search_rows(max_row: int, min_row: int = 1, verbose: bool = False):
    """All pure-prime stars with top point in rows min_row..max_row, sorted by P1."""
    if max_row > MAX_ROW:
        raise ValueError(f"max_row must be <= {MAX_ROW}")
    table = build_table()
    found: List[Tuple[int, int, int]] = []
    buf_p, buf_s, n_buf, n_cand = [], [], 0, 0
    t0 = time.time()

    def flush():
        nonlocal buf_p, buf_s, n_buf
        if buf_p:
            found.extend(_test_batch(np.concatenate(buf_p), np.concatenate(buf_s)))
        buf_p, buf_s, n_buf = [], [], 0

    for s in range(min_row, max_row + 1):
        rs = table.get(s % M)
        if rs is None:
            continue
        k = np.arange((2 * s - 1) // M + 1, dtype=np.int64)
        pos = (rs[:, None] + M * k[None, :]).ravel()
        pos = pos[(pos >= 1) & (pos <= 2 * s - 1)]
        if len(pos) == 0:
            continue
        buf_p.append((s - 1) ** 2 + pos)
        buf_s.append(np.full(len(pos), s, dtype=np.int64))
        n_buf += len(pos)
        n_cand += len(pos)
        if n_buf >= BATCH:
            flush()
            if verbose:
                print(f"  row {s:>8}: {n_cand:>12,} candidates, {len(found)} stars, {time.time()-t0:.0f}s", flush=True)
    flush()
    found = [f for f in found if f[0] > 13]  # sieve primes themselves are never top points here
    found.sort()
    return found, n_cand


def main() -> None:
    ap = argparse.ArgumentParser(description="Fast pure-prime star search (rows 1..max_row)")
    ap.add_argument("max_row", type=int)
    ap.add_argument("-o", "--output", type=str, help="save (p1,row,pos) array as .npy")
    args = ap.parse_args()
    stars, n_cand = search_rows(args.max_row, verbose=True)
    print(f"{len(stars)} stars, {n_cand:,} candidates tested; last star {stars[-1] if stars else None}")
    if args.output:
        np.save(args.output, np.array(stars, dtype=np.int64))
        print(f"saved to {args.output}")


if __name__ == "__main__":
    main()
