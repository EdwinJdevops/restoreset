"""Capture actual installed release commands on synthetic inputs; never real keys."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    executable = Path(sys.executable).parent / "restoreset"
    records = []
    with tempfile.TemporaryDirectory(prefix="restoreset-release-") as temp:
        root = Path(temp)
        originals = root/"originals";originals.mkdir()
        database = root/"db.sqlite3"
        data = b"release original\n"
        with sqlite3.connect(database) as db:
            db.execute("CREATE TABLE documents_document (id INTEGER PRIMARY KEY, filename TEXT, checksum TEXT, storage_type TEXT, deleted_at TEXT)")
            db.execute("INSERT INTO documents_document VALUES (1, 'missing.txt', ?, 'unencrypted', NULL)", (hashlib.md5(data).hexdigest(),))
        (originals/"unreferenced.txt").write_bytes(b"orphan fixture\n")
        def command(name, args, code=0):
            result = subprocess.run([str(x) for x in args], capture_output=True, text=True, timeout=30)
            (output/f"{name}.stdout.txt").write_text(result.stdout)
            (output/f"{name}.stderr.txt").write_text(result.stderr)
            record = {"name": name, "argv": [str(x) for x in args], "expected_exit": code, "exit_code": result.returncode,
                      "stdout": f"{name}.stdout.txt", "stderr": f"{name}.stderr.txt"}
            records.append(record)
            if result.returncode != code: raise RuntimeError(record)
            return result
        evidence = root/"evidence"
        command("version", [executable, "--version"])
        command("scan", [executable,"scan-paperless","--database",database,"--originals",originals,"--output",evidence], 1)
        command("inspect", [executable,"inspect",evidence/"evidence.rl","--format","json"],1)
        backup = root/"backup";(backup/"originals").mkdir(parents=True)
        (backup/"backup.json").write_text(json.dumps({"captured_at":"2026-12-11T00:00:00Z","originals":"originals"}))
        (backup/"originals/good.txt").write_bytes(data)
        command("locate", [executable,"locate","--evidence",evidence,"--backups",backup])
        (backup/"originals/good.txt").unlink()
        command("locate-absent", [executable,"locate","--evidence",evidence,"--backups",backup],1)
        key=root/"test-key"
        command("keygen", ["ssh-keygen","-q","-t","ed25519","-N","","-f",key])
        allowed=root/"allowed_signers"
        allowed.write_text("test-operator "+Path(str(key)+".pub").read_text())
        first, second = root/"cert-1.json", root/"cert-2.json"
        base=[executable,"certify","--evidence",evidence,"--key",key,"--identity","test-operator","--allowed-signers",allowed]
        command("certify-1", [*base,"--output",first])
        command("certify-2", [*base,"--output",second,"--previous",first])
        command("verify-cert", [executable,"verify-cert",second,"--evidence",evidence,"--allowed-signers",allowed])
        head=hashlib.sha256(second.read_bytes()).hexdigest()
        ledger=[executable,"verify-ledger",first,second,"--allowed-signers",allowed,"--expected-head",head]
        command("verify-ledger",ledger)
        fixtures=output/"fixtures";fixtures.mkdir()
        shutil.copytree(evidence, fixtures/"evidence")
        (backup/"originals/good.txt").write_bytes(data)
        shutil.copytree(backup, fixtures/"backup")
        for source in (first, second, allowed):
            shutil.copy2(source, fixtures/source.name)
        (fixtures/"trusted-head.sha256").write_text(head+"\n")
        value=json.loads(first.read_text());value["payload"]["result"]["status"]="compatible"
        first.write_text(json.dumps(value))
        command("verify-tampered-ledger",ledger,2)
    (output/"commands.json").write_text(json.dumps({"synthetic_only":True,"private_keys_retained":False,"commands":records},indent=2)+"\n")
    print(f"{len(records)} installed commands matched expected exit codes; test private key discarded.")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    run(p.parse_args().output)
