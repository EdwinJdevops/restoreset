"""Run constructed boundary checks and replay the trusted archived cases."""
import argparse
import json
from pathlib import Path, PurePosixPath
import tempfile
import unittest
import zipfile

from bounded_probe import reconcile


def run(archive: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError("gate output must be a new directory")
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent), pattern="test_bounded_probe.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped:
        raise RuntimeError("all boundary tests must pass without skips")
    cases = {}
    with zipfile.ZipFile(archive) as bundle, tempfile.TemporaryDirectory() as temp:
        names = bundle.namelist()
        for member in sorted(n for n in names if n.startswith("cases/") and n.endswith("/data/db.sqlite3")):
            name = member.split("/")[1]
            root = Path(temp) / name
            root.mkdir()
            database = root / "db.sqlite3"
            database.write_bytes(bundle.read(member))
            originals = root / "originals"
            originals.mkdir()
            prefix = f"cases/{name}/media/documents/originals/"
            for entry in names:
                if entry.startswith(prefix) and not entry.endswith("/"):
                    relative = PurePosixPath(entry[len(prefix):])
                    if relative.is_absolute() or ".." in relative.parts:
                        raise ValueError("unexpected fixture path")
                    path = originals.joinpath(*relative.parts)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(bundle.read(entry))
            report = reconcile(database, originals)
            cases[name] = {"findings": report["findings"], "input_bytes": report["input_bytes"],
                           "repair_authorized": report["repair_authorized"], "authenticity": report["authenticity"]}
    mixed = cases["old_db_new_media"]["findings"]
    if not (mixed[0]["resolution"] == "single_unverified_candidate"
            and mixed[0]["candidates"][0]["path"] == "Invoice A renamed.txt"
            and mixed[0]["reference_status"] == "absent_at_reference"):
        raise RuntimeError("rename replay disagrees with captured case")
    if not any(row["resolution"] == "no_candidate_in_scanned_originals" for row in cases["new_db_old_media"]["findings"]):
        raise RuntimeError("unlocated control did not stay unresolved")
    summary = {"date": "2026-12-11", "constructed_boundary_tests": result.testsRun,
               "skipped": len(result.skipped), "assertions": "passed", "archived_cases_replayed": len(cases), "cases": cases,
               "limits": "Research-only replay, not a new application recovery or independent operator trial. MD5-only identity remains unverified. Frozen trusted inputs only; no atomic snapshot or hostile-filesystem guarantee."}
    output.mkdir(parents=True, exist_ok=False)
    (output / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    summary = run(args.archive, args.output)
    print(json.dumps({key: summary[key] for key in ("assertions", "constructed_boundary_tests", "skipped", "archived_cases_replayed")}, indent=2))
