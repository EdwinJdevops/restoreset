"""Export the controlled SQLite/file contract to the browser evidence format."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from multi_bundle import APPS, import_bundle
from restoreset import digest, graph_report


def export_bundle(directory: Path, withhold: frozenset[str] = frozenset()) -> dict:
    nodes, edges = import_bundle(directory, withhold)
    return {
        "schema_version": 1,
        "title": "Shared application recovery bundle",
        "evidence_kind": "controlled-fixture",
        "roots": list(APPS),
        "nodes": nodes,
        "edges": edges,
        "captured_artifacts": {
            str(path.relative_to(directory)): digest(path.read_bytes())
            for path in sorted(directory.rglob("*"))
            if path.is_file() and path.suffix != ".rl"
        },
        "native_graph_sha256": digest((directory / "evidence.rl").read_bytes()),
        "native_reference": {app: graph_report(directory / "evidence.rl", app) for app in APPS},
        "limits": "Controlled application contracts only. No production restore or customer validation.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--withhold", action="append", default=[])
    args = parser.parse_args()
    evidence = export_bundle(args.bundle, frozenset(args.withhold))
    with args.output.open("x") as handle:
        json.dump(evidence, handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
