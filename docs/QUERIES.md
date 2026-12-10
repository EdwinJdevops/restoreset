# Queries and result semantics

`python/restoreset_cli/core.py:REACHABLE` and `src/engine.mjs:QUERY` contain the executable parameterized traversal:

```cypher
MATCH p=(root:Artifact {id:$root})-[:REQUIRES*1..16]->(a:Artifact)
RETURN a.id AS id, a.expected AS expected, a.observed AS observed,
       a.known AS known, a.source AS source,
       [n IN nodes(p) | n.id] AS witness,
       CASE WHEN a.known = false THEN 'unknown'
            WHEN a.expected = a.observed THEN 'compatible'
            ELSE 'contradicted' END AS status
ORDER BY id, witness
```

The host code aggregates the returned checks: any contradiction wins; otherwise any unknown wins; otherwise checks pass. A missing `known` flag, empty contract, cycle or disconnected dependency is rejected before a conclusion. Imported graphs are supplied contracts, not automatic discovery.

Structural nodes use empty expected and observed values. They do not assert schema compatibility. The Paperless adapter checks only active original-file MD5 values referenced by supplied metadata. The original controlled fixture checks schema and SHA-256 file digests. Read the manifest's `limits` and each `source` field before interpreting an outcome.

Witnesses explain which declared requirement path led to a comparison. They do not establish causal root cause, all affected real services or a safe recovery patch. The plain Python traversal returns the same classifications. Native `.rl` stores are reopened read-only by `graph_report`; a completion marker and node/edge counts reject accidental partial imports. They do not defeat malicious rewriting.

Browser what-if runs retain the original evidence and re-evaluate only hypothetical observations. A simulated matching value does not prove that a matching artifact can be recovered. The worker has a 15-second budget; graph budgets are 128 nodes, 256 edges, 16 roots, depth 16 and 2048 visits. These are prototype bounds, not measured performance claims.
