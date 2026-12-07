// Real-browser check (Playwright + Chrome) of the WAR MILITARY COLLECTION infantry in WarLike Engine: the sheets are imported
// through Engine's own zip input with their clips and sockets; the parachute canopy is attached to the paratrooper's
// « risers » socket (Sprite Socket 2D) and follows it in Play; the heavy machine gunner deploys and fires.
// Usage: WARLIKE_ENGINE=<Engine checkout> node scripts/originals2d/validate-infantry-in-engine.mjs
import {createServer} from 'node:http';import {readFile,stat} from 'node:fs/promises';import path from 'node:path';import {chromium} from 'playwright';import assert from 'node:assert/strict';
const engine=path.resolve(process.env.WARLIKE_ENGINE||'../WarLike-Engine'),store=path.resolve(process.env.WARLIKE_STORE||'.');
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.wasm':'application/wasm','.png':'image/png','.svg':'image/svg+xml'};
const server=createServer(async(req,res)=>{try{const url=decodeURIComponent(new URL(req.url,'http://x').pathname),base=url.startsWith('/store/')?store:engine,rel=url.startsWith('/store/')?url.slice(6):url;let f=path.resolve(base,'.'+rel);if((await stat(f)).isDirectory())f=path.join(f,'index.html');res.setHeader('Content-Type',mime[path.extname(f)]||'application/octet-stream');res.end(await readFile(f))}catch{res.writeHead(404).end()}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port;
const b=await chromium.launch({executablePath:process.env.WARLIKE_CHROMIUM||undefined,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader']});const page=await (await b.newContext({viewport:{width:1400,height:900}})).newPage();
const errs=[];page.on('pageerror',e=>errs.push(e.message));page.on('console',m=>{if(m.type()==='error'&&!/404|Failed to load/.test(m.text()))errs.push(m.text())});page.on('dialog',d=>d.accept());
await page.goto(origin+'/',{waitUntil:'load'});await page.locator('#hubOverlay .hub-window').first().waitFor();
const I=p=>`(globalThis.__WARLIKE_IMPORT__?globalThis.__WARLIKE_IMPORT__('${p}'):import('${p}'))`;
const st=code=>page.evaluate(`(async()=>{const {state,notify}=await ${I('/js/core/state.js')};${code}})()`);
await page.evaluate(`(async()=>{(await ${I('/js/core/project-hub.js')}).createProject('Infanterie','2d')})()`);if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});
await page.waitForTimeout(1200);
const IDS=['free-wlo2d-infantry-usa-parachutiste','free-wlo2d-infantry-parachute','free-wlo2d-infantry-france-mitrailleur-lourd','free-wlo2d-infantry-russie-mortier','free-wlo2d-infantry-congo-grenadier'];
const made=await page.evaluate(async ids=>{const S=await import('/store/sprite-sheet.js');const list=await (await fetch('/store/assets/free/warlike-originals-2d/infantry/sprites.json')).json();
 const b64=u8=>{let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return btoa(t)};
 const out=[];for(const id of ids){const a=list.find(x=>x.id===id);const {filename,bytes}=await S.engineSheetZip(a,{resolve:p=>'/store/'+p.replace(/^\.\//,'')});out.push({filename,b64:b64(bytes)})}return out},IDS);
await page.locator('.free-sprite-import input[type=file]').first().setInputFiles(made.map(m=>({name:m.filename,mimeType:'application/zip',buffer:Buffer.from(m.b64,'base64')})));
for(let t=0;t<60;t++){if(await st(`return state.entities.filter(o=>o.spriteAnimation2d).length`)>=IDS.length)break;await page.waitForTimeout(250)}
const info=await st(`return state.entities.filter(o=>o.spriteAnimation2d).map(o=>({name:o.name,clips:(o.spriteAnimation2d.clips||[]).map(c=>c.name),sockets:Object.keys(o.spriteAnimation2d.sockets||{})}))`);
const by=n=>info.find(o=>o.name===n);
assert.ok(by('usa-parachutiste')?.clips.includes('parachute')&&by('usa-parachutiste').sockets.includes('risers'),'paratrooper: parachute clip and risers socket');
assert.deepEqual(by('parachute')?.clips,['deploy','open','collapse']);
for(const c of ['deploy','idle_deployed','attack_deployed'])assert.ok(by('france-mitrailleur-lourd').clips.includes(c)&&by('russie-mortier').clips.includes(c),c);
assert.ok(by('congo-grenadier').clips.includes('attack_gl')&&by('congo-grenadier').sockets.includes('muzzle_gl'));
// Scene: the canopy follows the paratrooper's risers socket; the gunner fires from the tripod; the mortar fires.
await st(`const A=await ${I('/js/core/sprite-animation-2d.js')};const g=n=>state.entities.find(o=>o.name===n);
 const para=g('usa-parachutiste'),can=g('parachute'),hmg=g('france-mitrailleur-lourd'),mor=g('russie-mortier'),gre=g('congo-grenadier');
 Object.assign(para,{x:120,y:330,w:144,h:144});Object.assign(can,{w:288,h:224});Object.assign(hmg,{x:420,y:470,w:216,h:144});Object.assign(mor,{x:680,y:470,w:144,h:144});Object.assign(gre,{x:900,y:470,w:144,h:144});
 A.switchSpriteClip2d(para.spriteAnimation2d,'parachute');A.switchSpriteClip2d(can.spriteAnimation2d,'open');A.switchSpriteClip2d(hmg.spriteAnimation2d,'attack_deployed');A.switchSpriteClip2d(mor.spriteAnimation2d,'attack_deployed');A.switchSpriteClip2d(gre.spriteAnimation2d,'attack_gl');
 can.socket2d={enabled:true,targetId:para.id,socket:'risers',offset:[0,0],rotationOffset:90,followRotation:true};
 state.selected=[];state.camera.x=0;state.camera.y=0;state.camera.zoom=1;notify()`);
await page.waitForTimeout(400);
await page.locator('#play').click();await page.waitForTimeout(800);
const p1=await st(`const c=state.entities.find(o=>o.name==='parachute'),p=state.entities.find(o=>o.name==='usa-parachutiste');return [c.x,c.y,p.x,p.y]`);
await page.screenshot({path:'/tmp/infantry-play-1.png'});
await st(`const p=state.entities.find(o=>o.name==='usa-parachutiste');p.y+=60;notify()`);await page.waitForTimeout(300);
const p2=await st(`const c=state.entities.find(o=>o.name==='parachute');return [c.x,c.y]`);
await page.screenshot({path:'/tmp/infantry-play-2.png'});
assert.ok(Math.abs(p2[1]-p1[1]-60)<1.5,'the canopy follows the paratrooper down: '+JSON.stringify([p1,p2]));
await page.locator('#play').click();await page.waitForTimeout(400);
assert.deepEqual(errs,[]);
console.log('infantry in Engine: OK',JSON.stringify(info.map(o=>o.name+':'+o.clips.length+' clips, '+o.sockets.length+' sockets')),JSON.stringify([p1,p2]));
await b.close();server.close();
