import math
from dataclasses import dataclass
from functools import lru_cache
from typing import List, Tuple

from sympy import isprime, factorint


@lru_cache(maxsize=10000)
def _is_prime(n: int) -> bool:
    return isprime(n)


@lru_cache(maxsize=10000)
def _count_prime_factors_with_multiplicity(n: int) -> int:
    if n <= 1:
        return 0
    factors = factorint(n)
    return sum(factors.values())


@lru_cache(maxsize=10000)
def _get_prime_factors(n: int) -> Tuple[Tuple[int, int], ...]:
    if n <= 1:
        return tuple()
    return tuple(factorint(n).items())


def get_row_and_position(n: int) -> Tuple[int, int]:
    row = math.ceil(math.sqrt(n))
    if row == 0:
        row = 1
    start_of_row = (row - 1) ** 2 + 1
    position = n - start_of_row + 1
    return row, position


@dataclass
class TriangleTile:
    n: int
    row: int
    position: int
    is_prime: bool
    is_composite: bool
    is_semiprime_2: bool
    is_square: bool
    mod_6: int
    prime_factors: Tuple[Tuple[int, int], ...]

    @property
    def points_up(self) -> bool:
        return self.position % 2 == 1

    @property
    def gap(self) -> int:
        """Distance to next perfect square (end of row). Used for Fermat factorization."""
        return self.row**2 - self.n

    @property
    def is_semiprime_mod_6_1_or_5(self) -> bool:
        return self.is_semiprime_2 and self.mod_6 in (1, 5)

    @property
    def color(self) -> str:
        if self.is_square:
            return "#FFD700"  # Gold/Yellow
        elif self.is_prime:
            return "#DC143C"  # Crimson Red
        elif self.is_semiprime_mod_6_1_or_5:
            return "#87CEEB"  # Light Blue (Sky Blue)
        elif self.is_composite:
            return "#228B22"  # Forest Green
        else:
            return "#CCCCCC"  # Gray (for n=1)

    @property
    def color_category(self) -> str:
        if self.is_square:
            return "square"
        elif self.is_prime:
            return "prime"
        elif self.is_semiprime_mod_6_1_or_5:
            return "semiprime_special"
        elif self.is_composite:
            return "composite"
        else:
            return "other"

    @property
    def factors_str(self) -> str:
        if not self.prime_factors:
            return "1"
        parts = []
        for prime, exp in self.prime_factors:
            if exp == 1:
                parts.append(str(prime))
            else:
                parts.append(f"{prime}^{exp}")
        return " × ".join(parts)

    def to_hover_dict(self) -> dict:
        return {
            "n": self.n,
            "row": self.row,
            "position": self.position,
            "gap": self.gap,
            "is_prime": "Yes" if self.is_prime else "No",
            "is_composite": "Yes" if self.is_composite else "No",
            "is_semiprime_2": "Yes" if self.is_semiprime_2 else "No",
            "is_square": "Yes" if self.is_square else "No",
            "mod_6": self.mod_6,
            "factors": self.factors_str,
            "color": self.color,
        }


def create_triangle_tile(n: int) -> TriangleTile:
    row, position = get_row_and_position(n)
    is_prime = _is_prime(n) if n > 1 else False
    is_composite = n > 1 and not is_prime
    num_prime_factors = _count_prime_factors_with_multiplicity(n)
    is_semiprime_2 = num_prime_factors == 2
    is_square = int(math.sqrt(n)) ** 2 == n
    mod_6 = n % 6
    prime_factors = _get_prime_factors(n)

    return TriangleTile(
        n=n,
        row=row,
        position=position,
        is_prime=is_prime,
        is_composite=is_composite,
        is_semiprime_2=is_semiprime_2,
        is_square=is_square,
        mod_6=mod_6,
        prime_factors=prime_factors,
    )


def generate_triangle_tiles(num_rows: int) -> List[TriangleTile]:
    max_n = num_rows**2
    return [create_triangle_tile(n) for n in range(1, max_n + 1)]
