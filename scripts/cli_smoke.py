"""Exercise the installed console command from outside the checkout."""
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

command = Path(sys.executable).parent / "restoreset"
if not command.is_file():
    raise SystemExit("Install the wheel/package into this interpreter before running the CLI smoke check.")

with tempfile.TemporaryDirectory(prefix="restoreset-installed-") as directory:
    root = Path(directory)
    def run(*args, expected=0):
        result = subprocess.run([str(command), *args], cwd=root, capture_output=True, text=True, timeout=30)
        if result.returncode != expected:
            raise RuntimeError(f"Installed command failed: {args}: {result.returncode}: {result.stderr}")
        return result
    run("--version")
    run("demo", "--output", "evidence")
    result = run("inspect", "evidence/evidence.rl", "--format", "json", expected=1)
    report = json.loads(result.stdout)
    if report["status"] != "contradicted":
        raise RuntimeError("Synthetic conflict was not detected.")
    for name, expected in json.loads((root / "evidence/SHA256SUMS.json").read_text()).items():
        if hashlib.sha256((root / "evidence" / name).read_bytes()).hexdigest() != expected:
            raise RuntimeError("Evidence export digest mismatch.")
    run("inspect", "evidence/evidence.rl", "--format", "html", "--output", "inspection.html", expected=1)
    run("inspect", "missing.rl", expected=2)
    run("demo", "--output", "evidence", expected=2)
    originals = root / "originals"
    originals.mkdir()
    content = b"installed scanner contract\n"
    (originals / "a.txt").write_bytes(content)
    database = root / "database.sqlite3"
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE documents_document (id INTEGER PRIMARY KEY, filename TEXT, checksum TEXT, storage_type TEXT, deleted_at TEXT)")
        db.execute("INSERT INTO documents_document VALUES (1, 'a.txt', ?, 'unencrypted', NULL)", (hashlib.md5(content).hexdigest(),))
    before = database.read_bytes()
    run("scan-paperless", "--database", str(database), "--originals", str(originals), "--output", "matching")
    matching = run("inspect", "matching/evidence.rl", "--format", "json")
    if json.loads(matching.stdout)["status"] != "compatible" or database.read_bytes() != before:
        raise RuntimeError("Installed scanner did not preserve inputs and compute the matching case.")
    for name, expected in json.loads((root / "matching/SHA256SUMS.json").read_text()).items():
        if hashlib.sha256((root / "matching" / name).read_bytes()).hexdigest() != expected:
            raise RuntimeError("Scanner output digest mismatch.")
    (originals / "a.txt").unlink()
    run("scan-paperless", "--database", str(database), "--originals", str(originals), "--output", "missing-original", expected=1)
    if not (root / "missing-original/report.html").is_file():
        raise RuntimeError("A conflict scan must still produce its evidence report.")
    print("Installed CLI smoke passed: entry point, persistent store, scan pass/conflict, unchanged database, JSON/HTML, digests, no-clobber and exit codes.")
