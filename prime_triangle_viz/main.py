#!/usr/bin/env python3
import argparse
import sys

from prime_triangle import (
    create_prime_triangle_figure,
    show_interactive,
    export_to_file,
)


def main():
    parser = argparse.ArgumentParser(
        description="Generate a Prime Triangle visualization",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py 10                     # Show 10 rows interactively
  python main.py 25 --export output.svg # Export 25 rows to SVG
  python main.py 15 --export output.png # Export 15 rows to PNG
  python main.py 20 --export output.html # Export as interactive HTML
  python main.py 30 --size 30 --font 10 # Custom triangle/font size
        """,
    )

    parser.add_argument(
        "rows", type=int, help="Number of rows to generate (max integer will be rows²)"
    )

    parser.add_argument(
        "--export",
        "-e",
        type=str,
        default=None,
        help="Export to file (supports .svg, .png, .html)",
    )

    parser.add_argument(
        "--size",
        "-s",
        type=float,
        default=50.0,
        help="Triangle size in pixels (default: 50)",
    )

    parser.add_argument(
        "--font",
        "-f",
        type=float,
        default=14.0,
        help="Base font size in points (default: 14)",
    )

    parser.add_argument(
        "--title",
        "-t",
        type=str,
        default=None,
        help="Custom title for the visualization",
    )

    parser.add_argument(
        "--no-labels", action="store_true", help="Hide number labels on triangles"
    )

    parser.add_argument(
        "--width",
        "-W",
        type=int,
        default=1400,
        help="View width in pixels (default: 1400)",
    )

    parser.add_argument(
        "--height",
        "-H",
        type=int,
        default=900,
        help="View height in pixels (default: 900)",
    )

    args = parser.parse_args()

    if args.rows < 1:
        print("Error: Number of rows must be at least 1", file=sys.stderr)
        sys.exit(1)

    if args.rows > 100:
        print(
            f"Warning: {args.rows} rows will generate {args.rows**2} triangles. This may be slow.",
            file=sys.stderr,
        )

    show_labels = not args.no_labels

    if args.export:
        print(f"Generating {args.rows} rows ({args.rows**2} triangles)...")
        output_path = export_to_file(
            num_rows=args.rows,
            filename=args.export,
            triangle_size=args.size,
            base_font_size=args.font,
            title=args.title,
            show_labels=show_labels,
            view_width=args.width,
            view_height=args.height,
        )
        print(f"Exported to: {output_path}")
    else:
        print(
            f"Opening interactive visualization with {args.rows} rows ({args.rows**2} triangles)..."
        )
        show_interactive(
            num_rows=args.rows,
            triangle_size=args.size,
            base_font_size=args.font,
            title=args.title,
            show_labels=show_labels,
            view_width=args.width,
            view_height=args.height,
        )


if __name__ == "__main__":
    main()
