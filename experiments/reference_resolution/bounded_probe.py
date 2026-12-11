"""Research-only, read-only reconciliation of frozen Paperless references.

This is not the supported restoreset CLI and never authorizes or performs repair.
Use trusted frozen non-sensitive inputs, not hostile databases/filesystems.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path, PurePosixPath
import re
import sqlite3
import stat

from restoreset_cli.collector import checked_path, regular_hashes


from restoreset_cli.inventory import Limits, fingerprint, inventory, reconcile

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--originals", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="new JSON file")
    args = parser.parse_args()
    try:
        if args.output.exists() or args.output.is_symlink():
            raise FileExistsError("refusing to overwrite output")
        if args.output.resolve().is_relative_to(args.originals.resolve()):
            raise ValueError("output must be outside the frozen originals tree")
        result = reconcile(args.database, args.originals)
        with args.output.open("x") as handle:
            json.dump(result, handle, indent=2)
            handle.write("\n")
        print(f"Research report written: {args.output}. No repair is authorized.")
        return 0  # Report creation success, never recovery approval.
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(2, f"Research collection stopped: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
