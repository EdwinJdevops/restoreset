import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import init,{RelateDb} from '../dist/relate/relate.js';
import {analyze,validateBundle} from '../src/engine.mjs';
await init({module_or_path:await readFile(new URL('../dist/relate/relate_bg.wasm',import.meta.url))});
const fixtures=JSON.parse(await readFile(new URL('../data/fixtures.json',import.meta.url),'utf8'));

test('WASM matches native Relate results and witness paths in every captured case',()=>{
  for(const {bundle,id} of fixtures){
    const actual=analyze(RelateDb,bundle);
    for(const report of actual.reports){
      assert.equal(report.status,bundle.native_reference[report.root].status,`${id}:${report.root}`);
      assert.deepEqual(report.checks,bundle.native_reference[report.root].checks,`${id}:${report.root} witnesses`);
    }
  }
});
test('hypothetical matching observation repairs only its dependents and preserves original evidence',()=>{
  const bundle=fixtures.find(f=>f.id==='shared_corruption').bundle, before=JSON.stringify(bundle);
  const broken=bundle.nodes.find(n=>n.id.startsWith('object:invoice.txt:'));
  const result=analyze(RelateDb,bundle,{[broken.id]:{known:true,observed:broken.expected}});
  assert.ok(result.reports.every(r=>r.status==='compatible'));
  assert.equal(JSON.stringify(bundle),before);
  assert.equal(analyze(RelateDb,bundle).reports[0].status,'contradicted');
});
test('withholding evidence propagates unknown only to dependent applications',()=>{
  const bundle=fixtures.find(f=>f.id==='compatible').bundle;
  const shared=bundle.nodes.find(n=>n.id.startsWith('object:invoice.txt:'));
  const result=analyze(RelateDb,bundle,{[shared.id]:{known:false,observed:'withheld'}});
  assert.deepEqual(result.reports.map(r=>r.status),['unknown','unknown','compatible']);
});
test('missing boolean evidence is rejected before it can produce a pass',()=>{
  const bundle=structuredClone(fixtures[0].bundle);delete bundle.nodes.at(-1).known;
  assert.throws(()=>analyze(RelateDb,bundle),/boolean/);
});
test('disconnected dependencies and cycles are rejected',()=>{
  const disconnected=structuredClone(fixtures.find(f=>f.id==='shared_corruption').bundle);disconnected.edges=disconnected.edges.filter(([a,b])=>b!=='database:catalog');
  assert.throws(()=>validateBundle(disconnected),/disconnected/);
  const cyclic=structuredClone(fixtures.find(f=>f.id==='shared_corruption').bundle);cyclic.edges.push(['database:invoices','invoices']);
  assert.throws(()=>validateBundle(cyclic),/cycles/);
});
test('what-if cannot change a requirement or an unknown artifact',()=>{
  assert.throws(()=>analyze(RelateDb,fixtures[0].bundle,{missing:{known:true,observed:'x'}}),/Invalid/);
  assert.throws(()=>analyze(RelateDb,fixtures.find(f=>f.id==='shared_corruption').bundle,{invoices:{known:true,observed:'x',expected:'x'}}),/only alter observations/);
});
