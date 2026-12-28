# Shared Utilities

Common utilities and analysis tools used across factorization methods.

## Overview

This directory contains shared tools and utilities that may be used by multiple factorization methods or provide general analysis capabilities.

## Tools

### square_filter.py
Square number filtering and analysis tools.

### find_candidates.py
Candidate finding utilities for factorization.

### quadratic_sequence.py
Quadratic sequence analysis and generation.

### stars_of_prime.py
Stars of Prime pattern finder - hexagonal arrangements in the Prime Triangle.
See [stars_of_prime.md](stars_of_prime.md) for the rules, model and the related scripts
(`star_search.py`, `star_formula.py`, `validate_model.py`).

## Data Files

- `data/stars_pure.csv` - Pure prime/semiprime star patterns
- `data/star_*.png` - Visualizations of star patterns

## Usage

Each tool can be run independently:

```bash
# Stars of Prime
python stars_of_prime.py 100

# Square filter
python square_filter.py

# Find candidates
python find_candidates.py

# Quadratic sequence
python quadratic_sequence.py
```

## Integration

These utilities can be imported by factorization methods:

```python
# Example: Import from shared utilities
import sys
sys.path.append('../shared')
from square_filter import is_potential_square
```
