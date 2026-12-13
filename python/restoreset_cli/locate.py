"""Read-only matching-copy plans; no copying, mutation or repair approval."""
from datetime import datetime, timezone
from pathlib import Path
import re

from .evidence import read_evidence, read_json
from .files import checked_path
from .inventory import inventory, profile_limits


def timestamp(value: str) -> datetime:
    if not isinstance(value, str) or len(value) > 64:
        raise ValueError("backup.json requires captured_at with a timezone")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("captured_at must include a timezone; mtimes are not backup dates")
    return parsed.astimezone(timezone.utc)


def locate(evidence: Path, backups: list[Path]) -> dict:
    manifest, report, _ = read_evidence(evidence)
    if not 1 <= len(backups) <= 16 or len({p.resolve() for p in backups}) != len(backups):
        raise ValueError("supply 1–16 distinct backup directories")
    indexes, total = [], 0
    for backup in backups:
        if backup.is_symlink() or not backup.is_dir():
            raise ValueError("backup roots must be regular directories")
        metadata = read_json(backup / "backup.json", 4096)
        captured = timestamp(metadata.get("captured_at"))
        relative = metadata.get("originals", "originals")
        root = checked_path(backup, relative)
        values, total = inventory(root, profile_limits(manifest.get("evidence_profile", "standard")), total)
        indexes.append({"backup": str(backup.resolve()), "captured_at": captured.isoformat(), "originals": relative, "files": values})
    plans = []
    for check in report["checks"]:
        if check["status"] == "compatible" or not check["id"].startswith("document:"):
            continue
        expected = check["expected"]
        algorithm = "md5" if re.fullmatch(r"[0-9a-f]{32}", expected) else "sha256" if re.fullmatch(r"[0-9a-f]{64}", expected) else None
        if algorithm is None:
            raise ValueError("failing document requires a supported expected digest")
        matches = []
        for index in indexes:
            for name, hashes in index["files"].items():
                if hashes[algorithm] == expected:
                    matches.append({"backup": index["backup"], "captured_at": index["captured_at"], "path": (Path(index["originals"])/name).as_posix(), **hashes})
        if not matches:
            plans.append({"document": check["id"], "status": "not_found", "message": "no good copy found", "selected": None})
            continue
        newest = max(timestamp(match["captured_at"]) for match in matches)
        candidates = sorted([match for match in matches if timestamp(match["captured_at"]) == newest], key=lambda x: (x["backup"], x["path"]))
        ambiguous = len({match["sha256"] for match in candidates}) > 1
        plans.append({"document": check["id"], "status": "ambiguous" if ambiguous else "candidate",
                      "message": f"matching {algorithm.upper()} has differing content; no selection" if ambiguous else "newest checksum-matching candidate",
                      "selected": None if ambiguous else candidates[0], "equally_new_candidates": candidates,
                      "comparison_basis": "supplied MD5 only; observed SHA-256 separates known differing candidates" if algorithm == "md5" else "supplied SHA-256 matched to observed backup SHA-256"})
    return {"format": "restoreset-locate-v1", "read_only": True, "repair_authorized": False, "plan": plans,
            "indexes": indexes, "input_bytes": total,
            "limits": "captured_at is supplied metadata; digest matches do not authenticate identity; no copy is performed; not_found is limited to the supplied backups"}


def text_plan(result: dict) -> str:
    lines = ["RestoreSet locate | read-only plan | repair_authorized=false"]
    for item in result["plan"]:
        selected = item["selected"]
        lines.append(f"{item['document']}: {item['message']}" if selected is None else
                     f"{item['document']}: {selected['backup']}/{selected['path']} captured_at={selected['captured_at']} sha256={selected['sha256']}")
    if not result["plan"]:
        lines.append("No failing document requirements in evidence.")
    return "\n".join(lines) + "\n"
