"""Installed terminal interface. It reads evidence and never executes recovery actions."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from importlib.resources import files
from pathlib import Path

from . import __version__
from .collector import MAX_FILE, scan
from .core import build_store, graph_report
from .report import html_report, render
from .locate import locate, text_plan
from .certificates import certify, verify_cert, verify_ledger


def inspect(store: Path, root: str) -> dict:
    if store.is_symlink() or not store.is_file() or store.stat().st_size > MAX_FILE:
        raise ValueError("supply a trusted regular Relate file of at most 64 MiB")
    report = graph_report(store, root)
    report["scope"] = "declared graph comparisons only; inspect each source"
    if not any(check["expected"] != "" for check in report["checks"]):
        raise ValueError("scope has no comparable requirement")
    return report


def demo(output: Path) -> dict:
    if output.exists():
        raise FileExistsError("refusing to overwrite an evidence directory")
    evidence = json.loads(files("restoreset_cli").joinpath("samples/paperless-conflict.json").read_text())
    output.mkdir(parents=True, exist_ok=False)
    store = output / "evidence.rl"
    build_store(store, evidence["nodes"], [tuple(edge) for edge in evidence["edges"]])
    report = inspect(store, "paperless")
    evidence["limits"] = "Synthetic ORM-seeded Paperless v2.20.15 example. " + evidence["limits"]
    evidence["native_graph_sha256"] = hashlib.sha256(store.read_bytes()).hexdigest()
    evidence["native_reference"] = {"paperless": graph_report(store, "paperless")}
    (output / "manifest.json").write_text(json.dumps(evidence, indent=2) + "\n")
    (output / "findings.json").write_text(render(report, "paperless", "json"))
    (output / "report.html").write_text(html_report(report, "paperless"))
    sums = {name: hashlib.sha256((output / name).read_bytes()).hexdigest()
            for name in ("evidence.rl", "manifest.json", "findings.json", "report.html")}
    (output / "SHA256SUMS.json").write_text(json.dumps(sums, indent=2) + "\n")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="restoreset", description="Offline recovery-set evidence inspection. Developer preview; no recovery certification.")
    parser.add_argument("--version", action="version", version=f"restoreset {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    sample = commands.add_parser("demo", help="create a portable synthetic conflict example and offline HTML report")
    sample.add_argument("--output", required=True, type=Path, help="new directory; must not already exist")
    scanner = commands.add_parser("scan-paperless", help="read a frozen supported SQLite backup and original files")
    scanner.add_argument("--database", required=True, type=Path)
    scanner.add_argument("--originals", required=True, type=Path)
    scanner.add_argument("--output", required=True, type=Path, help="new evidence directory")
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
            print(f"Synthetic example created: {args.output.resolve()}\nOpen report.html offline or import manifest.json in the workbench.")
            return 0  # Successful example creation; the intentionally conflicting check is inspected separately.
        if args.command == "scan-paperless":
            report = scan(args.database, args.originals, args.output)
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
