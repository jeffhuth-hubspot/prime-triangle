import math
from typing import List, Optional

from bokeh.plotting import figure, show, output_file, save
from bokeh.models import (
    ColumnDataSource,
    HoverTool,
    LabelSet,
    WheelZoomTool,
    PanTool,
    ResetTool,
    SaveTool,
    BoxZoomTool,
    CustomJS,
    Legend,
    LegendItem,
)

from .model import TriangleTile, generate_triangle_tiles
from .geometry import get_all_triangle_geometries


LEGEND_ITEMS = [
    ("Prime", "#DC143C"),
    ("Square", "#FFD700"),
    ("Semiprime (n mod 6 = 1 or 5)", "#87CEEB"),
    ("Composite", "#228B22"),
]


def create_data_source(
    tiles: List[TriangleTile],
    triangle_size: float = 50.0,
    base_font_size: float = 12.0,
    num_rows: int = 1,
    screen_width: int = 1400,
) -> ColumnDataSource:
    geometries = get_all_triangle_geometries(tiles, triangle_size, base_font_size)

    total_data_width = num_rows * triangle_size
    pixels_per_data_unit = screen_width / total_data_width

    data = {
        "xs": [g["xs"] for g in geometries],
        "ys": [g["ys"] for g in geometries],
        "center_x": [g["center_x"] for g in geometries],
        "center_y": [g["center_y"] for g in geometries],
        "color": [g["tile"].color for g in geometries],
        "n": [g["tile"].n for g in geometries],
        "n_str": [str(g["tile"].n) for g in geometries],
        "row": [g["tile"].row for g in geometries],
        "position": [g["tile"].position for g in geometries],
        "gap": [g["tile"].gap for g in geometries],
        "is_prime": [g["tile"].to_hover_dict()["is_prime"] for g in geometries],
        "is_composite": [g["tile"].to_hover_dict()["is_composite"] for g in geometries],
        "is_semiprime_2": [
            g["tile"].to_hover_dict()["is_semiprime_2"] for g in geometries
        ],
        "is_square": [g["tile"].to_hover_dict()["is_square"] for g in geometries],
        "mod_6": [g["tile"].mod_6 for g in geometries],
        "factors": [g["tile"].factors_str for g in geometries],
        "base_font_size": [g["font_size"] * pixels_per_data_unit for g in geometries],
        "font_size": [f"{g['font_size'] * pixels_per_data_unit}px" for g in geometries],
        "category": [g["tile"].color_category for g in geometries],
    }

    return ColumnDataSource(data=data)


