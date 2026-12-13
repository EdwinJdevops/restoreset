"""Read a frozen Paperless SQLite backup and export scoped original-file evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

from .core import build_store, graph_report
from .files import checked_path, regular_hashes
from .inventory import profile_limits, reconcile

MAX_FILE = 64 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_DOCUMENTS = 124
ROOT = "paperless"
LIMITS = ("Active unencrypted documents with explicit filenames only; original-file MD5 agreement with supplied "
          "database rows. No schema compatibility, thumbnails, archives, omitted-document "
          "discovery, recovery certification or authenticated attestation. Use trusted frozen local copies.")



def collect(database: Path, originals: Path, profile: str = "standard") -> dict:
    report = reconcile(database, originals, profile_limits(profile))
    nodes = [dict(id="bundle", expected="", observed="", known=True, source="supplied frozen recovery artifacts"),
             dict(id=ROOT, expected="", observed="", known=True, source="Paperless original-file scope"),
             dict(id="database", expected="", observed="", known=True,
                  source="documents_document metadata; schema compatibility is not checked")]
    edges = [("bundle", ROOT), (ROOT, "database")]
    captured = {"database.sqlite3": report["database_sha256"]}
    for row in report["findings"]:
        observed = report["inventory"].get(row["expected_path"])
        node_id = f"document:{row['document_id']}"
        nodes.append(dict(id=node_id, expected=row["expected_md5"], observed=observed["md5"] if observed else "absent", known=True,
                          source=f"documents_document:id={row['document_id']} -> originals/{row['expected_path']}; MD5 from supplied DB"))
        edges.append(("database", node_id))
    for name, value in report["inventory"].items():
        captured[f"originals/{name}"] = value["sha256"]
    return {"schema_version": 1, "title": "Paperless original-file evidence", "evidence_kind": "paperless-sqlite",
            "roots": [ROOT], "nodes": nodes, "edges": edges, "captured_artifacts": captured, "limits": LIMITS,
            "orphan_inventory": report["orphan_inventory"], "inventory_limits": report["limits"], "evidence_profile": profile}


def write_evidence(evidence: dict, output: Path) -> dict:
    if output.exists():
        raise FileExistsError("refusing to overwrite an evidence directory")
    output.mkdir(parents=True, exist_ok=False)
    store = output / "evidence.rl"
    build_store(store, evidence["nodes"], [tuple(e) for e in evidence["edges"]])
    report = graph_report(store, ROOT)
    report["scope"] = ("active original-file digests; orphan originals reported separately" if "orphan_inventory" in evidence
                       else f"exported original-file {evidence.get('checksum_algorithm', 'md5').upper()} agreement; orphan inventory not classified")
    if "orphan_inventory" in evidence:
        report["orphan_inventory"] = evidence["orphan_inventory"]
    evidence["native_reference"] = {ROOT: graph_report(store, ROOT)}
    evidence["native_graph_sha256"] = regular_hashes(store)[1]
    for name, data in (("manifest.json", evidence), ("findings.json", {**report, "limits": evidence["limits"]})):
        (output / name).write_text(json.dumps(data, indent=2) + "\n")
    digests = {name: regular_hashes(output / name)[1] for name in ("evidence.rl", "manifest.json", "findings.json")}
    (output / "SHA256SUMS.json").write_text(json.dumps(digests, indent=2) + "\n")
    return report


def scan(database: Path, originals: Path, output: Path, profile: str = "standard") -> dict:
    if output.exists() or output.is_symlink():
        raise FileExistsError("refusing to overwrite an evidence directory")
    if output.resolve().is_relative_to(originals.resolve()):
        raise ValueError("evidence output must be outside the frozen originals directory")
    return write_evidence(collect(database, originals, profile), output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scanner = commands.add_parser("scan", help="read frozen SQLite metadata and original files")
    scanner.add_argument("--database", type=Path, required=True)
    scanner.add_argument("--originals", type=Path, required=True)
    scanner.add_argument("--output", type=Path, required=True)
    inspector = commands.add_parser("inspect", help="reopen persisted Relate evidence read-only")
    inspector.add_argument("store", type=Path)
    inspector.add_argument("--root", default=ROOT)
    args = parser.parse_args()
    try:
        report = scan(args.database, args.originals, args.output) if args.command == "scan" else graph_report(args.store, args.root)
        if args.command == "inspect":
            report["scope"] = "declared graph comparisons only; no independent recovery guarantee"
        print(json.dumps(report, indent=2))
        return 0 if report["status"] == "compatible" else 1
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(2, f"Evidence collection stopped: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
