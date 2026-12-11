# Relate 1.5.0 query

`python/restoreset_cli/core.py:REACHABLE` and `src/engine.mjs:QUERY` execute the same traversal over `Artifact` nodes and `REQUIRES` edges:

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

`tests/engine.test.mjs` compares browser and native classifications and complete witness rows for every entry in `data/fixtures.json`. `build_store` records import completion, node count and edge count in `evidence.rl`; `graph_report` checks those markers when reopening the file.
