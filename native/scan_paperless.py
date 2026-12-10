"""Compatibility entry point for recorded experiments; implementation lives in the installable package."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from restoreset_cli.collector import (MAX_FILE, MAX_TOTAL, MAX_DOCUMENTS, ROOT, LIMITS, regular_hashes, checked_path, collect, scan, main)

if __name__ == "__main__":
    raise SystemExit(main())
