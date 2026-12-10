"""Research-only digest join across the seven archived synthetic Paperless cases.

This does not restore files or extend the supported CLI collector. It reads the
trusted in-repository experiment archive, not arbitrary user ZIP files.
"""
import argparse
import hashlib
import json
import sqlite3
import tempfile
import zipfile
from pathlib import Path


def probe(archive: Path) -> dict:
    cases = {}
    with zipfile.ZipFile(archive) as bundle, tempfile.TemporaryDirectory() as temp:
        names = bundle.namelist()
        for member in sorted(n for n in names if n.startswith("cases/") and n.endswith("/data/db.sqlite3")):
            name = member.split("/")[1]
            database = Path(temp) / f"{name}.sqlite3"
            database.write_bytes(bundle.read(member))
            prefix = f"cases/{name}/media/documents/originals/"
            originals = {}
            for path in names:
                if path.startswith(prefix) and not path.endswith("/"):
                    content = bundle.read(path)
                    originals[path[len(prefix):]] = {"md5": hashlib.md5(content).hexdigest(),
                                                    "sha256": hashlib.sha256(content).hexdigest()}
            with sqlite3.connect(database.as_uri()+"?mode=ro", uri=True) as db:
                rows = db.execute("SELECT id, filename, checksum FROM documents_document ORDER BY id").fetchall()
            findings = []
            for pk, expected_path, checksum in rows:
                observed = originals.get(expected_path)
                matches = [{"path": path, "sha256": value["sha256"]}
                           for path, value in originals.items() if value["md5"] == checksum]
                status = "matches_at_reference" if observed and observed["md5"] == checksum else (
                    "absent_at_reference" if observed is None else "wrong_bytes_at_reference")
                findings.append({"document_id": pk, "expected_path": expected_path, "reference_status": status,
                                 "same_md5_candidates": matches,
                                 "resolution": "already_matches" if status == "matches_at_reference" else (
                                     "one_candidate" if len(matches) == 1 else "ambiguous_candidates" if matches else "no_candidate_in_scanned_originals")})
            cases[name] = findings
    mixed = cases["old_db_new_media"]
    if not (len(mixed) == 1 and mixed[0]["resolution"] == "one_candidate"
            and mixed[0]["expected_path"] == "invoice-a.txt"
            and mixed[0]["same_md5_candidates"][0]["path"] == "Invoice A renamed.txt"):
        raise RuntimeError("Expected rename candidate was not found in the captured application case")
    if not any(row["resolution"] == "no_candidate_in_scanned_originals" for row in cases["new_db_old_media"]):
        raise RuntimeError("Missing-document control did not remain unresolved")
    return {"date": "2026-12-10", "scope": "research-only replay of trusted synthetic archive; current CLI unchanged",
            "cases": cases, "assertions": "passed",
            "inference": "A bounded offline reference-to-content reconciliation prototype is technically plausible. A candidate is not an approved repair.",
            "limits": "MD5 follows supplied Paperless metadata and is not an authenticity proof. No restore, duplicate/collision coverage, new application run, operator study or market/novelty claim. A missing candidate means absent in the scanned originals, not irretrievably lost."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = probe(args.archive)
    with args.output.open("x") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(json.dumps({"assertions": result["assertions"], "case_count": len(result["cases"]),
                      "mixed_backup": result["cases"]["old_db_new_media"]}, indent=2))


if __name__ == "__main__":
    main()
