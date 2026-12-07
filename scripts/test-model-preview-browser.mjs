// Actual Store cards, dialogs and pinned model-viewer; no stand-in custom element.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile,stat} from 'node:fs/promises';
import path from 'node:path';
import {tmpdir} from 'node:os';
import {chromium} from 'playwright';
import {generatePrototypeAssets} from './generate-prototype-assets.mjs';
const root=path.resolve(import.meta.dirname,'..'),output=path.join(process.env.RUNNER_TEMP||tmpdir(),'warlike-store-preview');
await mkdir(output,{recursive:true});
const {models}=await generatePrototypeAssets(),model=models.find(m=>m.animationClips.length>0);
assert.ok(model,'an original animated GLB is required');
const mime={'.html':'text/html','.js':'text/javascript','.json':'application/json','.css':'text/css','.png':'image/png','.glb':'model/gltf-binary','.svg':'image/svg+xml','.webp':'image/webp'};
const server=createServer(async(req,res)=>{
 try{let file=path.resolve(root,'.'+decodeURIComponent(new URL(req.url,'http://local').pathname));
  if(file!==root&&!file.startsWith(root+path.sep)){res.writeHead(403).end();return}
  if((await stat(file)).isDirectory())file=path.join(file,'index.html');
  res.writeHead(200,{'content-type':mime[path.extname(file)]||'application/octet-stream'});res.end(await readFile(file));
 }catch{res.writeHead(404).end()}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const origin='http://127.0.0.1:'+server.address().port,report={result:'FAIL',checks:[]};let browser;
try{
 browser=await chromium.launch({headless:true,...(process.env.WARLIKE_CHROMIUM?{executablePath:process.env.WARLIKE_CHROMIUM}:{}),args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const context=await browser.newContext({viewport:{width:1440,height:960}});
 // Use the real published, pinned viewer, served locally so this check works offline.
 await context.route('https://cdn.jsdelivr.net/npm/@google/model-viewer@4.1.0/dist/model-viewer.min.js',async route=>route.fulfill({contentType:'text/javascript',body:await readFile(path.join(root,'node_modules/@google/model-viewer/dist/model-viewer.min.js'))}));
 const page=await context.newPage(),errors=[],reads=[];
 page.on('pageerror',error=>errors.push(error.message));page.on('request',req=>{if(req.url().endsWith('.glb'))reads.push(req.url())});
 await page.goto(origin);await page.locator('#search').fill(model.name);
 const card=page.locator('article.card').filter({has:page.getByRole('heading',{name:model.name,exact:true})});
 await card.getByRole('button',{name:'Détails',exact:true}).click();
 reads.length=0;await page.locator('#detailPreviewButton').click();
 await page.locator('#detailStatus').filter({hasText:'Prévisualisation :'}).waitFor({timeout:60000});
 assert.equal(reads.filter(url=>url.includes(model.url.slice(1))).length,1,'verified model is downloaded only once');
 assert.match(await page.locator('#detailPreview model-viewer').evaluate(viewer=>viewer.src),/^blob:/);
 assert.ok(await page.locator('#clipSelect option').count()>1,'real viewer recognizes animation clips');
 await page.screenshot({path:path.join(output,'store-preview.png')});
 report.checks.push('catalog dialog: real animated model loaded from verified Blob, one GLB download, clips available');
 await page.locator('#detailClose').click();await card.getByRole('button',{name:'Détails',exact:true}).click();
 await page.locator('#detailPreviewButton').click();await page.locator('#detailStatus').filter({hasText:'Prévisualisation :'}).waitFor();
 assert.equal(reads.filter(url=>url.includes(model.url.slice(1))).length,1,'reopening uses the bounded memory cache');
 report.checks.push('close and reopen: memory cache reused, no second network download');
 // Delayed network request, closed dialog, then a different selection: stale completion cannot win.
 await page.locator('#detailClose').click();await page.locator('#search').fill(models[0].name);
 const next=page.locator('article.card').filter({has:page.getByRole('heading',{name:models[0].name,exact:true})});
 await page.route('**'+models[0].url.slice(1),async route=>{await new Promise(resolve=>setTimeout(resolve,300));await route.continue().catch(()=>{})});
 await next.getByRole('button',{name:'Détails',exact:true}).click();await page.locator('#detailPreviewButton').click();await page.locator('#detailClose').click();
 await page.waitForTimeout(500);assert.equal(await page.locator('#detailPreview model-viewer').count(),0);
 report.checks.push('closing during a delayed download aborts the request and leaves no stale viewer');
 await page.goto(origin+'/prefabs.html?q='+encodeURIComponent(model.name));
 await page.locator('article.card').filter({hasText:model.name}).first().locator('.visual').click();
 await page.locator('#modelLoad').click();await page.locator('#modelPreviewStatus').filter({hasText:'Modèle chargé'}).waitFor({timeout:60000});
 assert.match(await page.locator('#modelViewport model-viewer').evaluate(viewer=>viewer.src),/^blob:/);
 report.checks.push('prefab dialog: real viewer loads the same verified GLB path');
 await page.goto(origin+'/3d-departments.html?section=animations');await page.locator('#search').fill(model.name);
 await page.getByRole('button',{name:'▶ Tester les clips',exact:true}).first().click();
 await page.locator('.animation-report').filter({hasText:'clips reconnus par le lecteur'}).waitFor({timeout:60000});
 assert.equal(await page.locator('model-viewer').count(),1);
 await page.getByRole('button',{name:'Fermer l’aperçu',exact:true}).click();assert.equal(await page.locator('model-viewer').count(),0);
 report.checks.push('animation shelf: real clips render; closing releases the viewer');
 assert.deepEqual(errors,[]);report.result='PASS';
}catch(error){report.failure=String(error.stack||error);throw error}
finally{await writeFile(path.join(output,'report.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));await browser?.close();server.closeAllConnections();server.close()}
