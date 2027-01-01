"""Helpers for reading Supercell CSV asset tables.

The CSV files shipped with a game client start with two metadata rows.  The
data-row index (starting at zero) is the logical id used throughout the
server, so rows without a name are skipped without consuming an index.
"""

import csv
from pathlib import Path

DEFAULT_ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "csv_logic"


def asset_path(name, assets_dir=None):
    """Resolve *name* inside *assets_dir* (or the repository assets folder)."""
    base = Path(assets_dir) if assets_dir is not None else DEFAULT_ASSETS_DIR
    return base / name


def iter_rows(name, assets_dir=None):
    """Yield ``(index, row)`` pairs for data rows of the named CSV table."""
    path = asset_path(name, assets_dir)
    with path.open("r", newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.reader(csv_file)
        for _ in range(2):
            next(reader, None)
        index = 0
        for row in reader:
            if not row or not row[0]:
                continue
            yield index, row
            index += 1
