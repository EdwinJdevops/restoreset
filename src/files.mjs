import {validateBundle} from './engine.mjs';

export const MAX_MANIFEST_BYTES=1024*1024;

export async function readManifestFile(file) {
  if(!file || typeof file.text!=='function' || !Number.isSafeInteger(file.size) || file.size<0) throw Error('Select an evidence JSON file.');
  if(file.size>MAX_MANIFEST_BYTES) throw Error('Evidence manifests must be at most 1 MiB.');
  let content;
  try { content=await file.text(); }
  catch { throw Error('This file could not be read. Select a readable local copy.'); }
  let manifest;
  try { manifest=JSON.parse(content); }
  catch { throw Error('This file is not valid JSON.'); }
  validateBundle(manifest);
  return manifest;
}
