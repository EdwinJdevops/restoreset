"""Three-application recovery experiment with a genuinely shared local file."""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from restoreset import (SCHEMA, baseline_report, build_store, digest, graph_report,
                        object_path)

APPS = ("invoices", "receipts", "catalog")
INVOICE = b"shared invoice version 2\n"
PRODUCT = b"product specification version 2\n"


def create_bundle(directory: Path, case: str) -> None:
    if case not in ("compatible", "shared_corruption", "unknown_inventory", "changed_dependency"):
        raise ValueError("unknown multi-application case")
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "objects").mkdir()
    (directory / "objects" / "invoice.txt").write_bytes(
        b"shared invoice version 1\n" if case in ("shared_corruption", "changed_dependency") else INVOICE
    )
    (directory / "objects" / "product.txt").write_bytes(PRODUCT)
    for app in APPS:
        needs_product = app == "catalog" or (app == "receipts" and case == "changed_dependency")
        relative, content = ("product.txt", PRODUCT) if needs_product else ("invoice.txt", INVOICE)
        with sqlite3.connect(directory / f"{app}.sqlite") as db:
            db.execute("CREATE TABLE metadata (schema_version TEXT NOT NULL)")
            db.execute("INSERT INTO metadata VALUES (?)", (SCHEMA,))
            db.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, path TEXT NOT NULL, sha256 TEXT NOT NULL)")
            db.execute("INSERT INTO documents VALUES (1, ?, ?)", (relative, digest(content)))


def import_bundle(directory: Path, withhold: frozenset[str] = frozenset()) -> tuple[list[dict], list[tuple[str, str]]]:
    nodes = {"bundle": dict(id="bundle", expected="", observed="", known=True, source="declared application scopes")}
    edges = []
    for app in APPS:
        database = directory / f"{app}.sqlite"
        if database.is_symlink() or not database.is_file():
            raise ValueError("regular snapshot required")
        with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
            schemas = db.execute("SELECT schema_version FROM metadata").fetchall()
            if len(schemas) != 1:
                raise ValueError("one schema record required")
            documents = db.execute("SELECT path, sha256 FROM documents ORDER BY id").fetchall()
        db_id = f"database:{app}"
        nodes[app] = dict(id=app, expected="", observed="", known=True, source=f"declared scope: {app}")
        nodes[db_id] = dict(id=db_id, expected=SCHEMA, observed=str(schemas[0][0]), known=True,
                            source=f"{database.name}:metadata.schema_version")
        edges.extend([("bundle", app), (app, db_id)])
        for relative, expected in documents:
            path = object_path(directory, relative)
            if not isinstance(expected, str) or len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
                raise ValueError("expected SHA-256 digest")
            if path.exists() and not path.is_file():
                raise ValueError("regular file required")
            known = relative not in withhold
            observed = (digest(path.read_bytes()) if path.is_file() else "absent") if known else "withheld"
            # Deduplicate the SAME path/requirement, never distinct required versions.
            key = f"object:{relative}:{expected}"
            node = dict(id=key, expected=expected, observed=observed, known=known,
                        source=f"objects/{relative}; expected from database document reference")
            if key in nodes and nodes[key] != node:
                raise ValueError("inconsistent observation during import")
            nodes[key] = node
            edge = (db_id, key)
            if edge not in edges:
                edges.append(edge)
    return list(nodes.values()), edges


def application_read(directory: Path, app: str) -> bool:
    """Exercise each controlled app's read contract without consulting the graph."""
    if app not in APPS:
        raise ValueError("unknown application")
    with sqlite3.connect((directory / f"{app}.sqlite").resolve().as_uri() + "?mode=ro", uri=True) as db:
        if db.execute("SELECT schema_version FROM metadata").fetchone()[0] != SCHEMA:
            return False
        for relative, required in db.execute("SELECT path, sha256 FROM documents"):
            try:
                content = (directory / "objects" / relative).read_bytes()
            except FileNotFoundError:
                return False
            if digest(content) != required:
                return False
    return True


def experiment(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    results = {}
    for case in ("compatible", "shared_corruption", "unknown_inventory", "changed_dependency"):
        directory = output / case
        create_bundle(directory, case)
        withheld = frozenset({"invoice.txt"}) if case == "unknown_inventory" else frozenset()
        nodes, edges = import_bundle(directory, withheld)
        store = directory / "evidence.rl"
        build_store(store, nodes, edges)
        apps = {}
        for app in APPS:
            report = graph_report(store, app)
            report["baseline_agrees"] = report["checks"] == baseline_report(nodes, edges, app)
            report["application_read"] = application_read(directory, app)
            apps[app] = report
        results[case] = {"apps": apps, "graph_sha256": digest(store.read_bytes()),
                         "input_sha256": {str(p.relative_to(directory)): digest(p.read_bytes())
                                          for p in sorted(directory.rglob('*')) if p.is_file() and p.suffix != '.rl'},
                         "scope": "controlled local SQLite/file read contracts, not a production restore"}
    (output / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    results = experiment(args.output)
    for case, result in results.items():
        print(case + ': ' + ', '.join(f"{app}={r['status']}" for app, r in result['apps'].items()))


if __name__ == '__main__':
    main()
