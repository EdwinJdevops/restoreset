import {validateBundle} from './engine.mjs';
import {readManifestFile} from './files.mjs';
import {documentSummary} from './presentation.mjs';

const $=id=>document.getElementById(id);
const label={contradicted:'Conflict',unknown:'Unknown',compatible:'Checks pass'};
const pretty=id=>id==='paperless'?'Paperless originals':id==='database'?'Document metadata':id.startsWith('document:')?`Document ${id.slice(9)}`:id==='invoices'?'Invoice service':id==='receipts'?'Receipt service':id==='catalog'?'Catalog service':id.startsWith('database:')?`${id.slice(9)}.sqlite`:id.startsWith('object:')?id.split(':')[1]:id;
let fixtures=[],bundle,worker,request=0,pendingTimer,activeApp,selectedNode,overrides=Object.create(null),result,graphObserver;

function textElement(tag,text,className) {
  const el=document.createElement(tag); el.textContent=text;
  if(className) el.className=className;
  return el;
}
function setStatus(el,status) { el.textContent=label[status]??status; el.className=`status ${status}`; }
function clearAnalysis(title,summary,loading=false) {
  $('workbench').setAttribute('aria-busy',String(loading));$('evidence-panel').setAttribute('aria-busy',String(loading));
  $('export').disabled=true;$('match').disabled=true;$('withhold').disabled=true;
  $('requirement-choice').disabled=true;$('requirement-choice').replaceChildren();
  $('apps').replaceChildren();$('graph').replaceChildren();$('witness').replaceChildren();
  $('scope-title').textContent=title;setStatus($('scope-status'),loading?'Analyzing':'No result');
  $('scope-summary').textContent=summary;
  $('graph').append(textElement('p',loading?'Reading declared dependencies in Relate…':'No analysis is displayed.','graph-message'));
  $('evidence-title').textContent=loading?'Waiting for analysis':'No verified result';setStatus($('evidence-status'),loading?'Analyzing':'No result');
  $('matching-copy').hidden=true;$('dependency-impact').textContent='';$('document-summary').textContent='Reading document checks…';
  $('source').textContent='';$('required').textContent='—';$('observed').textContent='—';$('observed-label').textContent='OBSERVED VALUE';
  $('query').textContent='';$('captured').textContent='';$('hypothesis').hidden=true;
}
function showFileError(error) {
  $('error').textContent=`File rejected: ${String(error).replace(/[.!?]+$/,'')}. ${result?'The previous analyzed evidence remains displayed.':'Choose a valid evidence manifest.'}`;
  $('error').hidden=false;
}
function showError(error) {
  result=null;
  clearTimeout(pendingTimer); $('error').hidden=false; $('error').textContent=String(error);
  $('engine').textContent='Analysis stopped';
  clearAnalysis('Analysis stopped','No recovery conclusion was produced. Choose an example or open a valid evidence file.');
}
function startWorker() {
  worker?.terminate(); worker=new Worker(new URL('./worker.mjs',import.meta.url),{type:'module'});
  const currentWorker=worker;
  worker.onmessage=event=>{
    if(currentWorker!==worker || event.data.id!==request) return;
    clearTimeout(pendingTimer);
    if(event.data.error) { showError(event.data.error); return; }
    result=event.data; $('error').hidden=true; $('engine').textContent=`Relate ${result.version} · in browser`;
    $('workbench').setAttribute('aria-busy','false');$('evidence-panel').setAttribute('aria-busy','false');
    $('export').disabled=false; render();
  };
  worker.onerror=event=>{if(currentWorker===worker)showError(event.message||'The analysis worker could not start.');};
}
function analyze() {
  request++; result=null;
  clearAnalysis('Analyzing evidence','The previous result is cleared while this evidence is evaluated.',true);
  $('engine').textContent='Relate · analyzing…';
  clearTimeout(pendingTimer);
  pendingTimer=setTimeout(()=>{worker.terminate();showError('Analysis exceeded the 15-second workbench budget. Choose another example or reload to retry.');startWorker();},15000);
  worker.postMessage({id:request,bundle,overrides});
}
function load(next,fixtureId=null) {
  validateBundle(next); bundle=structuredClone(next); overrides=Object.create(null);
  $('error').hidden=true;
  const story=fixtureId==='paperless_twelve'
    ? ['12-DOCUMENT SAMPLE','12 documents. Three broken originals.','document-10.txt is missing; document-11.txt has one flipped bit; document-12.txt contains half its original bytes.']
    : fixtureId==='paperless_old_db_new_media'
    ? ['CAPTURED CASE / PAPERLESS-NGX','One rename. Two snapshots. A broken reference.','The older database names invoice-a.txt. The newer media stores Invoice A renamed.txt. Inspect the reference that no longer resolves.']
    : fixtureId==='paperless_new_db_new_media'
    ? ['CAPTURED CASE / PAPERLESS-NGX','Matching metadata. Matching originals.','The newer metadata and media agree on both document originals. Both original-file checks match.']
    : fixtureId==='shared_corruption'
    ? ['SHARED FILE EXAMPLE','One shared file. Two affected services.','The invoice and receipt services depend on the same conflicting file. Follow either declared path; the catalog has a different dependency.']
    : ['SUPPLIED REQUIREMENTS / LOCAL ANALYSIS',String(bundle.title??'Inspect supplied evidence').slice(0,160),'Choose an application scope, then inspect its required value, observation and source. The witness lists the dependency IDs traversed by the Cypher query.'];
  $('story-label').textContent=story[0];$('story-title').textContent=story[1];$('story-summary').textContent=story[2];

  const count=bundle.nodes.filter(n=>n.expected!=='').length;
  $('story-scope').textContent=bundle.evidence_kind==='paperless-sqlite'?`Scope: ${count} original-file MD5 checks, read-only; thumbnails and application startup excluded.`:`Scope: ${count} stored-value checks, read-only; hypothetical changes preserve source evidence.`;
  activeApp=bundle.roots[0]; selectedNode=null;
  for(const button of $('scenarios').children) button.setAttribute('aria-pressed',String(button.dataset.id===fixtureId));
  analyze();
}
function render() {
  const visible=result.hypothetical??result.original;
  $('hypothesis').hidden=!result.hypothetical;
  $('apps').replaceChildren();
  for(const report of visible.reports) {
    const original=result.original.reports.find(r=>r.root===report.root);
    const button=document.createElement('button');button.className='app-button';button.setAttribute('aria-pressed',String(activeApp===report.root));
    button.append(textElement('span',pretty(report.root)));
    const status=textElement('span',label[report.status],`app-values ${report.status}`);
    if(result.hypothetical) status.append(textElement('small',`Original: ${label[original.status]}`));
    button.append(status);button.onclick=()=>{activeApp=report.root;selectedNode=null;render();};$('apps').append(button);
  }
  const report=visible.reports.find(r=>r.root===activeApp);
  $('scope-title').textContent=pretty(activeApp);setStatus($('scope-status'),report.status);
  const failed=report.checks.filter(r=>r.status==='contradicted').length;
  const unknown=report.checks.filter(r=>r.status==='unknown').length;
  $('scope-summary').textContent=failed?`${failed} conflicting requirement${failed===1?'':'s'} in this application’s dependency paths.`:unknown?`${unknown} requirement${unknown===1?' has':'s have'} insufficient observation evidence.`:'All reachable declared requirements match the supplied observations.';
  const checks=report.checks.filter(r=>r.expected!=='');
  let selected=checks.find(r=>r.id===selectedNode);
  if(!selected) selected=[...checks].sort((a,b)=>rank(a.status)-rank(b.status)||a.id.localeCompare(b.id,undefined,{numeric:true}))[0];
  selectedNode=selected?.id;
  const choices=[...new Map(checks.map(check=>[check.id,check])).values()].sort((a,b)=>rank(a.status)-rank(b.status)||a.id.localeCompare(b.id,undefined,{numeric:true}));
  $('document-summary').textContent=documentSummary(choices);
  $('requirement-choice').replaceChildren(...choices.map(check=>{
    const option=document.createElement('option');option.value=check.id;option.textContent=`${pretty(check.id)} · ${label[check.status]}`;return option;
  }));
  $('requirement-choice').disabled=!selected;
  if(selected)$('requirement-choice').value=selected.id;
  drawGraph(visible,selected?.witness??[]);
  if(selected) renderEvidence(selected);
  $('query').textContent=visible.query;
  $('captured').textContent=JSON.stringify(bundle.captured_artifacts??{},null,2);
}
function svgElement(tag,attrs={},text) {
  const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [key,value] of Object.entries(attrs)) el.setAttribute(key,String(value));
  if(text!==undefined)el.textContent=text;
  return el;
}
const rank=status=>status==='contradicted'?0:status==='unknown'?1:2;
function impactOf(edges,id) {
  const affected=new Set([id]),queue=[id];
  while(queue.length){const current=queue.shift();for(const [parent,child] of edges)if(child===current&&!affected.has(parent)){affected.add(parent);queue.push(parent);}}
  return affected;
}
function drawGraph(visible,witness) {
  const checks=visible.reports.flatMap(r=>r.checks),byId=new Map(visible.nodes.map(n=>[n.id,n]));
  const levels=new Map([['bundle',-1]]),queue=['bundle'];
  while(queue.length){const id=queue.shift();for(const [a,b] of visible.edges)if(a===id&&!levels.has(b)){levels.set(b,levels.get(a)+1);queue.push(b);}}
  const statusOf=id=>visible.reports.find(r=>r.root===id)?.status??checks.find(r=>r.id===id)?.status??'compatible';
  const impact=impactOf(visible.edges,selectedNode),path=new Set(witness);
  const canvas=textElement('div','','dependency-graph');canvas.setAttribute('role','group');canvas.setAttribute('aria-label','Layered dependency graph');
  const groups=new Map();for(const [id,level] of levels)if(level>=0){if(!groups.has(level))groups.set(level,[]);groups.get(level).push(id);}
  for(const [level,ids] of groups){
    const layer=textElement('div','',`graph-layer layer-${level}`);
    ids.sort((a,b)=>rank(statusOf(a))-rank(statusOf(b))||a.localeCompare(b,undefined,{numeric:true}));
    for(const id of ids){
      const node=byId.get(id),status=statusOf(id),interactive=bundle.roots.includes(id)||node.expected!=='';
      const item=textElement(interactive?'button':'div','',`graph-node ${status}${path.has(id)?' witness-node':''}${impact.has(id)?' impact-node':''}`);
      item.dataset.node=id;item.dataset.level=String(level);item.setAttribute('aria-label',`${pretty(id)}: ${label[status]}`);
      if(interactive)item.setAttribute('aria-pressed',String(id===selectedNode||id===activeApp));
      item.append(textElement('strong',pretty(id)),textElement('span',bundle.nodes.find(n=>n.id===id)?.failure_class|| (node.expected?label[status]:'Metadata dependency')));
      item.onclick=()=>{if(bundle.roots.includes(id)){activeApp=id;selectedNode=null;render();return;}if(!node.expected)return;const owner=visible.reports.find(r=>r.root===activeApp&&r.checks.some(c=>c.id===id))??visible.reports.find(r=>r.checks.some(c=>c.id===id));if(owner){activeApp=owner.root;selectedNode=id;render();}};
      layer.append(item);
    }
    canvas.append(layer);
  }
  graphObserver?.disconnect();$('graph').replaceChildren(canvas);
  const edges=svgElement('svg',{'aria-hidden':'true',class:'graph-connections'});canvas.prepend(edges);
  const paint=()=>{
    if(!canvas.isConnected)return;const box=canvas.getBoundingClientRect();edges.setAttribute('viewBox',`0 0 ${box.width} ${box.height}`);edges.replaceChildren();
    const items=new Map([...canvas.querySelectorAll('[data-node]')].map(el=>[el.dataset.node,el]));
    const highlighted=new Set(witness.slice(1).map((id,i)=>JSON.stringify([witness[i],id])));
    for(const [a,b] of visible.edges){if(!items.has(a)||!items.has(b))continue;const start=items.get(a).getBoundingClientRect(),end=items.get(b).getBoundingClientRect();const x1=start.left+start.width/2-box.left,y1=start.bottom-box.top,x2=end.left+end.width/2-box.left,y2=end.top-box.top;edges.append(svgElement('path',{d:`M${x1} ${y1} C${x1} ${(y1+y2)/2},${x2} ${(y1+y2)/2},${x2} ${y2}`,class:highlighted.has(JSON.stringify([a,b]))?'witness-edge':'dependency-edge'}));}
  };requestAnimationFrame(paint);graphObserver=new ResizeObserver(paint);graphObserver.observe(canvas);
  $('dependency-impact').textContent='Dependency impact: '+[...impact].filter(id=>id!=='bundle').map(pretty).join(', ');
}
function renderEvidence(check) {
  $('evidence-title').textContent=pretty(check.id);setStatus($('evidence-status'),check.status);
  $('source').textContent=check.source;
  $('witness').replaceChildren(...check.witness.map(id=>textElement('span',pretty(id))));
  $('required').textContent=check.expected;$('observed').textContent=check.known?check.observed:'Observation withheld / unknown';
  $('observed-label').textContent=overrides[check.id]?'HYPOTHETICAL OBSERVATION':'OBSERVED VALUE';
  const copies=Array.isArray(bundle.matching_copies)?bundle.matching_copies:[];
  const copy=copies.find(item=>item.document===check.id&&item.status==='candidate'&&item.selected?.md5===check.expected)?.selected;
  const valid=copy&&typeof copy.backup==='string'&&typeof copy.path==='string'&&/^[0-9a-f]{64}$/.test(copy.sha256??'');
  $('matching-copy').hidden=!valid;
  $('matching-copy').textContent=valid?`Matching copy found: ${copy.backup}/${copy.path}`:'';
  $('match').disabled=false;$('withhold').disabled=false;
  $('match').onclick=()=>{overrides[check.id]={known:true,observed:check.expected};analyze();};
  $('withhold').onclick=()=>{overrides[check.id]={known:false,observed:'withheld'};analyze();};
}
$('reset').onclick=()=>{overrides=Object.create(null);analyze();};
$('requirement-choice').onchange=event=>{if(result){selectedNode=event.target.value;render();}};
function downloadJson(filename,data) {
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  const anchor=document.createElement('a');anchor.href=url;anchor.download=filename;anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$('sample-download').onclick=async event=>{
  event.preventDefault();
  try {
    const response=await fetch('./data/sample.json');
    if(!response.ok)throw Error('Could not load the sample evidence.');
    const sample=await response.json();validateBundle(sample);
    downloadJson('restoreset-sample.json',sample);
  } catch(error){$('error').textContent=String(error.message);$('error').hidden=false;}
};
$('open').onclick=()=>$('file').click();
$('file').onchange=async event=>{
  $('open').disabled=true;
  try {
    const file=event.target.files[0];if(!file)return;
    load(await readManifestFile(file));
  } catch(error){showFileError(error.message);}
  finally{event.target.value='';$('open').disabled=false;}
};
$('export').onclick=()=>{
  if(!result)return;
  const exportData={format:'restoreset-findings-v1',engine_version:result.version,evidence:bundle,original:result.original,hypothetical_observations:overrides,hypothetical:result.hypothetical,scope:'SQLite references and original-file digests; hypothetical observations are separate from original evidence.'};
  downloadJson('restoreset-findings.json',exportData);
};
try {
  startWorker();
  const response=await fetch('./data/fixtures.json');if(!response.ok)throw Error('Could not load the example evidence.');
  fixtures=await response.json();
  $('case-count').textContent=`Explore ${fixtures.length} captured cases`;
  $('explore').onclick=()=>{load(fixtures[0].bundle,fixtures[0].id);$('workbench').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'});};
  for(const item of fixtures){
    const button=textElement('button',item.label);button.dataset.id=item.id;button.setAttribute('aria-pressed','false');
    button.onclick=()=>{try{load(item.bundle,item.id);}catch(error){showError(error.message);}};$('scenarios').append(button);
  }
  load(fixtures[0].bundle,fixtures[0].id);
} catch(error){showError(error.message);}