def create_prime_triangle_figure(
    num_rows: int,
    triangle_size: float = 50.0,
    base_font_size: float = 14.0,
    title: Optional[str] = None,
    show_labels: bool = True,
    view_width: int = 1400,
    view_height: int = 900,
) -> figure:
    tiles = generate_triangle_tiles(num_rows)
    source = create_data_source(
        tiles, triangle_size, base_font_size, num_rows, view_width
    )

    total_width = num_rows * triangle_size + 100
    total_height = num_rows * triangle_size * math.sqrt(3) / 2 + 100

    if title is None:
        title = f"Prime Triangle - {num_rows} Rows ({num_rows**2} Numbers)"

    p = figure(
        title=title,
        width=min(view_width, int(total_width)),
        height=min(view_height, int(total_height)),
        tools="",
        x_axis_location=None,
        y_axis_location=None,
        match_aspect=True,
        output_backend="svg",
    )

    p.grid.visible = False
    p.outline_line_color = None
    p.background_fill_color = "#FFFFFF"

    wheel_zoom = WheelZoomTool()
    p.add_tools(
        PanTool(),
        wheel_zoom,
        BoxZoomTool(),
        ResetTool(),
        SaveTool(),
    )
    p.toolbar.active_scroll = wheel_zoom

    main_patches = p.patches(
        xs="xs",
        ys="ys",
        fill_color="color",
        line_color="#333333",
        line_width=1,
        source=source,
    )

    legend_items = []
    for label, color in LEGEND_ITEMS:
        legend_source = ColumnDataSource(
            data={
                "x": [0],
                "y": [0],
            }
        )
        renderer = p.scatter(
            x="x",
            y="y",
            marker="triangle",
            size=20,
            fill_color=color,
            line_color="#333333",
            line_width=1,
            source=legend_source,
            visible=False,
        )
        legend_items.append(LegendItem(label=label, renderers=[renderer]))

    legend = Legend(
        items=legend_items,
        location="top_left",
        label_text_font_size="12px",
        label_text_font_style="normal",
        border_line_color="#333333",
        border_line_width=1,
        background_fill_color="#FFFFFF",
        background_fill_alpha=0.85,
        padding=8,
        spacing=2,
        margin=5,
        glyph_height=22,
        glyph_width=22,
    )
    p.add_layout(legend)

    hover = HoverTool(
        tooltips="""
        <div style="padding: 10px; font-family: Arial, sans-serif;">
            <div style="font-size: 18px; font-weight: bold; margin-bottom: 8px;">
                n = @n
            </div>
            <table style="font-size: 12px;">
                <tr><td><b>Row:</b></td><td>@row</td></tr>
                <tr><td><b>Position:</b></td><td>@position</td></tr>
                <tr><td><b>Gap:</b></td><td>@gap</td></tr>
                <tr><td><b>Prime:</b></td><td>@is_prime</td></tr>
                <tr><td><b>Composite:</b></td><td>@is_composite</td></tr>
                <tr><td><b>Semiprime:</b></td><td>@is_semiprime_2</td></tr>
                <tr><td><b>Square:</b></td><td>@is_square</td></tr>
                <tr><td><b>n mod 6:</b></td><td>@mod_6</td></tr>
                <tr><td><b>Factors:</b></td><td>@factors</td></tr>
            </table>
        </div>
        """,
        mode="mouse",
    )
    p.add_tools(hover)

    if show_labels:
        labels = LabelSet(
            x="center_x",
            y="center_y",
            text="n_str",
            text_font_size="font_size",
            text_align="center",
            text_baseline="middle",
            text_color="#000000",
            text_font_style="bold",
            source=source,
        )
        p.add_layout(labels)

        initial_range = (
            p.x_range.end - p.x_range.start
            if p.x_range.start is not None
            else total_width
        )

        zoom_callback = CustomJS(
            args=dict(
                source=source, initial_range=total_width, triangle_size=triangle_size
            ),
            code="""
            const data = source.data;
            const x_range = cb_obj.end - cb_obj.start;
            const zoom_factor = initial_range / x_range;
            const base_sizes = data['base_font_size'];
            const font_sizes = data['font_size'];

            // Scale font with zoom, with reasonable min/max bounds
            const min_font = 1;
            const max_font = 100;

            for (let i = 0; i < base_sizes.length; i++) {
                const new_size = Math.max(min_font, Math.min(max_font, base_sizes[i] * zoom_factor));
                font_sizes[i] = new_size.toFixed(1) + 'px';
            }

            source.change.emit();
        """,
        )

        p.x_range.js_on_change("start", zoom_callback)
        p.x_range.js_on_change("end", zoom_callback)

    return p


def show_interactive(
    num_rows: int,
    triangle_size: float = 50.0,
    base_font_size: float = 14.0,
    title: Optional[str] = None,
    show_labels: bool = True,
    output_filename: Optional[str] = None,
    view_width: int = 1400,
    view_height: int = 900,
) -> None:
    if output_filename:
        output_file(output_filename)

    p = create_prime_triangle_figure(
        num_rows=num_rows,
        triangle_size=triangle_size,
        base_font_size=base_font_size,
        title=title,
        show_labels=show_labels,
        view_width=view_width,
        view_height=view_height,
    )

    show(p)


def export_to_file(
    num_rows: int,
    filename: str,
    triangle_size: float = 50.0,
    base_font_size: float = 14.0,
    title: Optional[str] = None,
    show_labels: bool = True,
    view_width: int = 1400,
    view_height: int = 900,
) -> str:
    if (
        filename.endswith(".svg")
        or filename.endswith(".png")
        or filename.endswith(".pdf")
    ):
        from .static_export import export_static

        return export_static(
            num_rows=num_rows,
            filename=filename,
            triangle_size=triangle_size,
            base_font_size=base_font_size,
            title=title,
            show_labels=show_labels,
        )

    p = create_prime_triangle_figure(
        num_rows=num_rows,
        triangle_size=triangle_size,
        base_font_size=base_font_size,
        title=title,
        show_labels=show_labels,
        view_width=view_width,
        view_height=view_height,
    )

    if filename.endswith(".html"):
        output_file(filename)
        save(p)
        return filename
    else:
        html_filename = filename + ".html"
        output_file(html_filename)
        save(p)
        return html_filename
