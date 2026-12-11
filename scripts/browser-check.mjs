import {chromium} from '@playwright/test';
import assert from 'node:assert/strict';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {resolve,extname} from 'node:path';
import {createHash} from 'node:crypto';
const args=process.argv.slice(2),value=key=>args[args.indexOf(key)+1];
const output=args.includes('--output')?value('--output'):'/tmp/restoreset-browser';
await mkdir(output,{recursive:true});
let server,url=args.includes('--url')?value('--url'):null;
if(!url){server=createServer(async(req,res)=>{try{const pathname=new URL(req.url,'http://localhost').pathname;const path=resolve('dist','.'+(pathname==='/'?'/index.html':pathname));if(!path.startsWith(resolve('dist')+'/'))throw Error('path');const data=await readFile(path);res.setHeader('Content-Type',({'.html':'text/html','.mjs':'text/javascript','.js':'text/javascript','.wasm':'application/wasm','.css':'text/css','.json':'application/json'})[extname(path)]??'application/octet-stream');res.end(data);}catch{res.statusCode=404;res.end('Not found');}});await new Promise(r=>server.listen(0,'127.0.0.1',r));url=`http://127.0.0.1:${server.address().port}/`;}
const browser=await chromium.launch({headless:true});
const results=[];
try{
 for(const width of [390,1280]){
  const page=await browser.newPage({viewport:{width,height:900},deviceScaleFactor:1});const errors=[];page.on('pageerror',error=>errors.push(error.message));
  const response=await page.goto(url,{waitUntil:'networkidle'});assert.equal(response.status(),200);
  await page.getByText('12 documents | 9 match | 3 fail',{exact:true}).waitFor();
  assert.match(await page.locator('#engine').innerText(),/Relate 1\.5\.0/);
  assert.equal(await page.locator('.graph-node[data-node^="document:"]').count(),12);
  const order=await page.locator('.graph-node[data-node^="document:"]').evaluateAll(els=>els.map(el=>el.dataset.node));
  assert.deepEqual(order.slice(0,3),['document:10','document:11','document:12']);
  assert.equal(await page.getByRole('button',{name:'Explore the sample',exact:true}).isVisible(),true);
  const copy=await page.locator('#matching-copy').innerText();assert.equal(copy,'Matching copy found: backups/2026-12-11/originals/document-10.txt');
  const layout=await page.evaluate(()=>{const graph=document.querySelector('#graph').getBoundingClientRect();return {viewport:innerWidth,document:document.documentElement.scrollWidth,graph:{left:graph.left,right:graph.right},fits:[...document.querySelectorAll('.graph-node')].every(el=>{const r=el.getBoundingClientRect();return r.left>=graph.left&&r.right<=graph.right;})};});
  assert.equal(layout.document,layout.viewport);assert.ok(layout.fits);
  const image=`${output}/workbench-${width}.png`;await page.screenshot({path:image,fullPage:true,animations:'disabled'});
  await page.locator('[data-node="document:11"]').click();assert.equal(await page.locator('#evidence-title').innerText(),'Document 11');assert.ok(await page.locator('[data-node="database"]').evaluate(el=>el.classList.contains('impact-node')));await page.locator('.witness-edge').first().waitFor({state:'attached'});assert.ok(await page.locator('.witness-edge').count()>0);
  await page.getByRole('button',{name:'Simulate matching value',exact:true}).click();await page.getByText('12 documents | 10 match | 2 fail',{exact:true}).waitFor();assert.match(await page.locator('#hypothesis').innerText(),/Original evidence stays unchanged/);
  await page.getByRole('button',{name:'Reset what-if',exact:true}).click();await page.getByText('12 documents | 9 match | 3 fail',{exact:true}).waitFor();
  await page.emulateMedia({reducedMotion:'no-preference'});const normalTransition=await page.locator('.graph-node').first().evaluate(el=>getComputedStyle(el).transitionDuration);const normalMs=normalTransition.split(',').map(s=>parseFloat(s)*1000);assert.ok(normalMs.every(ms=>ms>=150&&ms<=250));
  await page.emulateMedia({reducedMotion:'reduce'});const reduced=await page.locator('.graph-node').first().evaluate(el=>getComputedStyle(el).transitionDuration);assert.equal(reduced,'0s');
  await page.getByRole('button',{name:'Withhold observation',exact:true}).click();await page.getByText('12 documents | 9 match | 2 fail | 1 unknown',{exact:true}).waitFor();await page.getByRole('button',{name:'Reset what-if',exact:true}).click();await page.getByText('12 documents | 9 match | 3 fail',{exact:true}).waitFor();
  const contrast=await page.evaluate(()=>{const channel=v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;};const luminance=rgb=>rgb.slice(0,3).map(channel).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);return ['contradicted','unknown','compatible'].map(status=>{const el=document.createElement('span');el.className=`status ${status}`;el.textContent=status;document.body.append(el);const style=getComputedStyle(el),fg=style.color,bg=style.backgroundColor;el.remove();const a=luminance(fg.match(/[\d.]+/g).map(Number)),b=luminance(bg.match(/[\d.]+/g).map(Number));return {status,foreground:fg,background:bg,ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)};});});
  assert.ok(contrast.every(c=>c.ratio>=4.5));
  const manifest=await (await page.request.get(new URL('./data/sample.json',url).href)).json();delete manifest.matching_copies;
  await page.locator('#file').setInputFiles({name:'without-copies.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(manifest))});await page.getByText('SUPPLIED REQUIREMENTS / LOCAL ANALYSIS',{exact:true}).waitFor();await page.getByText('12 documents | 9 match | 3 fail',{exact:true}).waitFor();await page.locator('#matching-copy').waitFor({state:'hidden'});assert.equal(await page.locator('#matching-copy').isVisible(),false);
  assert.deepEqual(errors,[]);
  results.push({url:page.url(),width,layout,summary:'12 documents | 9 match | 3 fail',failureOrder:order.slice(0,3),matchingCopy:copy,copyAbsentPanelHidden:true,normalTransitionMs:normalMs,reducedMotionTransition:reduced,contrast,screenshot:image.split('/').at(-1),sha256:createHash('sha256').update(await readFile(image)).digest('hex'),pageErrors:errors});await page.close();
 }
 await writeFile(`${output}/browser-results.json`,JSON.stringify({browser:browser.version(),headless:true,results},null,2)+'\n');console.log(JSON.stringify({headless:true,viewports:results.map(r=>r.width),horizontalOverflow:false,contrast:results[0].contrast.map(c=>({status:c.status,ratio:Number(c.ratio.toFixed(2))})),checks:'passed',output}));
}finally{await browser.close();if(server)await new Promise(r=>server.close(r));}
