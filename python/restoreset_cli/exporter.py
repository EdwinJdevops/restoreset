"""Read original references from a frozen, non-split Paperless export folder."""
from dataclasses import asdict
import json
from pathlib import Path
import re

from .collector import write_evidence
from .files import checked_path, regular_hashes
from .inventory import inventory, profile_limits

EXPORT_ALGORITHMS = {"2.20.15": "md5", "3.6.0": "sha256"}
FILE_KEY = "__exported_file_name__"


def collect_export(directory: Path, profile: str = "standard") -> dict:
    limits = profile_limits(profile)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("export must be a frozen non-symlink directory")
    manifest_path, metadata_path = directory / "manifest.json", directory / "metadata.json"
    _, manifest_sha, _ = regular_hashes(manifest_path)
    _, metadata_sha, _ = regular_hashes(metadata_path)
    metadata = json.loads(metadata_path.read_bytes())
    if not isinstance(metadata, dict) or metadata.get("version") not in EXPORT_ALGORITHMS:
        raise ValueError("scan-export accepts Paperless export versions 2.20.15 and 3.6.0 only")
    if set(metadata) != {"version"}:
        raise ValueError("encrypted or additional export metadata is unsupported")
    algorithm = EXPORT_ALGORITHMS[metadata["version"]]
    digest_length = {"md5": 32, "sha256": 64}[algorithm]
    manifest = json.loads(manifest_path.read_bytes())
    if not isinstance(manifest, list) or len(manifest) > limits.max_reference_rows:
        raise ValueError("export requires a non-split record list within the reference budget")
    documents = []
    for row in manifest:
        if not isinstance(row, dict) or not isinstance(row.get("model"), str):
            raise ValueError("invalid export record")
        if row["model"] != "documents.document":
            continue
        fields = row.get("fields")
        if not isinstance(fields, dict) or (algorithm == "md5" and fields.get("storage_type") != "unencrypted"):
            raise ValueError("export document must contain unencrypted fields")
        if algorithm == "sha256" and "storage_type" in fields:
            raise ValueError("3.6.0 export must not contain a legacy storage_type field")
        if fields.get("deleted_at") is not None:
            continue
        pk, filename, digest = row.get("pk"), row.get(FILE_KEY), fields.get("checksum")
        if type(pk) is not int or pk < 1 or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{%d}" % digest_length, digest):
            raise ValueError(f"export document requires a positive ID and lowercase stored {algorithm}")
        checked_path(directory, filename)
        if Path(filename).as_posix() != filename:
            raise ValueError("export reference path is not canonical")
        documents.append((pk, filename, digest))
    if not 1 <= len(documents) <= limits.max_documents or len({row[0] for row in documents}) != len(documents):
        raise ValueError(f"export requires 1–{limits.max_documents} unique active documents; split manifests are unsupported")
    if len({row[1] for row in documents}) != len(documents):
        raise ValueError("duplicate exported original paths are unsupported")
    files, _ = inventory(directory, limits, 0)
    if regular_hashes(manifest_path)[1] != manifest_sha or regular_hashes(metadata_path)[1] != metadata_sha:
        raise ValueError("export metadata changed during collection")
    nodes = [dict(id="bundle", expected="", observed="", known=True, source="supplied frozen Paperless export"),
             dict(id="paperless", expected="", observed="", known=True, source="Paperless exported-original scope"),
             dict(id="database", expected="", observed="", known=True, source="manifest.json: serialized documents.document records")]
    edges = [("bundle", "paperless"), ("paperless", "database")]
    for pk, filename, expected in sorted(documents):
        observed = files.get(filename)
        nodes.append(dict(id=f"document:{pk}", expected=expected, observed=observed[algorithm] if observed else "absent", known=True,
                          source=f"manifest.json:documents.document:pk={pk} -> {filename}; {algorithm.upper()} from export fields.checksum"))
        edges.append(("database", f"document:{pk}"))
    return {"schema_version": 1, "title": "Paperless export original-file evidence", "evidence_kind": "paperless-export",
            "roots": ["paperless"], "nodes": nodes, "edges": edges, "evidence_profile": profile,
            "captured_artifacts": {name: value["sha256"] for name, value in files.items()},
            "inventory_limits": asdict(limits), "export_version": metadata["version"], "checksum_algorithm": algorithm,
            "orphan_inventory_status": "not_classified: export metadata, thumbnails and originals may share a directory",
            "limits": f"Original {algorithm.upper()} agreement with exported records only; no archive/thumbnail checks, raw database dump support, application startup or repair. Flat and folder-prefixed non-split {metadata['version']} exports only."}


def scan_export(directory: Path, output: Path, profile: str = "standard") -> dict:
    if output.exists() or output.is_symlink():
        raise FileExistsError("refusing to overwrite an evidence directory")
    if output.resolve().is_relative_to(directory.resolve()):
        raise ValueError("evidence output must be outside the frozen export folder")
    return write_evidence(collect_export(directory, profile), output)
