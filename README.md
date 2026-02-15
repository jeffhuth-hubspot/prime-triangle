# Prime Triangle Project

A collection of factorization methods and visualization tools based on the Prime Triangle geometry.

## Overview

The Prime Triangle arranges integers 1, 2, 3, ... in rows where each row ends on a perfect square. This geometric structure enables novel factorization algorithms and visualizations.

## Project Structure

```
prime-triangle/
├── prime_triangle_viz/          # Visualization tools
│   ├── main.py                  # Interactive/static visualization
│   ├── prime_triangle/         # Core visualization package
│   └── output/                 # Generated visualizations
│
├── fermat_factorization/        # Fermat factorization method
│   ├── fermat_factor.py        # Main implementation
│   ├── data/                   # Pattern lookup tables, RSA numbers
│   └── MOD6_OPTIMIZATION.md   # Optimization documentation
│
├── trapezoid_interpolation/     # Interpolation factorization method
│   ├── interpolation_factor.py # Main implementation
│   ├── analysis/               # Analysis tools
│   └── INTERPOLATION_OPTIMIZATIONS.md
│
├── shared/                      # Shared utilities
│   ├── square_filter.py
│   ├── find_candidates.py
│   ├── quadratic_sequence.py
│   ├── stars_of_prime.py
│   └── data/                   # Shared data files
│
├── docs/                        # Project documentation
│   ├── README_PROJECT.md       # Original project README
│   ├── FACTORIZATION.md        # Factorization methods overview
│   └── prime_composite_mod6_analysis.md
│
├── requirements.txt            # Python dependencies
└── venv/                       # Virtual environment
```

## Quick Start

### Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Visualization

```bash
cd prime_triangle_viz
python main.py 25  # Interactive visualization
```

### Factorization

```bash
# Fermat method
cd fermat_factorization
python fermat_factor.py -n 209

# Interpolation method
cd trapezoid_interpolation
python interpolation_factor.py -n 209
```

## Factorization Methods

### 1. Fermat Factorization
- Uses Prime Triangle geometry to iterate through squares
- Mod-16/mod-10/mod-9 filters for fast square detection
- Multi-threaded support
- See `fermat_factorization/README.md` for details

### 2. Trapezoid Interpolation
- Iterative interpolation using isosceles trapezoids
- Only requires addition/subtraction after initial setup
- Multi-threaded with parallel height search
- See `trapezoid_interpolation/README.md` for details

## Documentation

- **Main Project**: `docs/README_PROJECT.md` - Original project overview
- **Factorization Methods**: `docs/FACTORIZATION.md` - Comparison of methods
- **Mod-6 Analysis**: `docs/prime_composite_mod6_analysis.md` - Mathematical analysis

## Troubleshooting

### Cleaning Up Hanging Processes

If factorization processes hang or become unresponsive, use the cleanup script:

```bash
./kill_processes.sh
```

This script will:
- Find any running factorization processes (Fermat, Interpolation, or batch runs)
- Show process details and ask for confirmation
- Gracefully terminate processes (SIGTERM, then SIGKILL if needed)
- Report cleanup results

Useful after interrupted runs or when processes don't exit cleanly.

## Requirements

- Python 3.8+
- sympy
- bokeh (for visualization)
- matplotlib (for static export)

See `requirements.txt` for complete list.

## License

[Add your license here]

## Contributing

[Add contribution guidelines here]
