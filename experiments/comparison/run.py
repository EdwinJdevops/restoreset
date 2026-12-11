"""Run four real checkers over seven captured combinations plus an orphan case."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import secrets
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

PROJECT = Path(__file__).resolve().parents[2]
PIN = "05e48b23166df7c7afe6f329b460b0511a89496c"
CASES = [("old_db_old_media", "old", "old"), ("old_db_new_media", "old", "new"),
         ("new_db_old_media", "new", "old"), ("new_db_new_media", "new", "new"),
         ("old_db_retained_old_paths", "old", "new"), ("corrupt_original", "new", "new"),
         ("missing_thumbnail", "new", "new"), ("orphan_original", "new", "new")]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(args, output, name, cwd=None, env=None):
    result = subprocess.run([str(a) for a in args], cwd=cwd, env=env, capture_output=True, text=True, timeout=180)
    (output/f"{name}.stdout.txt").write_text(result.stdout)
    (output/f"{name}.stderr.txt").write_text(result.stderr)
    record = {"argv": [str(a) for a in args], "cwd": str(cwd) if cwd else None, "exit_code": result.returncode,
              "stdout": f"{name}.stdout.txt", "stderr": f"{name}.stderr.txt"}
    (output/f"{name}.command.json").write_text(json.dumps(record, indent=2)+"\n")
    return record


def run(upstream, app_python, restoreset, restic, output):
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=upstream, text=True).strip() != PIN:
        raise ValueError("Paperless source differs from pinned unpatched release")
    output.mkdir(parents=True, exist_ok=False)
    spec = importlib.util.spec_from_file_location("paperless_gate", PROJECT/"experiments/paperless_gate/run_gate.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    archive = PROJECT/"experiments/paperless_gate/runs/2026-12-07/raw-evidence.zip"
    summary = {"schema": 1, "paperless_commit": PIN, "fixture_archive_sha256": sha(archive), "cases": {},
               "contracts": {"sha256sum": "trusted per-component snapshot manifests captured before case mutations; extra unlisted files are outside -c",
                             "restic": "each case is backed up after its mutation into a fresh repository, then check --read-data verifies repository bytes",
                             "restoreset": "referenced original checks plus separately reported orphan inventory",
                             "paperless": "unpatched document_sanity_checker; per-tool copy prevents diagnostic writes changing other inputs"}}
    for tool, args in (("restic_version", [restic, "version"]), ("restoreset_version", [restoreset, "--version"]),
                       ("sha256sum_version", ["sha256sum", "--version"])):
        capture(args, output, tool)
    with tempfile.TemporaryDirectory(prefix="restoreset-comparison-") as temp:
        root = Path(temp)
        fixture = root/"fixture"
        with zipfile.ZipFile(archive) as bundle:
            for info in bundle.infolist():
                if not info.filename.startswith("snapshots/"):
                    continue
                path = Path(info.filename)
                if path.is_absolute() or ".." in path.parts:
                    raise ValueError("unsafe trusted fixture path")
                bundle.extract(info, fixture)
        snapshots = fixture/"snapshots"
        for name, database, media in CASES:
            logs = output/name
            logs.mkdir()
            state = root/name
            (state/"data").mkdir(parents=True)
            shutil.copy2(snapshots/f"db-{database}.sqlite3", state/"data/db.sqlite3")
            shutil.copytree(snapshots/f"media-{media}", state/"media")
            if name == "old_db_retained_old_paths":
                shutil.copytree(snapshots/"media-old", state/"media", dirs_exist_ok=True)
            expected = {str(path.relative_to(state)): sha(path) for path in sorted(state.rglob("*")) if path.is_file()}
            # SHA manifest is established before intentional corruption/removal/addition.
            if name == "corrupt_original":
                (state/"media/documents/originals/Invoice A renamed.txt").write_bytes(b"incorrect replacement content\n")
            if name == "missing_thumbnail":
                (state/"media/documents/thumbnails/0000001.webp").unlink()
            if name == "orphan_original":
                (state/"media/documents/originals/unreferenced.txt").write_bytes(b"unreferenced original fixture\n")
            manifest = logs/"component-SHA256SUMS"
            manifest.write_text("".join(f"{value}  {path}\n" for path, value in expected.items()))
            inputs = {str(path.relative_to(state)): sha(path) for path in sorted(state.rglob("*")) if path.is_file()}
            (logs/"input-SHA256.json").write_text(json.dumps(inputs, indent=2)+"\n")
            evidence = root/f"{name}-evidence"
            restore = capture([restoreset, "scan-paperless", "--database", state/"data/db.sqlite3",
                               "--originals", state/"media/documents/originals", "--output", evidence], logs, "restoreset")
            findings = json.loads((evidence/"findings.json").read_text()) if (evidence/"findings.json").exists() else None
            if findings is None:
                raise RuntimeError(f"RestoreSet failed collection for {name}")
            checksum = capture(["sha256sum", "-c", manifest.resolve()], logs, "sha256sum", cwd=state)
            repo = root/f"{name}-restic"
            env = dict(os.environ, RESTIC_PASSWORD=secrets.token_urlsafe(24), RESTIC_CACHE_DIR=str(root/"cache"))
            init = capture([restic, "-r", repo, "init"], logs, "restic-init", env=env)
            backup = capture([restic, "-r", repo, "backup", state], logs, "restic-backup", env=env)
            if init["exit_code"] or backup["exit_code"]:
                raise RuntimeError("restic setup failed; inspect raw output")
            check = capture([restic, "-r", repo, "check", "--read-data"], logs, "restic-check", env=env)
            app_state = root/f"{name}-paperless"
            shutil.copytree(state, app_state)
            app = capture([app_python, upstream/"src/manage.py", "document_sanity_checker"], logs,
                          "paperless", cwd=upstream, env=gate.environment(upstream, app_state))
            app_text = (logs/"paperless.stdout.txt").read_text() + (logs/"paperless.stderr.txt").read_text()
            if app["exit_code"] != 0 or "Traceback (most recent call last)" in app_text:
                raise RuntimeError(f"Paperless command failed to execute for {name}; inspect raw logs")
            error_lines = [line for line in app_text.splitlines() if re.search(r"\[ERROR\]", line)]
            warning_lines = [line for line in app_text.splitlines() if re.search(r"\[WARNING\]", line)]
            after = {str(path.relative_to(state)): sha(path) for path in sorted(state.rglob("*")) if path.is_file()}
            if inputs != after:
                raise RuntimeError(f"comparison input mutated by read-only checks: {name}")
            (logs/"restoreset-findings.json").write_text(json.dumps(findings, indent=2)+"\n")
            summary["cases"][name] = {"restoreset": {"exit_code": restore["exit_code"], "status": findings["status"],
                                                       "orphans": len(findings.get("orphan_inventory", []))},
                                     "paperless": {"exit_code": app["exit_code"], "error_lines": error_lines, "warning_lines": warning_lines}, "sha256sum": {"exit_code": checksum["exit_code"]},
                                     "restic_check": {"exit_code": check["exit_code"]}, "inputs_unchanged": inputs == after}
            print(name, summary["cases"][name], flush=True)
    summary["upstream_tracked_diff"] = subprocess.check_output(["git", "diff", "--stat"], cwd=upstream, text=True)
    if summary["upstream_tracked_diff"]:
        raise ValueError("upstream source was modified")
    (output/"results.json").write_text(json.dumps(summary, indent=2)+"\n")
    generate_matrix(output)


def generate_matrix(output):
    lines = ["| Case | RestoreSet referenced originals | Orphan originals | Paperless exit / errors / warnings | sha256sum -c exit | restic check --read-data exit |", "|---|---|---:|---:|---:|---:|"]
    for name, _, _ in CASES:
        directory = output/name
        records = {tool: json.loads((directory/f"{tool}.command.json").read_text()) for tool in ("restoreset", "paperless", "sha256sum", "restic-check")}
        findings = json.loads((directory/"restoreset-findings.json").read_text())
        text = (directory/"restoreset.stdout.txt").read_text()
        labels = {"compatible": "CHECKS PASS", "contradicted": "CONFLICT", "unknown": "UNKNOWN"}
        orphans = len(findings["orphan_inventory"])
        if f"Result: {labels[findings['status']]}" not in text or f"Unreferenced originals: {orphans}" not in text:
            raise ValueError("raw RestoreSet outputs disagree")
        app = (directory/"paperless.stdout.txt").read_text() + (directory/"paperless.stderr.txt").read_text()
        if "Traceback (most recent call last)" in app:
            raise ValueError("Paperless execution failed; no detection matrix can be generated")
        errors = sum(bool(re.search(r"\[ERROR\]", line)) for line in app.splitlines())
        warnings = sum(bool(re.search(r"\[WARNING\]", line)) for line in app.splitlines())
        lines.append(f"| {name} | {findings['status']} / {records['restoreset']['exit_code']} | {orphans} | {records['paperless']['exit_code']} / {errors} / {warnings} | {records['sha256sum']['exit_code']} | {records['restic-check']['exit_code']} |")
    (output/"matrix.md").write_text("\n".join(lines)+"\n")
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", type=Path, required=True)
    p.add_argument("--app-python", type=Path, required=True)
    p.add_argument("--restoreset", type=Path, required=True)
    p.add_argument("--restic", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    run(a.upstream.resolve(), a.app_python.absolute(), a.restoreset.resolve(), a.restic.resolve(), a.output.resolve())
