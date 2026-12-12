"""Local recovery-bundle experiment. No production restore or remote calls."""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path

import relate

SCHEMA = "2"
CASES = ("compatible", "wrong_blob", "missing_blob", "unknown_inventory", "wrong_schema")
REACHABLE = """
MATCH p=(root:Artifact {id:$root})-[:REQUIRES*1..16]->(a:Artifact)
RETURN a.id AS id, a.expected AS expected, a.observed AS observed,
       a.known AS known, a.source AS source,
       [n IN nodes(p) | n.id] AS witness,
       CASE WHEN a.known = false THEN 'unknown'
            WHEN a.expected = a.observed THEN 'compatible'
            ELSE 'contradicted' END AS status
ORDER BY id, witness
"""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fixture(directory: Path, case: str) -> None:
    """Generate a controlled SQLite snapshot plus a file bundle, exclusively."""
    if case not in CASES:
        raise ValueError("unrecognised fixture")
    directory.mkdir(parents=True, exist_ok=False)
    objects = directory / "objects"
    objects.mkdir()
    content = b"invoice revision 2\n"
    if case != "missing_blob":
        (objects / "invoice.txt").write_bytes(
            b"invoice revision 1\n" if case == "wrong_blob" else content
        )
    with sqlite3.connect(directory / "snapshot.sqlite") as db:
        db.execute("CREATE TABLE metadata (schema_version TEXT NOT NULL)")
        db.execute("INSERT INTO metadata VALUES (?)", ("1" if case == "wrong_schema" else SCHEMA,))
        db.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, path TEXT NOT NULL, sha256 TEXT NOT NULL)")
        db.execute("INSERT INTO documents VALUES (1, ?, ?)", ("invoice.txt", digest(content)))


def object_path(directory: Path, relative: str) -> Path:
    """Only flat names in this prototype; reject traversal and symlink inputs."""
    if not relative or Path(relative).name != relative or relative in (".", "..") or "\\" in relative:
        raise ValueError("object name must be a flat relative filename")
    path = directory / "objects" / relative
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("symlink objects are unsupported")
    return path


def read_model(directory: Path, inventory: bool = True) -> tuple[list[dict], list[tuple[str, str]]]:
    """Read actual artifacts. This narrow importer requires our fixture schema."""
    snapshot = directory / "snapshot.sqlite"
    if snapshot.is_symlink() or not snapshot.is_file():
        raise ValueError("a regular SQLite snapshot is required")
    with sqlite3.connect(snapshot.resolve().as_uri() + "?mode=ro", uri=True) as db:
        schema_rows = db.execute("SELECT schema_version FROM metadata").fetchall()
        if len(schema_rows) != 1:
            raise ValueError("exactly one schema-version record is required")
        documents = db.execute("SELECT id, path, sha256 FROM documents ORDER BY id").fetchall()
    nodes = [dict(id="bundle", expected="", observed="", known=True, source="declared application contract"),
             dict(id="database", expected=SCHEMA, observed=str(schema_rows[0][0]), known=True,
                  source="snapshot.sqlite:metadata.schema_version")]
    edges = [("bundle", "database")]
    for document_id, relative, expected in documents:
        path = object_path(directory, relative)
        if not isinstance(expected, str) or len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
            raise ValueError("expected a lowercase SHA-256 digest")
        if path.exists() and not path.is_file():
            raise ValueError("object must be a regular file")
        observed = digest(path.read_bytes()) if inventory and path.is_file() else "absent"
        node_id = f"document:{document_id}:{relative}"
        nodes.append(dict(id=node_id, expected=expected, observed=observed if inventory else "withheld",
                          known=inventory, source=f"snapshot.sqlite:documents:{document_id} -> objects/{relative}"))
        edges.append(("database", node_id))
    return nodes, edges


def validate_model(nodes: list[dict], edges: list[tuple[str, str]]) -> None:
    if len(nodes) > 1028 or len(edges) > 2048:
        raise ValueError("native graph exceeds 1028 nodes or 2048 edges")
    for node in nodes:
        if type(node.get("known")) is not bool:
            raise ValueError("known must be an explicit boolean")
        for field in ("id", "expected", "observed", "source"):
            if not isinstance(node.get(field), str):
                raise ValueError(f"{field} must be a string")
    ids = [n["id"] for n in nodes]
    if len(ids) != len(set(ids)) or "bundle" not in ids:
        raise ValueError("unique IDs and a bundle root are required")
    adjacency = {node_id: [] for node_id in ids}
    if len(edges) != len(set(edges)):
        raise ValueError("duplicate edges")
    for a, b in edges:
        if a not in adjacency or b not in adjacency:
            raise ValueError("dangling dependency")
        adjacency[a].append(b)
    reached = set()
    visits = 0
    def visit(node_id: str, ancestors: frozenset[str], depth: int) -> None:
        nonlocal visits
        visits += 1
        if visits > 20000:
            raise ValueError("native graph traversal exceeds 20000 visits")
        if node_id in ancestors or depth > 16:
            raise ValueError("cycles and paths beyond 16 edges are unsupported")
        reached.add(node_id)
        for child in adjacency[node_id]:
            visit(child, ancestors | {node_id}, depth + 1)
    visit("bundle", frozenset(), 0)
    if reached != set(ids) or not adjacency["bundle"]:
        raise ValueError("empty or disconnected dependency contract")


