import {test} from 'node:test';
import assert from 'node:assert/strict';
import {documentSummary} from '../src/presentation.mjs';
test('twelve document summary counts matches, failures and unknowns separately',()=>{
 const checks=Array.from({length:12},(_,i)=>({id:`document:${i+1}`,expected:'md5',status:i<9?'compatible':'contradicted'}));
 assert.equal(documentSummary(checks),'12 documents | 9 match | 3 fail');
 checks[9].status='unknown';
 assert.equal(documentSummary(checks),'12 documents | 9 match | 2 fail | 1 unknown');
 assert.equal(documentSummary([...checks,checks[0]]),'12 documents | 9 match | 2 fail | 1 unknown');
});
