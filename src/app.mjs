import {validateBundle} from './engine.mjs';
import {readManifestFile} from './files.mjs';

const $=id=>document.getElementById(id);
const label={contradicted:'Conflict',unknown:'Unknown',compatible:'Checks pass'};
const pretty=id=>id==='paperless'?'Paperless originals':id==='database'?'Document metadata':id.startsWith('document:')?`Document ${id.slice(9)}`:id==='invoices'?'Invoice service':id==='receipts'?'Receipt service':id==='catalog'?'Catalog service':id.startsWith('database:')?`${id.slice(9)}.sqlite`:id.startsWith('object:')?id.split(':')[1]:id;
let fixtures=[],bundle,worker,request=0,pendingTimer,activeApp,selectedNode,overrides=Object.create(null),result;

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
  $('graph').append(textElement('p',loading?'Reading declared dependencies in Relate…':'No analysis is displayed.','graph-placeholder'));
  $('evidence-title').textContent=loading?'Waiting for analysis':'No verified result';setStatus($('evidence-status'),loading?'Analyzing':'No result');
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
  const story=fixtureId==='paperless_old_db_new_media'
    ? ['CAPTURED CASE / PAPERLESS-NGX','One rename. Two snapshots. A broken reference.','The older database names invoice-a.txt. The newer media stores Invoice A renamed.txt. Inspect the reference that no longer resolves.']
    : fixtureId==='paperless_new_db_new_media'
    ? ['CAPTURED CASE / PAPERLESS-NGX','Matching metadata. Matching originals.','The newer metadata and media agree on both document originals. This does not verify thumbnails, omitted documents or a production restore.']
    : fixtureId==='shared_corruption'
    ? ['CONTROLLED SERVICE FIXTURE','One shared file. Two affected services.','The invoice and receipt services depend on the same conflicting file. Follow either declared path; the catalog has a different dependency.']
    : ['SUPPLIED REQUIREMENTS / LOCAL ANALYSIS',String(bundle.title??'Inspect supplied evidence').slice(0,160),'Choose an application scope, then inspect its required value, observation and source. A graph witness explains the declared comparison; it does not establish incident causality.'];
  $('story-label').textContent=story[0];$('story-title').textContent=story[1];$('story-summary').textContent=story[2];
  $('story-scope').textContent=fixtureId?'Synthetic application data or controlled fixture · Developer preview':'Supplied evidence · Declared comparisons · Developer preview';
  activeApp=bundle.roots[0]; selectedNode=null;
  for(const button of $('scenarios').children) button.setAttribute('aria-pressed',String(button.dataset.id===fixtureId));
  $('bundle-title').textContent=String(bundle.title??'Imported evidence').slice(0,160);
  $('bundle-kind').textContent=bundle.evidence_kind==='paperless-sqlite'?'Supplied Paperless SQLite + original files':bundle.evidence_kind==='controlled-fixture'?'Controlled example · declared schema and file requirements':'Imported manifest · supplied observations and declared requirements';
  $('bundle-limits').textContent=String(bundle.limits??'“Checks pass” covers declared requirements only. It does not certify recoverability.').slice(0,1200);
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
  if(!selected) selected=checks.find(r=>r.status==='contradicted')??checks.find(r=>r.status==='unknown')??checks.at(-1);
  selectedNode=selected?.id;
  const choices=[...new Map(checks.map(check=>[check.id,check])).values()];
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
function drawGraph(visible,witness) {
  const nodes=new Map(visible.nodes.map(n=>[n.id,n]));
  const levels=new Map([['bundle',-1]]),queue=['bundle'];
  while(queue.length) {
    const current=queue.shift();
    for(const [parent,child] of visible.edges) if(parent===current&&!levels.has(child)) { levels.set(child,levels.get(parent)+1);queue.push(child); }
  }
  const groups=new Map();
  for(const [id,level] of levels) if(level>=0) { if(!groups.has(level))groups.set(level,[]);groups.get(level).push(id); }
  const rows=Math.max(...[...groups.values()].map(v=>v.length));
  const height=Math.max(310,rows*100+35),width=Math.max(870,groups.size*280+30),positions=new Map();
  for(const [level,ids] of groups) ids.forEach((id,i)=>positions.set(id,{x:25+level*280,y:(i+1)*height/(ids.length+1)-30}));
  const svg=svgElement('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':'Application, database and object dependency graph'});
  const pathEdges=new Set(witness.slice(1).map((id,i)=>JSON.stringify([witness[i],id])));
  for(const [a,b] of visible.edges) {
    if(!positions.has(a)||!positions.has(b))continue;
    const start=positions.get(a),end=positions.get(b),highlighted=pathEdges.has(JSON.stringify([a,b]));
    svg.append(svgElement('path',{d:`M${start.x+220} ${start.y+30} C${start.x+250} ${start.y+30}, ${end.x-30} ${end.y+30}, ${end.x} ${end.y+30}`,fill:'none',stroke:highlighted?'#88e4d4':'#394b65','stroke-width':highlighted?2.5:1.4,opacity:highlighted?1:.7}));
  }
  const allChecks=visible.reports.flatMap(r=>r.checks);
  for(const [id,pos] of positions) {
    const node=nodes.get(id),appReport=visible.reports.find(r=>r.root===id);
    const status=appReport?.status??allChecks.find(r=>r.id===id)?.status??'compatible';
    const interactive=Boolean(appReport||node.expected!=='');
    const color=!interactive?'#a6b5c8':status==='contradicted'?'#ff9d9e':status==='unknown'?'#f3ce86':'#9cd8c0';
    const focused=id===selectedNode||id===activeApp,group=svgElement('g',{role:interactive?'button':'group',...(interactive?{tabindex:0}:{}),'aria-label':`${pretty(id)}: ${interactive?label[status]:'Declared dependency'}`,style:interactive?'cursor:pointer':'cursor:default'});
    group.append(svgElement('rect',{x:pos.x,y:pos.y,width:220,height:62,rx:7,fill:focused?'#23374b':'#132033',stroke:focused?'#88e4d4':'#3a4c65','stroke-width':focused?2:1}));
    group.append(svgElement('text',{x:pos.x+13,y:pos.y+25,fill:'#eef5fc','font-size':15,'font-family':'system-ui','font-weight':600},pretty(id).slice(0,25)));
    const localLabel=appReport?label[status]:node.expected===''?'Declared dependency':status==='compatible'?(id.startsWith('database:')?'Schema matches':id.startsWith('object:')||id.startsWith('document:')?'Digest matches':'Value matches'):label[status];
    group.append(svgElement('text',{x:pos.x+13,y:pos.y+46,fill:color,'font-size':13,'font-family':'system-ui'},localLabel));
    const activate=()=>{
      if(bundle.roots.includes(id)){activeApp=id;selectedNode=null;render();return;}
      if(node.expected==='')return;
      const owning=visible.reports.find(r=>r.root===activeApp&&r.checks.some(c=>c.id===id))??visible.reports.find(r=>r.checks.some(c=>c.id===id));
      if(owning){activeApp=owning.root;selectedNode=id;render();}
    };
    group.addEventListener('click',activate);group.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();activate();}});
    svg.append(group);
  }
  $('graph').replaceChildren(svg);
}
function renderEvidence(check) {
  $('evidence-title').textContent=pretty(check.id);setStatus($('evidence-status'),check.status);
  $('source').textContent=check.source;
  $('witness').replaceChildren(...check.witness.map(id=>textElement('span',pretty(id))));
  $('required').textContent=check.expected;$('observed').textContent=check.known?check.observed:'Observation withheld / unknown';
  $('observed-label').textContent=overrides[check.id]?'HYPOTHETICAL OBSERVATION':'OBSERVED VALUE';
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
  const exportData={format:'restoreset-findings-v1',engine_version:result.version,evidence:bundle,original:result.original,hypothetical_observations:overrides,hypothetical:result.hypothetical,limits:'Declared schema and file-digest checks only; does not certify recoverability. Hypothetical observations are not actual repairs.'};
  downloadJson('restoreset-findings.json',exportData);
};
try {
  startWorker();
  const response=await fetch('./data/fixtures.json');if(!response.ok)throw Error('Could not load the example evidence.');
  fixtures=await response.json();
  for(const item of fixtures){
    const button=textElement('button',item.label);button.dataset.id=item.id;button.setAttribute('aria-pressed','false');
    button.onclick=()=>{try{load(item.bundle,item.id);}catch(error){showError(error.message);}};$('scenarios').append(button);
  }
  load(fixtures[0].bundle,fixtures[0].id);
} catch(error){showError(error.message);}
