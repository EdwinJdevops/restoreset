"""Check measured Markdown sections against recorded commands; preserve prose."""
import argparse
import importlib.util
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CAPTURES = ROOT / "experiments/comparison/runs/v0.1.0"
spec = importlib.util.spec_from_file_location("comparison", ROOT / "experiments/comparison/run.py")
comparison = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparison)

# Labels describe the mutations in comparison.CASES; verdicts use the captures.
LABELS = {
    "old_db_old_media": ("Old DB + old media", "reference", "reference", "bytes"),
    "old_db_new_media": ("Old DB + new media", "missing reference", "missing reference", "references"),
    "new_db_old_media": ("New DB + old media", "missing originals", "missing originals/thumbnail", "references"),
    "new_db_new_media": ("New DB + new media", "reference", "reference", "bytes"),
    "old_db_retained_old_paths": ("Old DB + retained old paths", "unreferenced originals", "unreferenced files", "unlisted"),
    "corrupt_original": ("Corrupt original", "wrong digest", "wrong digest", "bytes"),
    "missing_thumbnail": ("Missing thumbnail", "thumbnail", "missing thumbnail", "bytes"),
    "orphan_original": ("Extra unreferenced original", "orphan, advisory", "orphan, warning", "unlisted"),
}
PAPERLESS_SIGNALS = {
    "old_db_new_media": ("Original of document does not exist.",),
    "new_db_old_media": ("Original of document does not exist.", "Thumbnail of document does not exist."),
    "old_db_retained_old_paths": ("Orphaned file in media dir:",),
    "corrupt_original": ("Checksum mismatch.",),
    "missing_thumbnail": ("Thumbnail of document does not exist.",),
    "orphan_original": ("Orphaned file in media dir:",),
}


def replace_block(text, name, value):
    start, end = f"<!-- restoreset:{name}:start -->", f"<!-- restoreset:{name}:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"expected exactly one {name} evidence block")
    prefix, remainder = text.split(start)
    if end not in remainder:
        raise ValueError(f"reversed {name} evidence block")
    _, suffix = remainder.split(end)
    return prefix + start + "\n" + value + "\n" + end + suffix


def human_matrix(captures=CAPTURES):
    lines = ["| Case | RestoreSet | Paperless sanity checker | `sha256sum -c` | `restic check --read-data` |",
             "|---|---|---|---|---|"]
    for name, _, _ in comparison.CASES:
        directory = captures / name
        label, restore_issue, paperless_issue, checksum_scope = LABELS[name]
        findings = json.loads((directory / "restoreset-findings.json").read_text())
        records = {tool: json.loads((directory / f"{tool}.command.json").read_text())
                   for tool in ("paperless", "sha256sum", "restic-check")}
        app = (directory / "paperless.stdout.txt").read_text() + (directory / "paperless.stderr.txt").read_text()
        signals = bool(re.search(r"\[(?:ERROR|WARNING)\]", app))
        restore = ("Unknown references" if findings["status"] == "unknown" else
                   f"Caught {restore_issue}" if findings["status"] == "contradicted" or findings["orphan_inventory"]
                   else "Missed thumbnail" if name == "missing_thumbnail" else "Clean references")
        expected_signals = PAPERLESS_SIGNALS.get(name, ())
        paperless = ("Execution error" if records["paperless"]["exit_code"] else
                     f"Caught {paperless_issue}" if expected_signals and all(signal in app for signal in expected_signals) else
                     "Reported other diagnostic" if signals else "Clean")
        code = records["sha256sum"]["exit_code"]
        checksum = ("Check failed" if code not in (0, 1) else
                    "Caught missing file" if code == 1 and name == "missing_thumbnail" else
                    "Caught changed bytes" if code == 1 and name == "corrupt_original" else
                    "Check failed" if code else
                    "Not designed for cross-file references" if checksum_scope == "references" else
                    "Not designed for unlisted files" if checksum_scope == "unlisted" else "Hashes match")
        restic = "Repository intact" if records["restic-check"]["exit_code"] == 0 else "Repository check failed"
        lines.append(f"| {label} | {restore} | {paperless} | {checksum} | {restic} |")
    return "\n".join(lines)


def render_targets():
    raw = comparison.generate_matrix(CAPTURES)
    readme = (ROOT / "README.md").read_text()
    output = (ROOT / "docs/evidence/docs-v0.1.1/quickstart.stdout.txt").read_text().rstrip()
    readme = replace_block(readme, "demo", f"```text\n{output}\n```")
    readme = replace_block(readme, "comparison", human_matrix())
    measurements = ROOT / "docs/MEASUREMENTS.md"
    measured = replace_block(measurements.read_text(), "raw-comparison", raw)
    return {ROOT / "README.md": readme, measurements: measured}


def render():
    return render_targets()[ROOT / "README.md"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    targets = render_targets()
    if args.check:
        stale = [str(path.relative_to(ROOT)) for path, value in targets.items() if path.read_text() != value]
        if stale:
            raise SystemExit("Recorded evidence sections differ: " + ", ".join(stale))
        print("Recorded evidence sections match: README demo, eight-case verdicts and raw comparison matrix.")
    else:
        for path, value in targets.items():
            path.write_text(value)
        print("Recorded evidence sections updated; surrounding Markdown preserved.")
