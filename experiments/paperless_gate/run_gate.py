"""Rerun the recovery decision gate on unpatched Paperless-ngx v2.20.15."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

PIN = "05e48b23166df7c7afe6f329b460b0511a89496c"
HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent


def checksum(path: Path, algorithm: str = "sha256") -> str:
    return hashlib.new(algorithm, path.read_bytes()).hexdigest()


def readonly(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def environment(upstream: Path, state: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PAPERLESS_") and k != "DJANGO_SETTINGS_MODULE"}
    for name in ("data", "media", "consume"):
        (state / name).mkdir(parents=True, exist_ok=True)
    env.update({"PYTHONPATH": str(upstream / "src"), "DJANGO_SETTINGS_MODULE": "paperless.settings",
                "PAPERLESS_DATA_DIR": str(state / "data"), "PAPERLESS_MEDIA_ROOT": str(state / "media"),
                "PAPERLESS_CONSUMPTION_DIR": str(state / "consume"), "PAPERLESS_DISABLE_DBHANDLER": "true",
                "PAPERLESS_CACHE_BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                "PAPERLESS_ENABLE_NLTK": "false", "PAPERLESS_FILENAME_FORMAT": "{title}"})
    return env


def application_worker(action: str, result_path: Path) -> None:
    import logging
    import django
    django.setup()
    from django.conf import settings
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.test import Client, override_settings
    from documents.models import Document
    from documents.sanity_checker import check_sanity
    from PIL import Image

    for directory in (settings.ORIGINALS_DIR, settings.ARCHIVE_DIR, settings.THUMBNAIL_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    def add_document(pk: int, title: str, filename: str, content: bytes) -> None:
        doc = Document.objects.create(pk=pk, title=title, content=content.decode(),
                                      checksum=hashlib.md5(content).hexdigest(), mime_type="text/plain",
                                      owner=User.objects.get(username="gate-operator"))
        # Seed storage metadata without invoking ingestion/OCR, which is out of scope.
        Document.objects.filter(pk=pk).update(filename=filename)
        doc.refresh_from_db()
        doc.source_path.write_bytes(content)
        Image.new("RGB", (16, 16), "white").save(doc.thumbnail_path, "WEBP")

    if action == "seed":
        call_command("migrate", interactive=False, verbosity=0)
        user = User.objects.create(username="gate-operator", is_superuser=True, is_staff=True)
        user.set_unusable_password()
        user.save(update_fields=["password"])
        add_document(1, "Invoice A", "invoice-a.txt", b"invoice A: amount 10\n")
    elif action == "advance":
        doc = Document.objects.get(pk=1)
        old_name = doc.filename
        doc.title = "Invoice A renamed"
        doc.save()  # Invoke the actual Paperless filename-change signal.
        doc.refresh_from_db()
        require(doc.filename != old_name and doc.source_path.is_file(), "real application rename not observed")
        add_document(2, "Invoice B", "invoice-b.txt", b"invoice B: amount 20\n")

    documents = [{"id": d.pk, "filename": d.filename, "checksum": d.checksum,
                  "thumbnail": str(d.thumbnail_path.relative_to(settings.MEDIA_ROOT))}
                 for d in Document.global_objects.order_by("pk")]
    result = {"documents": documents}
    if action == "probe":
        captured = []
        class Capture(logging.Handler):
            def emit(self, record):
                captured.append({"level": record.levelname, "message": record.getMessage()})
        logger = logging.getLogger("paperless.sanity_checker")
        handler = Capture()
        logger.addHandler(handler)
        try:
            messages = check_sanity(progress=False, scheduled=False)
            messages.log_messages()
        finally:
            logger.removeHandler(handler)
        result["builtin"] = {"has_error": messages.has_error, "has_warning": messages.has_warning,
                             "messages": captured}
        client = Client()
        client.force_login(User.objects.get(username="gate-operator"))
        responses = {}
        with override_settings(ALLOWED_HOSTS=["testserver"]):
            for pk in (1, 2):
                responses[str(pk)] = {}
                for endpoint in ("download", "thumb"):
                    response = client.get(f"/api/documents/{pk}/{endpoint}/")
                    body = b"".join(response.streaming_content) if response.streaming else response.content
                    responses[str(pk)][endpoint] = {"status": response.status_code, "md5": hashlib.md5(body).hexdigest(),
                                                       "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
                    response.close()
        result["responses"] = responses
    result_path.write_text(json.dumps(result, indent=2) + "\n")


def probe(upstream: Path, state: Path, action: str) -> dict:
    result_path = state / f"{action}.json"
    process = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", action, "--result", str(result_path)],
                             cwd=upstream, env=environment(upstream, state), capture_output=True, text=True, timeout=180)
    (state / f"{action}.stdout.txt").write_text(process.stdout)
    (state / f"{action}.stderr.txt").write_text(process.stderr)
    require(process.returncode == 0, f"Paperless {action} failed; inspect {state / (action + '.stderr.txt')}")
    return json.loads(result_path.read_text())


def migrations(database: Path) -> str:
    with readonly(database) as db:
        rows = db.execute("SELECT app, name FROM django_migrations ORDER BY app, name").fetchall()
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def original_path(state: Path, filename: str) -> Path:
    root = (state / "media/documents/originals").resolve()
    raw = root / filename
    require(not raw.is_symlink(), "symlink input is outside this experiment")
    path = raw.resolve()
    require(path.is_relative_to(root), "original outside fixture")
    return path


def graph_model(state: Path, expected_migrations: str):
    database = state / "data/db.sqlite3"
    nodes = [dict(id="bundle", expected="", observed="", known=True, source="declared recovery scope"),
             dict(id="paperless", expected="", observed="", known=True, source="Paperless original-file scope"),
             dict(id="database", expected=expected_migrations, observed=migrations(database), known=True,
                  source="db.sqlite3:django_migrations")]
    edges = [("bundle", "paperless"), ("paperless", "database")]
    with readonly(database) as db:
        rows = db.execute("SELECT id, filename, checksum FROM documents_document ORDER BY id").fetchall()
    for pk, filename, expected in rows:
        path = original_path(state, filename)
        node_id = f"document:{pk}:{filename}"
        nodes.append(dict(id=node_id, expected=expected, observed=checksum(path, "md5") if path.is_file() else "absent",
                          known=True, source=f"db.sqlite3:documents_document:id={pk} -> originals/{filename}"))
        edges.append(("database", node_id))
    return nodes, edges


def plain_check(state: Path) -> dict:
    failed = []
    with readonly(state / "data/db.sqlite3") as db:
        for pk, filename, expected in db.execute("SELECT id, filename, checksum FROM documents_document ORDER BY id"):
            path = state / "media/documents/originals" / filename
            if not path.is_file() or hashlib.md5(path.read_bytes()).hexdigest() != expected:
                failed.append(pk)
    return {"status": "contradicted" if failed else "compatible", "failed_document_ids": failed}


def run(upstream: Path, output: Path) -> None:
    sys.path.insert(0, str(PROJECT / "native"))
    from restoreset import build_store, graph_report
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=upstream, text=True).strip()
    require(revision == PIN, "upstream revision does not match the protocol")
    output.mkdir(parents=True, exist_ok=False)
    live, snapshots = output / "live", output / "snapshots"
    snapshots.mkdir()
    old = probe(upstream, live, "seed")
    def capture(name):
        with readonly(live / "data/db.sqlite3") as reader, sqlite3.connect(snapshots / f"db-{name}.sqlite3") as writer:
            reader.backup(writer)
        shutil.copytree(live / "media", snapshots / f"media-{name}")
    capture("old")
    newer = probe(upstream, live, "advance")
    capture("new")
    expected_migrations = migrations(snapshots / "db-new.sqlite3")
    target = {str(d["id"]): d["checksum"] for d in newer["documents"]}
    cases = [("old_db_old_media", "old", "old"), ("old_db_new_media", "old", "new"),
             ("new_db_old_media", "new", "old"), ("new_db_new_media", "new", "new"),
             ("old_db_retained_old_paths", "old", "new"), ("corrupt_original", "new", "new"),
             ("missing_thumbnail", "new", "new")]
    results = {}
    for name, database_version, media_version in cases:
        state = output / "cases" / name
        (state / "data").mkdir(parents=True)
        shutil.copy2(snapshots / f"db-{database_version}.sqlite3", state / "data/db.sqlite3")
        shutil.copytree(snapshots / f"media-{media_version}", state / "media")
        if name == "old_db_retained_old_paths":
            shutil.copytree(snapshots / "media-old", state / "media", dirs_exist_ok=True)
        if name == "corrupt_original":
            original_path(state, newer["documents"][0]["filename"]).write_bytes(b"incorrect replacement content\n")
        if name == "missing_thumbnail":
            (state / "media" / newer["documents"][0]["thumbnail"]).unlink()
        before = {str(p.relative_to(state)): checksum(p) for p in sorted(state.rglob("*")) if p.is_file()}
        observed = probe(upstream, state, "probe")
        nodes, edges = graph_model(state, expected_migrations)
        build_store(state / "evidence.rl", nodes, edges)
        graph = graph_report(state / "evidence.rl", "paperless")
        baseline = plain_check(state)
        stored = {str(d["id"]): d["checksum"] for d in observed["documents"]}
        original_ok = all(observed["responses"][pk]["download"]["status"] == 200 and
                          observed["responses"][pk]["download"]["md5"] == expected for pk, expected in stored.items())
        recovered = [pk for pk, expected in target.items() if observed["responses"][pk]["download"]["status"] == 200 and
                     observed["responses"][pk]["download"]["md5"] == expected]
        result = {"builtin": observed["builtin"], "downloads": observed["responses"], "graph": graph, "plain": baseline,
                  "stored_document_integrity": original_ok,
                  "newer_target": {"recovered_ids": recovered, "required_ids": list(target), "complete": len(recovered) == len(target)},
                  "input_sha256": before, "graph_sha256": checksum(state / "evidence.rl")}
        results[name] = result
        print(f"{name}: graph={graph['status']}, plain={baseline['status']}, builtin_error={observed['builtin']['has_error']}, "
              f"builtin_warning={observed['builtin']['has_warning']}, stored_integrity={original_ok}, newer_target={len(recovered)}/{len(target)}", flush=True)
    for name, result in results.items():
        require(result["graph"]["status"] == result["plain"]["status"], f"graph/baseline disagreement: {name}")
        require((result["graph"]["status"] == "compatible") == result["stored_document_integrity"], f"download-integrity disagreement: {name}")
    for name in ("old_db_old_media", "new_db_new_media"):
        require(not results[name]["builtin"]["has_error"], f"positive control failed: {name}")
    require(results["old_db_retained_old_paths"]["builtin"]["has_warning"] and
            results["old_db_retained_old_paths"]["graph"]["status"] == "compatible" and
            not results["old_db_retained_old_paths"]["newer_target"]["complete"], "retained-path negative control failed")
    require(results["missing_thumbnail"]["builtin"]["has_error"] and
            results["missing_thumbnail"]["graph"]["status"] == "compatible" and
            results["missing_thumbnail"]["downloads"]["1"]["thumb"]["status"] == 404, "thumbnail negative control failed")
    require(results["corrupt_original"]["downloads"]["1"]["download"]["status"] == 200 and
            not results["corrupt_original"]["stored_document_integrity"], "corruption negative control failed")
    freeze = subprocess.check_output(["uv", "pip", "freeze", "--python", sys.executable], text=True)
    metadata = {"upstream_commit": revision, "tag": "v2.20.15", "python": sys.version,
                "source_sha256": {p: checksum(upstream / p) for p in ("uv.lock", "pyproject.toml", "src/documents/models.py",
                                                                            "src/documents/sanity_checker.py", "src/documents/views.py")},
                "upstream_diff": subprocess.check_output(["git", "diff", "--stat"], cwd=upstream, text=True),
                "runner_sha256": checksum(Path(__file__)), "dependencies": freeze,
                "scope": "unpatched application; synthetic ORM-seeded data; SQLite; no OCR, PostgreSQL or production deployment"}
    verdict = {"scoped_technical_gate": "passed", "detection_advantage_over_plain": False,
               "customer_demand_established": False, "originality_established": False,
               "decision": "NO-GO for feature expansion on the current differentiation claim"}
    (output / "results.json").write_text(json.dumps({"metadata": metadata, "old_state": old, "new_state": newer,
                                                    "cases": results, "verdict": verdict}, indent=2) + "\n")
    print(verdict["decision"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker", choices=("seed", "advance", "probe"))
    parser.add_argument("--result", type=Path)
    args = parser.parse_args()
    if args.worker:
        require(args.result is not None, "worker requires --result")
        application_worker(args.worker, args.result)
    else:
        require(args.upstream is not None and args.output is not None, "provide --upstream and --output")
        run(args.upstream.resolve(), args.output.resolve())
