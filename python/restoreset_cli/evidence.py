"""Read and cross-check a persisted evidence bundle."""
import json
from pathlib import Path

from .core import baseline_report, graph_report, validate_model
from .files import regular_hashes


def read_json(path: Path, limit: int = 1024 * 1024) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError("expected a regular JSON file within its byte limit")
    data = path.read_bytes()
    if len(data) > limit:
        raise ValueError("JSON exceeded its byte budget")
    value = json.loads(data)
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def read_evidence(path: Path) -> tuple[dict, dict, Path]:
    manifest_path = path / "manifest.json" if path.is_dir() else path
    manifest = read_json(manifest_path)
    if manifest.get("evidence_kind") != "paperless-sqlite" or manifest.get("roots") != ["paperless"]:
        raise ValueError("this command requires Paperless evidence from scan-paperless")
    nodes, edges = manifest.get("nodes", []), [tuple(e) for e in manifest.get("edges", [])]
    if not isinstance(nodes, list) or len(nodes) > 128 or len(edges) > 256:
        raise ValueError("evidence graph exceeds command budgets")
    validate_model(nodes, edges)
    store = manifest_path.parent / "evidence.rl"
    if regular_hashes(store)[1] != manifest.get("native_graph_sha256"):
        raise ValueError("persisted graph hash differs from manifest")
    report = graph_report(store, "paperless")
    if baseline_report(nodes, edges, "paperless") != report["checks"]:
        raise ValueError("manifest and persisted graph disagree")
    if not any(row["expected"] for row in report["checks"]):
        raise ValueError("evidence has no comparable document requirement")
    return manifest, report, manifest_path.parent
