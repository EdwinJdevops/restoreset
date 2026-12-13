"""Installed terminal interface. It reads evidence and never executes recovery actions."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from . import __version__
from .demo import demo
from .collector import MAX_FILE, scan
from .exporter import scan_export
from .core import graph_report
from .report import html_report, render
from .locate import locate, text_plan
from .certificates import certify, verify_cert, verify_ledger


def inspect(store: Path, root: str) -> dict:
    if store.is_symlink() or not store.is_file() or store.stat().st_size > MAX_FILE:
        raise ValueError("supply a trusted regular Relate file of at most 64 MiB")
    report = graph_report(store, root)
    if not any(check["expected"] != "" for check in report["checks"]):
        raise ValueError("scope has no comparable requirement")
    return report



def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="restoreset", description="Offline recovery-set evidence inspection for Paperless-ngx backups.")
    parser.add_argument("--version", action="version", version=f"restoreset {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    sample = commands.add_parser("demo", help="write 12 SQLite document rows, original files and evidence.rl")
    sample.add_argument("--output", required=True, type=Path, help="new directory; must not already exist")
    scanner = commands.add_parser("scan-paperless", help="read Paperless SQLite rows and original-file MD5 values")
    scanner.add_argument("--database", required=True, type=Path)
    scanner.add_argument("--originals", required=True, type=Path)
    scanner.add_argument("--output", required=True, type=Path, help="new evidence directory")
    scanner.add_argument("--profile", choices=("standard", "large"), default="standard", help="standard: 124 documents; large: 1024 documents (native only)")
    exporter = commands.add_parser("scan-export", help="read a frozen non-split Paperless 2.20.15 or 3.6.0 export folder")
    exporter.add_argument("--export", required=True, type=Path)
    exporter.add_argument("--output", required=True, type=Path, help="new evidence directory outside the export")
    exporter.add_argument("--profile", choices=("standard", "large"), default="standard")
    reader = commands.add_parser("inspect", help="query a persisted evidence store read-only")
    reader.add_argument("store", type=Path)
    reader.add_argument("--root", default="paperless")
    reader.add_argument("--format", choices=("text", "json", "html"), default="text")
    reader.add_argument("--output", type=Path, help="new report file; default is stdout")
    finder = commands.add_parser("locate", help="print a read-only matching-copy plan")
    finder.add_argument("--evidence", required=True, type=Path)
    finder.add_argument("--backups", required=True, type=Path, nargs="+")
    finder.add_argument("--format", choices=("text", "json"), default="text")
    signer = commands.add_parser("certify", help="sign evidence bytes and link a predecessor certificate")
    signer.add_argument("--evidence", required=True, type=Path)
    signer.add_argument("--key", required=True, type=Path)
    signer.add_argument("--identity", required=True)
    signer.add_argument("--allowed-signers", required=True, type=Path)
    signer.add_argument("--output", required=True, type=Path)
    signer.add_argument("--previous", type=Path)
    verifier = commands.add_parser("verify-cert", help="verify an allowed signature and bound evidence")
    verifier.add_argument("certificate", type=Path)
    verifier.add_argument("--evidence", required=True, type=Path)
    verifier.add_argument("--allowed-signers", required=True, type=Path)
    ledger = commands.add_parser("verify-ledger", help="verify an ordered signature chain against a trusted head")
    ledger.add_argument("certificates", type=Path, nargs="+")
    ledger.add_argument("--allowed-signers", required=True, type=Path)
    ledger.add_argument("--expected-head", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "locate":
            result = locate(args.evidence, args.backups)
            print(json.dumps(result, indent=2) if args.format == "json" else text_plan(result), end="\n")
            return 0 if all(item["status"] == "candidate" for item in result["plan"]) else 1
        if args.command == "certify":
            print(json.dumps(certify(args.evidence, args.key, args.identity, args.allowed_signers, args.output, args.previous), indent=2))
            return 0
        if args.command == "verify-cert":
            print(json.dumps(verify_cert(args.certificate, args.allowed_signers, args.evidence), indent=2))
            return 0
        if args.command == "verify-ledger":
            print(json.dumps(verify_ledger(args.certificates, args.allowed_signers, args.expected_head), indent=2))
            return 0
        if args.command == "demo":
            report = demo(args.output)
            print(render(report, "paperless", "text"), end="")
            print(f"12-document example created: {args.output.resolve()}\nOpen report.html or import manifest.json in the workbench.")
            return 0  # Successful example creation; the intentionally conflicting check is inspected separately.
        if args.command in ("scan-paperless", "scan-export"):
            report = (scan(args.database, args.originals, args.output, args.profile) if args.command == "scan-paperless"
                      else scan_export(args.export, args.output, args.profile))
            (args.output / "report.html").write_text(html_report(report, "paperless"))
            sums_path = args.output / "SHA256SUMS.json"
            sums = json.loads(sums_path.read_text())
            sums["report.html"] = hashlib.sha256((args.output / "report.html").read_bytes()).hexdigest()
            sums_path.write_text(json.dumps(sums, indent=2) + "\n")
            print(render(report, "paperless", "text"), end="")
            print(f"Evidence written: {args.output.resolve()}")
        else:
            report = inspect(args.store, args.root)
            content = render(report, args.root, args.format)
            if args.output:
                with args.output.open("x") as handle:
                    handle.write(content)
            else:
                print(content, end="")
        return 0 if report["status"] == "compatible" else 1
    except (OSError, ValueError) as error:
        print(f"restoreset: {error}", file=sys.stderr)
        return 2
    except Exception as error:
        print(f"restoreset: inspection stopped ({type(error).__name__}): {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
