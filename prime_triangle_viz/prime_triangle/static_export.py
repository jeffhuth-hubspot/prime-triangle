import math
from typing import List, Optional

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.collections import PatchCollection
from matplotlib.lines import Line2D

from .model import TriangleTile, generate_triangle_tiles
from .geometry import get_all_triangle_geometries


LEGEND_ITEMS = [
    ("Prime", "#DC143C"),
    ("Square", "#FFD700"),
    ("Semiprime (n mod 6 = 1 or 5)", "#87CEEB"),
    ("Composite", "#228B22"),
]


def create_matplotlib_figure(
    tiles: List[TriangleTile],
    triangle_size: float = 50.0,
    base_font_size: float = 12.0,
    show_labels: bool = True,
    title: Optional[str] = None,
    figsize: Optional[tuple] = None,
) -> plt.Figure:
    geometries = get_all_triangle_geometries(tiles, triangle_size, base_font_size)

    if not geometries:
        fig, ax = plt.subplots()
        return fig

    total_rows = max(t.row for t in tiles)

    if figsize is None:
        width = total_rows * triangle_size / 50 + 2
        height = total_rows * triangle_size * math.sqrt(3) / 2 / 50 + 2
        figsize = (min(20, width), min(15, height))

    fig, ax = plt.subplots(figsize=figsize)
    ax.set_aspect("equal")
    ax.axis("off")

    patches = []
    colors = []

    for geom in geometries:
        tile = geom["tile"]
        vertices = list(zip(geom["xs"], geom["ys"]))
        triangle = mpatches.Polygon(vertices, closed=True)
        patches.append(triangle)
        colors.append(tile.color)

    collection = PatchCollection(
        patches,
        facecolors=colors,
        edgecolors="#333333",
        linewidths=0.5,
    )
    ax.add_collection(collection)

    if show_labels:
        for geom in geometries:
            tile = geom["tile"]
            font_size = geom["font_size"] * 0.4
            ax.text(
                geom["center_x"],
                geom["center_y"],
                str(tile.n),
                ha="center",
                va="center",
                fontsize=max(6, font_size),
                fontweight="bold",
                color="black",
            )

    all_xs = [x for geom in geometries for x in geom["xs"]]
    all_ys = [y for geom in geometries for y in geom["ys"]]
    margin = triangle_size * 0.5
    ax.set_xlim(min(all_xs) - margin, max(all_xs) + margin)
    ax.set_ylim(min(all_ys) - margin, max(all_ys) + margin)

    if title:
        ax.set_title(title, fontsize=14, fontweight="bold", pad=20)

    legend_handles = []
    for label, color in LEGEND_ITEMS:
        triangle = plt.Line2D(
            [0],
            [0],
            marker="^",
            color="w",
            markerfacecolor=color,
            markeredgecolor="#333333",
            markeredgewidth=1,
            markersize=18,
            label=label,
            linestyle="None",
        )
        legend_handles.append(triangle)

    ax.legend(
        handles=legend_handles,
        loc="upper left",
        framealpha=0.85,
        edgecolor="#333333",
        fontsize=10,
        labelspacing=1.0,
        handletextpad=0.5,
    )

    plt.tight_layout()
    return fig


def export_static(
    num_rows: int,
    filename: str,
    triangle_size: float = 50.0,
    base_font_size: float = 12.0,
    title: Optional[str] = None,
    show_labels: bool = True,
    dpi: int = 150,
) -> str:
    tiles = generate_triangle_tiles(num_rows)

    if title is None:
        title = f"Prime Triangle - {num_rows} Rows ({num_rows**2} Numbers)"

    fig = create_matplotlib_figure(
        tiles=tiles,
        triangle_size=triangle_size,
        base_font_size=base_font_size,
        show_labels=show_labels,
        title=title,
    )

    if filename.endswith(".svg"):
        fig.savefig(filename, format="svg", bbox_inches="tight")
    elif filename.endswith(".pdf"):
        fig.savefig(filename, format="pdf", bbox_inches="tight")
    else:
        fig.savefig(filename, format="png", dpi=dpi, bbox_inches="tight")

    plt.close(fig)
    return filename
