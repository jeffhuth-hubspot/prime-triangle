import math
from typing import List, Tuple

from .model import TriangleTile


def calculate_triangle_vertices(
    center_x: float, center_y: float, size: float, points_up: bool = True
) -> List[Tuple[float, float]]:
    h = size * math.sqrt(3) / 2

    if points_up:
        return [
            (center_x, center_y + h * 2 / 3),
            (center_x - size / 2, center_y - h * 1 / 3),
            (center_x + size / 2, center_y - h * 1 / 3),
        ]
    else:
        return [
            (center_x, center_y - h * 2 / 3),
            (center_x - size / 2, center_y + h * 1 / 3),
            (center_x + size / 2, center_y + h * 1 / 3),
        ]


def get_triangle_center(
    row: int, position: int, triangle_size: float, total_rows: int
) -> Tuple[float, float]:
    h = triangle_size * math.sqrt(3) / 2

    row_offset_x = -(row - 1) * triangle_size / 2

    points_up = position % 2 == 1

    col_index = (position - 1) // 2

    if points_up:
        center_x = row_offset_x + col_index * triangle_size + triangle_size / 2
        if position > 1:
            center_x = row_offset_x + (position - 1) * triangle_size / 2
    else:
        center_x = row_offset_x + (position - 1) * triangle_size / 2

    center_x = row_offset_x + (position - 1) * triangle_size / 2

    center_y = (total_rows - row) * h

    if not points_up:
        center_y = center_y

    return center_x, center_y


def calculate_font_size(
    row: int, n: int, base_size: float, total_rows: int, triangle_size: float = 50.0
) -> float:
    row_square = row * row
    row_digits = len(str(row_square))

    usable_width = triangle_size * 0.7

    char_width_ratio = 0.65
    font_size = usable_width / (row_digits * char_width_ratio)

    font_size = min(font_size, triangle_size * 0.35)

    return font_size


def get_all_triangle_geometries(
    tiles: List[TriangleTile], triangle_size: float = 50.0, base_font_size: float = 12.0
) -> List[dict]:
    if not tiles:
        return []

    total_rows = max(t.row for t in tiles)
    h = triangle_size * math.sqrt(3) / 2

    geometries = []
    for tile in tiles:
        row = tile.row
        position = tile.position
        points_up = tile.points_up

        row_left_x = -(row - 1) * triangle_size / 2

        base_x = row_left_x + (position - 1) * triangle_size / 2

        base_y = (total_rows - row) * h

        if points_up:
            center_x = base_x
            center_y = base_y + h / 3
            vertices = [
                (center_x - triangle_size / 2, base_y),
                (center_x + triangle_size / 2, base_y),
                (center_x, base_y + h),
            ]
        else:
            center_x = base_x
            center_y = base_y + 2 * h / 3
            vertices = [
                (center_x - triangle_size / 2, base_y + h),
                (center_x + triangle_size / 2, base_y + h),
                (center_x, base_y),
            ]

        font_size = calculate_font_size(
            row, tile.n, base_font_size, total_rows, triangle_size
        )

        xs = [v[0] for v in vertices]
        ys = [v[1] for v in vertices]

        geometries.append(
            {
                "tile": tile,
                "center_x": center_x,
                "center_y": center_y,
                "xs": xs,
                "ys": ys,
                "font_size": font_size,
            }
        )

    return geometries
