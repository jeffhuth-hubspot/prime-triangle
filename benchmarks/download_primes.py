#!/usr/bin/env python3
"""
Helper script to download prime number lists from various sources.

This makes it easier to get large prime lists for generating test data.
"""

import argparse
import urllib.request
from pathlib import Path


PRIME_SOURCES = {
    "primesieve_1k": {
        "url": "https://raw.githubusercontent.com/kimwalisch/primesieve/master/primes.txt",
        "description": "First 10,000 primes from primesieve (truncated to 1k for testing)",
        "format": "one_per_line",
    },
    "primes_10k": {
        "url": "https://raw.githubusercontent.com/kimwalisch/primesieve/master/primes.txt",
        "description": "First 10,000 primes from primesieve",
        "format": "one_per_line",
    },
    # Add more sources as needed
}


def download_primes(source: str, output: str, limit: int = None):
    """Download prime numbers from a source."""
    if source not in PRIME_SOURCES:
        print(f"Error: Unknown source '{source}'")
        print(f"Available sources: {', '.join(PRIME_SOURCES.keys())}")
        return False

    info = PRIME_SOURCES[source]
    url = info["url"]

    print(f"Downloading from: {url}")
    print(f"Description: {info['description']}")

    try:
        with urllib.request.urlopen(url) as response:
            data = response.read().decode("utf-8")

        # Parse based on format
        if info["format"] == "one_per_line":
            primes = []
            for line in data.strip().split("\n"):
                line = line.strip()
                if line and not line.startswith("#"):
                    # Handle space or comma separated
                    for num_str in line.replace(",", " ").split():
                        try:
                            primes.append(int(num_str))
                        except ValueError:
                            pass

            if limit:
                primes = primes[:limit]

            # Write to output file
            output_path = Path(output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, "w") as f:
                for prime in primes:
                    f.write(f"{prime}\n")

            print(f"✓ Downloaded {len(primes)} primes to {output_path}")
            return True

    except Exception as e:
        print(f"Error downloading: {e}")
        return False


def list_sources():
    """List available prime sources."""
    print("Available prime sources:\n")
    for name, info in PRIME_SOURCES.items():
        print(f"  {name}:")
        print(f"    {info['description']}")
        print(f"    URL: {info['url']}")
        print()


def main():
    parser = argparse.ArgumentParser(
        description="Download prime number lists for benchmarking"
    )
    parser.add_argument(
        "source",
        nargs="?",
        help="Source name (use --list to see available sources)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/primes.txt",
        help="Output file path (default: data/primes.txt)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of primes to download",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available sources",
    )

    args = parser.parse_args()

    if args.list:
        list_sources()
        return

    if not args.source:
        print("Error: Source name required (use --list to see available sources)")
        parser.print_help()
        return

    download_primes(args.source, args.output, args.limit)


if __name__ == "__main__":
    main()
