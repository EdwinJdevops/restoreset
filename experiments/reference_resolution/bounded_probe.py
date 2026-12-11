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


@dataclass(frozen=True)
class Limits:
    max_file: int = 64 * 1024 * 1024
    max_total: int = 512 * 1024 * 1024
    max_files: int = 256
    max_entries: int = 512
    max_depth: int = 16
    max_documents: int = 124


def fingerprint(path: Path) -> tuple:
    info = path.lstat()
    return info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def inventory(root: Path, limits: Limits, initial_bytes: int) -> tuple[dict, int]:
    if root.is_symlink() or not root.is_dir():
        raise ValueError("originals must be a non-symlink directory")
    files, snapshots = {}, {}
    total, entries = initial_bytes, 0

    def walk(directory: Path, depth: int) -> None:
        nonlocal total, entries
        snapshots[directory] = fingerprint(directory)
        children = []
        with os.scandir(directory) as iterator:
            for entry in iterator:
                entries += 1
                if entries > limits.max_entries:
                    raise ValueError("inventory entry budget exceeded; no partial result is returned")
                children.append(entry.name)
        for name in sorted(children):
            path = directory / name
            relative = path.relative_to(root).as_posix()
            if len(relative) > 1024 or depth > limits.max_depth:
                raise ValueError("inventory path/depth budget exceeded")
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                raise ValueError("symlink inventory entries are unsupported")
            if stat.S_ISDIR(info.st_mode):
                walk(path, depth + 1)
            elif stat.S_ISREG(info.st_mode):
                if len(files) >= limits.max_files:
                    raise ValueError("inventory file budget exceeded; no partial result is returned")
                if info.st_size > limits.max_file or total + info.st_size > limits.max_total:
                    raise ValueError("inventory byte budget exceeded")
                snapshots[path] = fingerprint(path)
                md5, sha256, size = regular_hashes(path)
                total += size
                if size > limits.max_file or total > limits.max_total:
                    raise ValueError("inventory byte budget exceeded during read")
                files[relative] = {"md5": md5, "sha256": sha256, "size_bytes": size}
            else:
                raise ValueError("special inventory files are unsupported")
    walk(root, 1)
    for path, before in snapshots.items():
        if fingerprint(path) != before:
            raise ValueError("input changed during inventory; supply frozen copies")
    return files, total


def reconcile(database: Path, originals: Path, limits: Limits = Limits()) -> dict:
    if any(type(value) is not int or value <= 0 for value in asdict(limits).values()):
        raise ValueError("positive integer budgets are required")
    if database.is_symlink() or originals.is_symlink() or not originals.is_dir():
        raise ValueError("supply frozen database and non-symlink originals roots")
    if any(Path(str(database) + suffix).exists() for suffix in ("-wal", "-journal")):
        raise ValueError("live SQLite sidecars are unsupported")
    _, database_sha256, size = regular_hashes(database)
    if size > limits.max_file or size > limits.max_total:
        raise ValueError("database byte budget exceeded")
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        db.set_progress_handler(lambda: 1, 1_000_000)
        rows = db.execute("SELECT id, filename, checksum, storage_type FROM documents_document "
                          "WHERE deleted_at IS NULL ORDER BY id LIMIT ?", (limits.max_documents + 1,)).fetchall()
    if not rows or len(rows) > limits.max_documents:
        raise ValueError("document budget exceeded or empty scope")
    seen = set()
    for pk, filename, checksum, storage in rows:
        if type(pk) is not int or pk < 1 or pk in seen or storage != "unencrypted":
            raise ValueError("unsupported document identifier or storage")
        seen.add(pk)
        referenced = checked_path(originals, filename)
        if PurePosixPath(filename).as_posix() != filename:
            raise ValueError("noncanonical reference path is unsupported")
        if referenced.exists() and not referenced.is_file():
            raise ValueError("reference points to a non-file")
        if not isinstance(checksum, str) or not re.fullmatch("[0-9a-f]{32}", checksum):
            raise ValueError("unsupported supplied MD5 field")
    files, total = inventory(originals, limits, size)
    if regular_hashes(database)[1] != database_sha256:
        raise ValueError("database changed during collection")
    groups = {}
    for path, value in files.items():
        groups.setdefault(value["md5"], []).append({"path": path, "sha256": value["sha256"], "size_bytes": value["size_bytes"]})
    findings = []
    for pk, expected_path, checksum, _ in rows:
        observed = files.get(expected_path)
        status = "matches_supplied_md5_at_reference" if observed and observed["md5"] == checksum else (
            "absent_at_reference" if observed is None else "wrong_bytes_at_reference")
        candidates = groups.get(checksum, [])
        distinct_content = len({candidate["sha256"] for candidate in candidates})
        resolution = "ambiguous_content" if distinct_content > 1 else (
            "ambiguous_paths" if len(candidates) > 1 else "single_unverified_candidate" if candidates else "no_candidate_in_scanned_originals")
        findings.append({"document_id": pk, "expected_path": expected_path, "expected_md5": checksum,
                         "reference_status": status, "resolution": resolution,
                         "candidates": candidates, "repair_authorized": False})
    return {"format": "restoreset-reference-research-v1", "comparison_basis": "untrusted supplied Paperless MD5",
            "authenticity": "not_established", "repair_authorized": False,
            "complete_inventory_within_declared_root": True, "input_bytes": total, "limits": asdict(limits),
            "database_sha256": database_sha256, "inventory": files, "findings": findings,
            "scope": "active explicit unencrypted original references; candidates are not approved repairs",
            "exclusions": "No authenticity, omitted-document discovery, atomic snapshot, application recovery or hostile-filesystem guarantee. No candidate means none in this successfully enumerated root, not irretrievable loss."}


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
