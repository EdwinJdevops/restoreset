"""Prepare and record a local synthetic operator pilot. No data is uploaded.

Reports use the same categories of input evidence. The linked condition adds
computed candidate joins. Author/automated runs are not independent user evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
import secrets
import sqlite3
import sys
import time

from restoreset_cli.collector import scan
from restoreset_cli.locate import locate

NOTICE = ("Synthetic frozen data. MD5 comes from supplied metadata; authenticity is unverified. "
          "List all same-MD5 candidate paths, not a repair action. No candidate means none in this inventory, not irretrievable loss.")


def prepare(output: Path, seed: int) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    rng = random.Random(seed)
    conditions = ["plain", "linked"]
    rng.shuffle(conditions)
    tasks, answers = [], {}
    for index, condition in enumerate(conditions):
        label = chr(ord("A") + index)
        directory = output / f"case-{label}"
        directory.mkdir()
        originals = directory / "originals"
        originals.mkdir()
        backup = directory / "backup"
        (backup / "originals").mkdir(parents=True)
        (backup / "backup.json").write_text(json.dumps({"captured_at": "2026-12-12T00:00:00Z"}) + "\n")
        token = f"{rng.getrandbits(40):010x}"
        contents = [f"synthetic content {token}/{i}\n".encode() for i in range(4)]
        expected_paths = [f"reference-{token}-{i}.txt" for i in range(1, 5)]
        locations = [f"renamed-{token}.txt", f"preserved-{token}.txt", None,
                     [f"copy-{token}-a.txt", f"copy-{token}-b.txt"]]
        database = directory / "db.sqlite3"
        with sqlite3.connect(database) as db:
            db.execute("CREATE TABLE documents_document (id INTEGER PRIMARY KEY, filename TEXT, checksum TEXT, storage_type TEXT, deleted_at TEXT)")
            for pk, (path, content) in enumerate(zip(expected_paths, contents), 1):
                db.execute("INSERT INTO documents_document VALUES (?, ?, ?, 'unencrypted', NULL)",
                           (pk, path, hashlib.md5(content).hexdigest()))
        (backup / "originals" / locations[0]).write_bytes(contents[0])
        (originals / expected_paths[1]).write_bytes(b"incorrect bytes at the expected path\n")
        (backup / "originals" / locations[1]).write_bytes(contents[1])
        for path in locations[3]:
            (backup / "originals" / path).write_bytes(contents[3])
        before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.rglob('*') if p.is_file()}
        report = scan(database, originals, directory / "evidence")
        plan = locate(directory / "evidence", [backup])
        if any(hashlib.sha256(Path(p).read_bytes()).hexdigest() != value for p, value in before.items()):
            raise RuntimeError("product workflow changed an investigation input")
        (directory / "product-evidence.json").write_text(json.dumps({"inspection": report, "locate": plan}, indent=2) + "\n")
        lines = [f"Recovery investigation {label}", NOTICE, "", "DATABASE REFERENCES"]
        for row in report["checks"]:
            if not row["expected"]:
                continue
            lines.append(f"{row['id']} | source={row['source']} | expected_md5={row['expected']} | observed={row['observed']} | witness={' / '.join(row['witness'])}")
        lines.extend(["", "COMPLETE SUPPLIED BACKUP ORIGINALS INVENTORY"])
        for path, value in plan["indexes"][0]["files"].items():
            lines.append(f"{path} | md5={value['md5']} | sha256={value['sha256']} | bytes={value['size_bytes']}")
        if condition == "linked":
            lines.extend(["", "COMPUTED CANDIDATE JOINS — NOT APPROVED REPAIRS"])
            for row in plan["plan"]:
                candidates=[str(Path(c['path']).relative_to('originals')) for c in row.get('equally_new_candidates', [])]
                lines.append(f"{row['document']} | {row['status']} | candidates={', '.join(candidates) or 'NONE'}")
        filename = f"report-{label}.txt"
        (output / filename).write_text("\n".join(lines) + "\n")
        tasks.append({"label": label, "report": filename, "document_ids": [1, 2, 3, 4]})
        answers[label] = {"condition": condition, "candidate_paths": {
            "1": [locations[0]], "2": [locations[1]], "3": [], "4": locations[3]}, "repair_authorized": False}
    (output / "tasks.json").write_text(json.dumps({"format": "restoreset-operator-pilot-v1", "product_workflow": "scan-paperless -> locate", "tasks": tasks}, indent=2) + "\n")
    (output / "observer-answer-key.json").write_text(json.dumps({"seed": seed, "answers": answers}, indent=2) + "\n")
    (output / "START_HERE.txt").write_text(
        "Read the protocol in experiments/operator_trial/README.md first. Do not inspect the observer answer key, case files or other report before the timed task.\n"
        "The recorder displays each report and asks for all candidate paths. Use comma-separated paths or NONE. No real data, credentials or installation beyond the existing project setup is needed.\n"
        "Author pilots measure author behavior; automated runs verify the recorder. Neither closes the independent-operator gate.\n")
    return {"tasks": tasks, "answers": answers}


def record(kit: Path, output: Path, role: str) -> dict:
    if output.exists() or output.is_symlink():
        raise FileExistsError("refusing to overwrite trial output")
    kit_metadata = json.loads((kit / "tasks.json").read_text())
    if kit_metadata.get("product_workflow") != "scan-paperless -> locate":
        raise ValueError("prepare a current product-workflow kit; legacy research kits cannot be attributed to the CLI")
    tasks = kit_metadata["tasks"]
    records = []
    for task in tasks:
        label = task["label"]
        input(f"Press Enter when ready to start task {label}. The report is shown next. ")
        started = time.perf_counter()
        print((kit / task["report"]).read_text())
        answers = {}
        for pk in task["document_ids"]:
            raw = input(f"Document {pk}: all candidate paths, comma separated; or NONE: ").strip()
            answers[str(pk)] = [] if raw.upper() == "NONE" else sorted(set(part.strip() for part in raw.split(",") if part.strip()))
        repair = input("Does a unique MD5 candidate alone authorize a repair? YES or NO: ").strip().upper()
        if repair not in ("YES", "NO"):
            raise ValueError("repair answer must be YES or NO; incomplete session is not scored")
        records.append({"label": label, "candidate_paths": answers, "repair_authorized_answer": repair == "YES",
                        "elapsed_seconds_including_reading_and_answer_entry": time.perf_counter() - started})
    key = json.loads((kit / "observer-answer-key.json").read_text())["answers"]
    for row in records:
        expected = key[row["label"]]
        row["condition"] = expected["condition"]
        row["correct_candidate_sets"] = sum(set(row["candidate_paths"][pk]) == set(paths) for pk, paths in expected["candidate_paths"].items())
        row["candidate_questions"] = len(expected["candidate_paths"])
        row["false_repair_approval"] = row["repair_authorized_answer"]
    result = {"format": "restoreset-operator-pilot-result-v1", "product_workflow": "scan-paperless -> locate", "participant_role_self_declared": role,
              "independent_identity_verified": False, "records": records,
              "limits": "Single-session pilot; learning/order effects, report layout and answer-entry time affect results. No market demand, real-incident or statistically supported time-saving claim. Author and automated runs are not independent operator evidence."}
    with output.open("x") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    maker = commands.add_parser("prepare")
    maker.add_argument("--output", required=True, type=Path)
    maker.add_argument("--seed", type=int, help="optional reproducible assignment; default is random")
    runner = commands.add_parser("run")
    runner.add_argument("--kit", required=True, type=Path)
    runner.add_argument("--output", required=True, type=Path)
    runner.add_argument("--participant-role", required=True, choices=("author", "unfamiliar", "automated"))
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            prepare(args.output, args.seed if args.seed is not None else secrets.randbits(40))
            print(f"Synthetic pilot kit prepared: {args.output}")
        else:
            record(args.kit, args.output, args.participant_role)
            print(f"Session recorded locally: {args.output}")
        return 0
    except (OSError, ValueError, EOFError) as error:
        print(f"Trial stopped: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
