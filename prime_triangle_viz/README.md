# Prime Triangle Visualization

Interactive and static visualization tools for the Prime Triangle — a triangular arrangement of integers where each row ends on a perfect square.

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

## Installation

```bash
# From project root
cd prime_triangle_viz
pip install -r ../requirements.txt
```

## Usage

### Interactive Visualization

```bash
# Open interactive HTML in browser
python main.py 25

# Custom size and font
python main.py 50 --size 30 --font 10

# Custom viewport
python main.py 25 --width 1800 --height 1200
```

### Export to File

```bash
# Export to PNG
python main.py 25 --export output/prime_triangle_25.png --width 1200 --height 800

# Export to SVG (vector)
python main.py 25 --export output/prime_triangle_25.svg

# Export to interactive HTML
python main.py 25 --export output/prime_triangle_25.html
```

### Options

- `rows`: Number of rows to generate (required)
- `--export, -e`: Export to file (supports .svg, .png, .html)
- `--size, -s`: Triangle size in pixels (default: 50)
- `--font, -f`: Base font size in points (default: 14)
- `--title, -t`: Custom title for the visualization
- `--no-labels`: Hide number labels on triangles
- `--width, -W`: View width in pixels (default: 1400)
- `--height, -H`: View height in pixels (default: 900)

## Output

Generated files are saved to the `output/` directory:
- `prime_triangle_*.html` - Interactive HTML visualizations
- `prime_triangle_*.png` - Static PNG images

## Project Structure

```
prime_triangle_viz/
├── main.py              # Command-line interface
├── prime_triangle/      # Core package
│   ├── model.py        # Data models (TriangleTile)
│   ├── geometry.py     # Geometric calculations
│   ├── visualization.py # Bokeh interactive visualization
│   └── static_export.py # Matplotlib static export
└── output/             # Generated visualizations
```

## Dependencies

- `bokeh` - Interactive visualizations
- `matplotlib` - Static image export
- `sympy` - Prime number detection
