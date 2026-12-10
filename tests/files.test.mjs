import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {readManifestFile,MAX_MANIFEST_BYTES} from '../src/files.mjs';

const sample=JSON.parse(await readFile(new URL('../data/sample.json',import.meta.url),'utf8'));

test('a supported file preserves its complete evidence contract',async()=>{
  const actual=await readManifestFile(new File([JSON.stringify(sample)],'evidence.json',{type:'application/json'}));
  assert.deepEqual(actual,sample);
});
test('oversized files are rejected before their contents are read',async()=>{
  let read=false;
  await assert.rejects(readManifestFile({size:MAX_MANIFEST_BYTES+1,text:async()=>{read=true;return JSON.stringify(sample);}}),/at most 1 MiB/);
  assert.equal(read,false);
});
test('malformed JSON never enters the graph analyzer',async()=>{
  await assert.rejects(readManifestFile(new File(['{"nodes":'],'broken.json')),/not valid JSON/);
  await assert.rejects(readManifestFile({size:10,text:async()=>{throw Error('unreadable');}}),/could not be read/);
});
test('valid JSON with incomplete or unsupported evidence is rejected',async()=>{
  await assert.rejects(readManifestFile(new File(['{}'],'wrong-schema.json')),/schema_version 1/);
  const missing=structuredClone(sample);delete missing.nodes.at(-1).known;
  await assert.rejects(readManifestFile(new File([JSON.stringify(missing)],'missing-evidence.json')),/boolean/);
  const structural=structuredClone(sample);for(const node of structural.nodes){node.expected='';node.observed='';}
  await assert.rejects(readManifestFile(new File([JSON.stringify(structural)],'no-checks.json')),/no comparable requirement/);
});