def build_store(store: Path, nodes: list[dict], edges: list[tuple[str, str]]) -> None:
    validate_model(nodes, edges)
    if store.exists():
        raise FileExistsError("refusing to overwrite a graph store")
    with relate.connect(str(store)) as db:
        values = [{**node, "failure_class": node.get("failure_class", "")} for node in nodes]
        db.execute("UNWIND $nodes AS n CREATE (:Artifact {id:n.id, expected:n.expected, observed:n.observed, known:n.known, source:n.source, failure_class:n.failure_class})", {"nodes": values})
        db.execute("UNWIND $edges AS e MATCH (a:Artifact {id:e[0]}), (b:Artifact {id:e[1]}) CREATE (a)-[:REQUIRES]->(b)", {"edges": [list(edge) for edge in edges]})
        db.execute("MATCH (r:Artifact {id:'bundle'}) SET r.import_complete = true, r.expected_nodes = $nodes, r.expected_edges = $edges",
                   {"nodes": len(nodes), "edges": len(edges)})


def graph_report(store: Path, root: str = "bundle") -> dict:
    # Reopening the persisted file is part of the experiment, not an in-memory mock.
    with relate.connect(str(store), read_only=True) as db:
        markers = list(db.execute("MATCH (r:Artifact {id:'bundle'}) RETURN r.import_complete AS complete, r.expected_nodes AS nodes, r.expected_edges AS edges"))
        if len(markers) != 1 or markers[0]["complete"] is not True:
            raise ValueError("incomplete or ambiguous graph import")
        nodes = [dict(row) for row in db.execute("MATCH (a:Artifact) RETURN a.id AS id, a.expected AS expected, a.observed AS observed, a.known AS known, a.source AS source")]
        edges = [(row["a"], row["b"]) for row in db.execute("MATCH (a:Artifact)-[:REQUIRES]->(b:Artifact) RETURN a.id AS a, b.id AS b")]
        if len(nodes) != markers[0]["nodes"] or len(edges) != markers[0]["edges"]:
            raise ValueError("graph import counts do not match stored contract")
        validate_model(nodes, edges)
        if root not in {node["id"] for node in nodes}:
            raise ValueError("unknown application scope")
        rows = [dict(row) for row in db.execute(REACHABLE, {"root": root})]
        labels = {r["id"]: r["failure_class"] for r in db.execute("MATCH (a:Artifact) RETURN a.id AS id, a.failure_class AS failure_class") if r["failure_class"]}
    if not rows:
        raise ValueError("graph contains no reachable checks")
    states = {row["status"] for row in rows}
    status = "contradicted" if "contradicted" in states else "unknown" if "unknown" in states else "compatible"
    return {"status": status, "scope": "declared schema and referenced file digests only", "checks": rows, **({"failure_classes": labels} if labels else {})}


def baseline_report(nodes: list[dict], edges: list[tuple[str, str]], root: str = "bundle") -> list[dict]:
    """Plain Python traversal baseline; does not query the Relate store."""
    by_id = {node["id"]: node for node in nodes}
    adjacency = {node_id: [] for node_id in by_id}
    for parent, child in edges:
        adjacency[parent].append(child)
    result = []
    stack = [(root, [root])]
    while stack:
        node_id, witness = stack.pop()
        if node_id != root:
            node = by_id[node_id]
            status = "unknown" if not node["known"] else "compatible" if node["expected"] == node["observed"] else "contradicted"
            result.append({**{field:node[field] for field in ("id","expected","observed","known","source")}, "status": status, "witness": witness})
        for child in adjacency[node_id]:
            stack.append((child, witness + [child]))
    return sorted(result, key=lambda r: (r["id"], r["witness"]))


def restore_oracle(directory: Path) -> dict:
    """Independently exercise the tiny application's actual read contract."""
    try:
        with sqlite3.connect((directory / "snapshot.sqlite").resolve().as_uri() + "?mode=ro", uri=True) as db:
            if db.execute("SELECT schema_version FROM metadata").fetchone()[0] != SCHEMA:
                return {"works": False, "reason": "application rejects schema"}
            for _, relative, required in db.execute("SELECT id, path, sha256 FROM documents"):
                data = object_path(directory, relative).read_bytes()
                if hashlib.sha256(data).hexdigest() != required:
                    return {"works": False, "reason": "application rejects referenced content"}
        return {"works": True, "reason": "application read contract satisfied"}
    except FileNotFoundError:
        return {"works": False, "reason": "application cannot read referenced file"}


def run_experiment(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    reports = {}
    for case in CASES:
        directory = output / case
        fixture(directory, case)
        nodes, edges = read_model(directory, inventory=case != "unknown_inventory")
        store = directory / "evidence.rl"
        build_store(store, nodes, edges)
        report = graph_report(store)
        baseline = baseline_report(nodes, edges)
        report["baseline_agrees"] = report["checks"] == baseline
        report["application_read"] = restore_oracle(directory)
        report["database_sha256"] = digest((directory / "snapshot.sqlite").read_bytes())
        report["graph_sha256"] = digest(store.read_bytes())
        report["fixture"] = "controlled local SQLite and file artifacts; no production or vendor-backup integration"
        reports[case] = report
    (output / "results.json").write_text(json.dumps(reports, indent=2) + "\n")
    return reports


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or Path(tempfile.mkdtemp(prefix="restoreset-")) / "experiment"
    reports = run_experiment(output)
    for case, report in reports.items():
        print(f"{case}: {report['status']}; baseline_agrees={report['baseline_agrees']}; application_read={report['application_read']['works']}")
    print(f"Evidence: {output.resolve()}")


if __name__ == "__main__":
    main()
