import {cp, mkdir, rm} from 'node:fs/promises';
await rm('dist', {recursive:true, force:true});
await mkdir('dist/relate', {recursive:true});
await cp('src', 'dist', {recursive:true});
await cp('data', 'dist/data', {recursive:true});
await mkdir('dist/licenses', {recursive:true});
await cp('third_party/RELATE_LICENSE', 'dist/licenses/RELATE_LICENSE');
await cp('THIRD_PARTY_NOTICES.md', 'dist/licenses/THIRD_PARTY_NOTICES.md');
const engine='node_modules/@relate/relate-wasm';
for(const entry of ['relate.js','relate_bg.wasm','trap.js','snippets']) {
  await cp(`${engine}/${entry}`, `dist/relate/${entry}`, {recursive:true});
}
console.log('Built static workbench with the pinned Relate engine.');
