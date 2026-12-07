import {analyze,runQuery} from './engine.mjs';
const ready=(async()=>{
  const engine=await import('./relate/relate.js');
  await engine.default();
  const db=new engine.RelateDb();
  let version;
  try { version=runQuery(db,"CALL dbms.components() YIELD name, versions WHERE name = 'Relate' RETURN versions[0] AS version")[0]?.version; }
  finally { db.free(); }
  return {...engine,version};
})();
self.onmessage=async event=>{
  const {id,bundle,overrides}=event.data;
  try {
    const engine=await ready;
    const original=analyze(engine.RelateDb,bundle);
    const hypothetical=Object.keys(overrides??{}).length?analyze(engine.RelateDb,bundle,overrides):null;
    self.postMessage({id,original,hypothetical,version:engine.version});
  } catch(error) { self.postMessage({id,error:String(error?.message??error)}); }
};
