"""Read a frozen Paperless SQLite backup and export scoped original-file evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import stat
from pathlib import Path, PurePosixPath

from restoreset import build_store, graph_report

MAX_FILE = 64 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_DOCUMENTS = 124
ROOT = "paperless"
LIMITS = ("Active unencrypted documents with explicit filenames only; original-file MD5 agreement with supplied "
          "database rows. No schema compatibility, thumbnails, archives, orphan inventory, omitted-document "
          "discovery, recovery certification or authenticated attestation. Use trusted frozen local copies.")


def regular_hashes(path: Path) -> tuple[str, str, int]:
    """Bound the read, reject special files, and notice mutations of the open file."""
    if not hasattr(os, "O_NOFOLLOW"):
        raise ValueError("this scanner requires O_NOFOLLOW on Linux or macOS")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as handle:
        before = os.fstat(handle.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_FILE:
            raise ValueError("input must be a regular file of at most 64 MiB")
        md5, sha = hashlib.md5(), hashlib.sha256()
        size = 0
        while block := handle.read(1024 * 1024):
            size += len(block)
            if size > MAX_FILE:
                raise ValueError("file grew beyond the 64 MiB input budget")
            md5.update(block)
            sha.update(block)
        after = os.fstat(handle.fileno())
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise ValueError("input changed while hashing; supply a frozen copy")
    return md5.hexdigest(), sha.hexdigest(), size


def checked_path(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or "\\" in relative or "\x00" in relative:
        raise ValueError("a relative POSIX document filename is required")
    parts = PurePosixPath(relative).parts
    if relative.startswith("/") or any(p in (".", "..") for p in relative.split("/")):
        raise ValueError("absolute paths and traversal are unsupported")
    if len(relative) > 1024 or len(parts) > 16:
        raise ValueError("document path exceeds the scanner budget")
    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("symlink document paths are unsupported")
    return current


def collect(database: Path, originals: Path) -> dict:
    if database.is_symlink() or originals.is_symlink() or not originals.is_dir():
        raise ValueError("supply a regular database and an originals directory, without symlink roots")
    if any(Path(str(database) + suffix).exists() for suffix in ("-wal", "-journal")):
        raise ValueError("live SQLite sidecars found; supply a standalone frozen backup")
    _, db_sha, total = regular_hashes(database)
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        db.set_progress_handler(lambda: 1, 1_000_000)
        rows = db.execute("SELECT id, filename, checksum, storage_type FROM documents_document "
                          "WHERE deleted_at IS NULL ORDER BY id LIMIT ?", (MAX_DOCUMENTS + 1,)).fetchall()
    if not rows or len(rows) > MAX_DOCUMENTS:
        raise ValueError("this browser-compatible scanner accepts 1–124 active documents")
    nodes = [dict(id="bundle", expected="", observed="", known=True, source="supplied frozen recovery artifacts"),
             dict(id=ROOT, expected="", observed="", known=True, source="Paperless original-file scope"),
             dict(id="database", expected="", observed="", known=True,
                  source="documents_document metadata; schema compatibility is not checked")]
    edges = [("bundle", ROOT), (ROOT, "database")]
    captured = {"database.sqlite3": db_sha}
    for pk, filename, expected, storage_type in rows:
        if type(pk) is not int or pk < 1 or storage_type != "unencrypted" or not filename:
            raise ValueError("only active unencrypted documents with explicit filenames are supported")
        if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{32}", expected):
            raise ValueError("expected a lowercase Paperless MD5 checksum")
        path = checked_path(originals, filename)
        try:
            observed, sha, size = regular_hashes(path)
            total += size
            if total > MAX_TOTAL:
                raise ValueError("scan exceeds the 512 MiB total input budget")
            captured[f"originals/{filename}"] = sha
        except FileNotFoundError:
            observed = "absent"
        node_id = f"document:{pk}"
        nodes.append(dict(id=node_id, expected=expected, observed=observed, known=True,
                          source=f"documents_document:id={pk} -> originals/{filename}; MD5 from supplied DB"))
        edges.append(("database", node_id))
    if regular_hashes(database)[1] != db_sha:
        raise ValueError("database changed during collection; supply a frozen copy")
    return {"schema_version": 1, "title": "Paperless original-file evidence", "evidence_kind": "paperless-sqlite",
            "roots": [ROOT], "nodes": nodes, "edges": edges, "captured_artifacts": captured, "limits": LIMITS}


def scan(database: Path, originals: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError("refusing to overwrite an evidence directory")
    evidence = collect(database, originals)
    output.mkdir(parents=True, exist_ok=False)
    store = output / "evidence.rl"
    build_store(store, evidence["nodes"], [tuple(e) for e in evidence["edges"]])
    report = graph_report(store, ROOT)
    report["scope"] = "active original-file digests only"
    evidence["native_reference"] = {ROOT: graph_report(store, ROOT)}
    evidence["native_graph_sha256"] = regular_hashes(store)[1]
    for name, data in (("manifest.json", evidence), ("findings.json", {**report, "limits": LIMITS})):
        (output / name).write_text(json.dumps(data, indent=2) + "\n")
    digests = {name: regular_hashes(output / name)[1] for name in ("evidence.rl", "manifest.json", "findings.json")}
    (output / "SHA256SUMS.json").write_text(json.dumps(digests, indent=2) + "\n")
    return report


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
