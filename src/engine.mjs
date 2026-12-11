export const QUERY = `
MATCH p=(root:Artifact {id:$root})-[:REQUIRES*1..16]->(a:Artifact)
RETURN a.id AS id, a.expected AS expected, a.observed AS observed,
       a.known AS known, a.source AS source,
       [n IN nodes(p) | n.id] AS witness,
       CASE WHEN a.known = false THEN 'unknown'
            WHEN a.expected = a.observed THEN 'compatible'
            ELSE 'contradicted' END AS status
ORDER BY id, witness`;

export function validateBundle(bundle) {
  if(!bundle || bundle.schema_version !== 1 || !Array.isArray(bundle.nodes) || !Array.isArray(bundle.edges) || !Array.isArray(bundle.roots)) throw Error('Expected a RestoreSet evidence manifest, schema_version 1.');
  if(bundle.nodes.length < 2 || bundle.nodes.length > 128 || bundle.edges.length > 256 || bundle.roots.length < 1 || bundle.roots.length > 16) throw Error('This version accepts 2–128 nodes, at most 256 edges and 1–16 applications.');
  const nodes = new Map();
  for(const node of bundle.nodes) {
    if(!node || typeof node.known !== 'boolean') throw Error('Every observation needs an explicit boolean known flag.');
    for(const field of ['id','expected','observed','source']) {
      if(typeof node[field] !== 'string' || node[field].length > 2048) throw Error(`Invalid ${field}: text must contain at most 2048 characters.`);
    }
    if(!node.id || nodes.has(node.id)) throw Error('Node IDs must be nonempty and unique.');
    nodes.set(node.id, node);
  }
  if(!nodes.has('bundle')) throw Error('Missing bundle root.');
  const adjacency = new Map([...nodes.keys()].map(key=>[key, []]));
  const edgeKeys=new Set();
  for(const edge of bundle.edges) {
    if(!Array.isArray(edge) || edge.length!==2 || !nodes.has(edge[0]) || !nodes.has(edge[1])) throw Error('A dependency has an unknown endpoint.');
    const key=JSON.stringify(edge);
    if(edgeKeys.has(key)) throw Error('Duplicate dependency.');
    edgeKeys.add(key); adjacency.get(edge[0]).push(edge[1]);
  }
  let visits=0; const reached=new Set();
  const visit=(id, ancestors, depth)=>{
    if(ancestors.has(id)) throw Error('Dependency cycles are unsupported.');
    if(depth>16 || ++visits>2048) throw Error('Dependency paths exceed this version’s analysis budget.');
    reached.add(id);
    const next=new Set([...ancestors,id]);
    for(const child of adjacency.get(id)) visit(child,next,depth+1);
  };
  visit('bundle',new Set(),0);
  if(reached.size!==nodes.size || !adjacency.get('bundle').length) throw Error('The dependency contract is empty or disconnected.');
  if(new Set(bundle.roots).size!==bundle.roots.length) throw Error('Duplicate application scope.');
  for(const root of bundle.roots) {
    if(root==='bundle' || !nodes.has(root) || !adjacency.get(root).length) throw Error('An application scope has no dependencies.');
    const pending=[...adjacency.get(root)],seen=new Set();let comparable=false;
    while(pending.length){const id=pending.pop();if(seen.has(id))continue;seen.add(id);if(nodes.get(id).expected!=='')comparable=true;pending.push(...adjacency.get(id));}
    if(!comparable)throw Error('An application scope has no comparable requirement.');
  }
  return {nodes,adjacency};
}

export function runQuery(db, query, params={}) {
  const envelope=JSON.parse(db.execute(query, JSON.stringify(params)));
  if(envelope.error != null) throw Error(envelope.error);
  if(!Array.isArray(envelope.rows)) throw Error('Relate returned no result rows field.');
  return envelope.rows;
}

export function analyze(RelateDb, bundle, overrides={}) {
  const validated=validateBundle(bundle);
  const changes=new Map();
  for(const [id, change] of Object.entries(overrides)) {
    if(!validated.nodes.has(id) || !change || typeof change.known !== 'boolean' || typeof change.observed !== 'string' || change.observed.length>2048) throw Error('Invalid hypothetical observation.');
    if(Object.keys(change).some(k=>!['known','observed'].includes(k))) throw Error('Hypothetical changes may only alter observations.');
    changes.set(id,change);
  }
  const nodes=bundle.nodes.map(node=>({...node,...changes.get(node.id)}));
  validateBundle({...bundle,nodes});
  const db=new RelateDb();
  try {
    runQuery(db, 'UNWIND $nodes AS n CREATE (:Artifact {id:n.id, expected:n.expected, observed:n.observed, known:n.known, source:n.source})', {nodes});
    runQuery(db, 'UNWIND $edges AS e MATCH (a:Artifact {id:e[0]}), (b:Artifact {id:e[1]}) CREATE (a)-[:REQUIRES]->(b)', {edges:bundle.edges});
    const reports=bundle.roots.map(root=>{
      const checks=runQuery(db,QUERY,{root});
      if(!checks.length) throw Error('No reachable checks; analysis stopped.');
      const status=checks.some(c=>c.status==='contradicted')?'contradicted':checks.some(c=>c.status==='unknown')?'unknown':'compatible';
      return {root,status,checks};
    });
    return {reports,nodes,edges:bundle.edges,query:QUERY};
  } finally { db.free(); }
}
