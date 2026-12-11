"""Human, JSON and script-free HTML presentations of computed evidence."""
from __future__ import annotations

import html
import json

LABELS = {"compatible": "CHECKS PASS", "contradicted": "CONFLICT", "unknown": "UNKNOWN"}
LIMITS = "Declared comparisons only. No recovery guarantee, authenticated attestation or automatic repair."


def text_report(report: dict, root: str) -> str:
    checks = [row for row in report["checks"] if row["expected"] != ""]
    lines = ["RestoreSet | offline recovery evidence", f"Scope: {root}", f"Result: {LABELS[report['status']]}", LIMITS, ""]
    for check in checks:
        lines.extend([f"{LABELS[check['status']]}  {check['id']}", f"  required: {check['expected']}",
                      f"  observed: {check['observed'] if check['known'] else 'unknown / withheld'}",
                      f"  source:   {check['source']}", f"  witness:  {' / '.join(check['witness'])}", ""])
    if "orphan_inventory" in report:
        lines.append(f"Unreferenced originals: {len(report['orphan_inventory'])}")
        lines.extend(f"  {item['path']}  sha256={item['sha256']}" for item in report['orphan_inventory'])
    return "\n".join(lines).rstrip() + "\n"


def html_report(report: dict, root: str) -> str:
    esc = lambda value: html.escape(str(value), quote=True)
    cards = []
    for check in report["checks"]:
        if check["expected"] == "":
            continue
        cards.append(f"<article><p class='status'>{esc(LABELS[check['status']])}</p><h2>{esc(check['id'])}</h2>"
                     f"<p>{esc(check['source'])}</p><dl><dt>Required</dt><dd>{esc(check['expected'])}</dd>"
                     f"<dt>Observed</dt><dd>{esc(check['observed'] if check['known'] else 'unknown / withheld')}</dd>"
                     f"<dt>Witness</dt><dd>{esc(' / '.join(check['witness']))}</dd></dl></article>")
    if "orphan_inventory" in report:
        orphans = report["orphan_inventory"]
        cards.append(f"<article><h2>Unreferenced originals: {len(orphans)}</h2>" +
                     "".join(f"<p>{esc(item['path'])}</p><code>{esc(item['sha256'])}</code>" for item in orphans) + "</article>")
    return ("<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\">"
            "<title>RestoreSet evidence report</title><style>body{font:16px/1.6 system-ui;background:#edf1f5;color:#172334;margin:0}"
            "main{max-width:900px;margin:auto;padding:32px 20px}h1{font-size:2rem;margin:8px 0}article{background:white;border:1px solid #cdd6df;"
            "border-radius:8px;padding:20px;margin:20px 0}h2{font-size:1.15rem}.status{font-weight:700;letter-spacing:.08em}"
            "dt{font-weight:650}dd{margin:4px 0 16px;font:14px/1.7 ui-monospace,monospace;overflow-wrap:anywhere}"
            "p{overflow-wrap:anywhere}@media print{body{background:white}article{break-inside:avoid}}</style><main>"
            f"<p>RESTORESET / OFFLINE EVIDENCE</p><h1>{esc(LABELS[report['status']])}</h1><p>Scope: {esc(root)}</p>"
            f"<p>{esc(LIMITS)} This report was computed from a supplied Relate store; it performs no live checks.</p>"
            + "".join(cards) + "</main></html>\n")


def render(report: dict, root: str, format: str) -> str:
    if format == "json":
        return json.dumps({"format": "restoreset-inspection-v1", "root": root, **report, "limits": LIMITS}, indent=2) + "\n"
    return html_report(report, root) if format == "html" else text_report(report, root)
