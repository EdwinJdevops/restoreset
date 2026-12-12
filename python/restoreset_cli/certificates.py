"""OpenSSH detached signatures over chained evidence-certificate payloads."""
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import shutil
import tempfile

from .evidence import MAX_EVIDENCE_JSON, read_evidence, read_json
from .files import regular_hashes

NAMESPACE = "restoreset-evidence-v1"
ARTIFACTS = ("evidence.rl", "manifest.json", "findings.json", "report.html", "SHA256SUMS.json")


def require_ssh_keygen():
    if shutil.which("ssh-keygen") is None:
        raise ValueError("ssh-keygen is missing; install OpenSSH client (Debian/Ubuntu: sudo apt-get install openssh-client).")


def canonical(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode() + b"\n"


def execute(args: list[str], data: bytes) -> bytes:
    if shutil.which("ssh-keygen") is None:
        raise ValueError("ssh-keygen is missing; install OpenSSH client (Debian/Ubuntu: sudo apt-get install openssh-client).")
    result = subprocess.run(args, input=data, capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError(f"ssh-keygen failed: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def validate_payload(value: dict) -> None:
    if set(value) != {"schema", "identity", "sequence", "previous_certificate_sha256", "artifacts", "result"} or value["schema"] != NAMESPACE:
        raise ValueError("unsupported certificate payload")
    if not isinstance(value["identity"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.@+\-]{0,127}", value["identity"]):
        raise ValueError("invalid certificate identity")
    if type(value["sequence"]) is not int or value["sequence"] < 1:
        raise ValueError("invalid certificate sequence")
    previous = value["previous_certificate_sha256"]
    if previous is not None and (not isinstance(previous, str) or not re.fullmatch("[0-9a-f]{64}", previous)):
        raise ValueError("invalid predecessor hash")
    artifacts = value["artifacts"]
    if not isinstance(artifacts, dict) or not {"evidence.rl", "manifest.json"}.issubset(artifacts) or set(artifacts) - set(ARTIFACTS):
        raise ValueError("invalid certificate artifact set")
    if any(not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value) for value in artifacts.values()):
        raise ValueError("invalid artifact digest")
    if (value["sequence"] == 1) != (previous is None):
        raise ValueError("genesis and predecessor metadata disagree")


def verify_signature(certificate: Path, allowed_signers: Path) -> dict:
    value = read_json(certificate, MAX_EVIDENCE_JSON)
    if set(value) != {"payload", "signature"} or not isinstance(value["payload"], dict):
        raise ValueError("invalid certificate envelope")
    payload = value["payload"]
    validate_payload(payload)
    signature = base64.b64decode(value["signature"], validate=True)
    with tempfile.TemporaryDirectory(prefix="restoreset-signature-") as directory:
        sig = Path(directory) / "signature"
        sig.write_bytes(signature)
        execute(["ssh-keygen", "-Y", "verify", "-f", str(allowed_signers.resolve()), "-I", payload["identity"],
                 "-n", NAMESPACE, "-s", str(sig)], canonical(payload))
    return payload


def certify(evidence: Path, key: Path, identity: str, allowed_signers: Path, output: Path, previous: Path | None = None) -> dict:
    require_ssh_keygen()
    if output.exists() or output.is_symlink():
        raise FileExistsError("refusing to overwrite certificate")
    _, report, directory = read_evidence(evidence)
    if output.resolve().is_relative_to(directory.resolve()):
        raise ValueError("certificate output must be outside the evidence directory")
    parent = verify_signature(previous, allowed_signers) if previous else None
    artifacts = {name: regular_hashes(directory / name)[1] for name in ARTIFACTS if (directory / name).exists()}
    payload = {"schema": NAMESPACE, "identity": identity, "sequence": parent["sequence"] + 1 if parent else 1,
               "previous_certificate_sha256": regular_hashes(previous)[1] if previous else None,
               "artifacts": artifacts, "result": report}
    validate_payload(payload)
    signature = execute(["ssh-keygen", "-Y", "sign", "-f", str(key.resolve()), "-n", NAMESPACE, "-"], canonical(payload))
    envelope = {"payload": payload, "signature": base64.b64encode(signature).decode()}
    with tempfile.TemporaryDirectory(prefix="restoreset-cert-") as temp:
        candidate = Path(temp) / "certificate.json"
        candidate.write_bytes(canonical(envelope))
        verify_signature(candidate, allowed_signers)
    # Notice ordinary concurrent evidence edits before emitting a signed statement.
    if artifacts != {name: regular_hashes(directory / name)[1] for name in artifacts}:
        raise ValueError("evidence changed during signing")
    with output.open("xb") as handle:
        handle.write(canonical(envelope))
    return {"certificate_sha256": regular_hashes(output)[1], "sequence": payload["sequence"], "result": report["status"]}


def verify_cert(certificate: Path, allowed_signers: Path, evidence: Path) -> dict:
    require_ssh_keygen()
    payload = verify_signature(certificate, allowed_signers)
    _, report, directory = read_evidence(evidence)
    for name, expected in payload["artifacts"].items():
        if regular_hashes(directory / name)[1] != expected:
            raise ValueError(f"certificate artifact mismatch: {name}")
    if payload["result"] != report:
        raise ValueError("signed result differs from persisted graph result")
    return {"verified": True, "certificate_sha256": regular_hashes(certificate)[1], "sequence": payload["sequence"]}


def verify_ledger(certificates: list[Path], allowed_signers: Path, expected_head: str) -> dict:
    require_ssh_keygen()
    if not 1 <= len(certificates) <= 256 or not re.fullmatch("[0-9a-f]{64}", expected_head):
        raise ValueError("supply 1–256 ordered certificates and a trusted SHA-256 head")
    previous = None
    for sequence, certificate in enumerate(certificates, 1):
        payload = verify_signature(certificate, allowed_signers)
        if payload["sequence"] != sequence or payload["previous_certificate_sha256"] != previous:
            raise ValueError("ledger order, predecessor or genesis mismatch")
        previous = regular_hashes(certificate)[1]
    if previous != expected_head:
        raise ValueError("ledger head differs from trusted expected head (possible truncation)")
    return {"verified": True, "certificates": len(certificates), "head_sha256": previous}
