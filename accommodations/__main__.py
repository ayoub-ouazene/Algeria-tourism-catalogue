"""Build the visitor accommodation directory."""

import argparse

from .build import build

if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="python -m accommodations", description=__doc__)
    parser.add_argument(
        "--collect", action="store_true", help="Resume directory downloads and reparse source HTML"
    )
    build(parser.parse_args().collect)
