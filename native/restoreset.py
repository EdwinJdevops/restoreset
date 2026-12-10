"""Compatibility entry point for recorded experiments; implementation lives in the installable package."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from restoreset_cli.core import (SCHEMA, CASES, REACHABLE, digest, fixture, object_path, read_model, validate_model, build_store, graph_report, baseline_report, restore_oracle, run_experiment, main)

if __name__ == "__main__":
    main()
