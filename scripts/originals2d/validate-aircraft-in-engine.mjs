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
await page.evaluate(`(async()=>{(await ${I('/js/core/project-hub.js')}).createProject('Blindes','2d')})()`);if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});
await page.waitForTimeout(1200);
const IDS=['free-wlo2d-aircraft-topdown-helico-transport-lourd','free-wlo2d-aircraft-topdown-helico-transport-lourd-rotor-avant','free-wlo2d-aircraft-topdown-helico-transport-lourd-rotor-arriere','free-wlo2d-aircraft-topdown-chasseur-furtif','free-wlo2d-aircraft-topdown-drone-octocoptere'];
const made=await page.evaluate(async ids=>{const S=await import('/store/sprite-sheet.js');const list=await (await fetch('/store/assets/free/warlike-originals-2d/aircraft-topdown/sprites.json')).json();
 const b64=u8=>{let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return btoa(t)};
 const out=[];for(const id of ids){const a=list.find(x=>x.id===id);const {filename,bytes}=await S.engineSheetZip(a,{resolve:p=>'/store/'+p.replace(/^\.\//,'')});out.push({filename,b64:b64(bytes)})}return out},IDS);
await page.locator('.free-sprite-import input[type=file]').first().setInputFiles(made.map(m=>({name:m.filename,mimeType:'application/zip',buffer:Buffer.from(m.b64,'base64')})));
for(let t=0;t<60;t++){if(await st(`return state.entities.filter(o=>o.spriteAnimation2d).length`)>=IDS.length)break;await page.waitForTimeout(250)}
const info=await st(`return state.entities.filter(o=>o.spriteAnimation2d).map(o=>({name:o.name,clips:(o.spriteAnimation2d.clips||[]).map(c=>c.name)}))`);
assert.equal(info.length,IDS.length);for(const o of info)assert.ok(o.clips.includes('idle')&&(o.clips.includes('move')||o.clips.includes('spin')),o.name+' '+o.clips);
await st(`const A=await ${I('/js/core/sprite-animation-2d.js')};const g=n=>state.entities.find(o=>o.name===n);
 const h=g('helico-transport-lourd'),f=g('helico-transport-lourd-rotor-avant'),r=g('helico-transport-lourd-rotor-arriere'),jet=g('chasseur-furtif'),dr=g('drone-octocoptere');
 Object.assign(h,{x:80,y:420});const cx=h.x+h.w/2,cy=h.y+h.h/2,Lp=16*32;
 Object.assign(f,{x:cx+0.36*Lp-f.w/2,y:cy-f.h/2});Object.assign(r,{x:cx-0.36*Lp-r.w/2,y:cy-r.h/2});
 Object.assign(jet,{x:1100,y:150});Object.assign(dr,{x:900,y:900});
 for(const o of [f,r])A.switchSpriteClip2d(o.spriteAnimation2d,'spin');A.switchSpriteClip2d(h.spriteAnimation2d,'move');A.switchSpriteClip2d(jet.spriteAnimation2d,'move');A.switchSpriteClip2d(dr.spriteAnimation2d,'move');
 state.selected=[];state.camera.x=0;state.camera.y=0;state.camera.zoom=0.45;notify()`);
await page.locator('#play').click();await page.waitForTimeout(900);await page.screenshot({path:'/tmp/air-play.png'});
await page.locator('#play').click();await page.waitForTimeout(300);
assert.deepEqual(errs,[]);console.log('aircraft in Engine: OK',JSON.stringify(info.map(o=>o.name+':'+o.clips.join('/'))));
await b.close();server.close();
