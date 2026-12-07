// Real-browser check (Playwright + Chrome): an Unseen sheet imported into WarLike Engine keeps its sprite sockets;
// a Light 2D attached in the Inspector with « Sprite Socket 2D » follows the hand in Play and can be switched off.
// Usage: node scripts/originals2d/validate-sockets-in-engine.mjs (paths below: Engine and Store checkouts).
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
await page.evaluate(`(async()=>{(await ${I('/js/core/project-hub.js')}).createProject('Sockets','2d')})()`);if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});
await page.waitForTimeout(1200);
const made=await page.evaluate(async()=>{const S=await import('/store/sprite-sheet.js');const list=await (await fetch('/store/assets/free/warlike-originals-2d/the-unseen/sprites.json')).json();
 const b64=u8=>{let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return btoa(t)};
 const out=[];for(const id of ['free-wlo2d-the-unseen-enqueteuse','free-wlo2d-the-unseen-spectre']){const a=list.find(x=>x.id===id);const {filename,bytes}=await S.engineSheetZip(a,{resolve:p=>'/store/'+p.replace(/^\.\//,'')});out.push({filename,b64:b64(bytes),preset:a.light2dPreset})}return out});
await page.locator('.free-sprite-import input[type=file]').first().setInputFiles(made.map(m=>({name:m.filename,mimeType:'application/zip',buffer:Buffer.from(m.b64,'base64')})));
for(let t=0;t<40;t++){if(await st(`return state.entities.filter(o=>o.spriteAnimation2d).length`)>=2)break;await page.waitForTimeout(250)}
const sockets=await st(`const o=state.entities.find(o=>o.name==='enqueteuse');return Object.keys(o.spriteAnimation2d.sockets||{})`);
assert.deepEqual(sockets.sort(),['body','hand','head','light'],'Engine kept the sockets of the imported sheet');
const preset=made[0].preset.light2d;
await st(`const hero=state.entities.find(o=>o.name==='enqueteuse'),ghost=state.entities.find(o=>o.name==='spectre');hero.x=330;hero.y=250;hero.w=288;hero.h=288;ghost.x=760;ghost.y=230;ghost.w=216;ghost.h=240;
 const A=await ${I('/js/core/sprite-animation-2d.js')};A.switchSpriteClip2d(hero.spriteAnimation2d,'walk');
 state.entities.push({id:state.nextId++,name:'Ambiance',type:'object',x:0,y:0,w:10,h:10,color:'#0000',visible:false,light2d:{enabled:true,lightType:'global',color:'#33405e',intensity:0.3}});
 const torch={id:state.nextId++,name:'Torche',type:'object',x:10,y:10,w:10,h:10,color:'#0000',visible:false,light2d:${JSON.stringify(preset)}};state.entities.push(torch);state.selected=[torch.id];state.camera.x=0;state.camera.y=0;state.camera.zoom=1;notify()`);
await page.waitForTimeout(500);
// Inspector, like a user: add the component, pick the animated object and its « light » socket
const panel=page.locator('details.inspector-component',{hasText:'Sprite Socket 2D'});
await panel.locator('summary').click().catch(()=>{});await panel.getByRole('button',{name:'+ Ajouter Sprite Socket 2D'}).click();
const heroId=await st(`return state.entities.find(o=>o.name==='enqueteuse').id`);
await page.locator('select[aria-label="GameObject animé du socket 2D"]').selectOption(String(heroId));
await page.locator('select[aria-label="Socket du sprite"]').selectOption('light');
const comp=await st(`return state.entities.find(o=>o.name==='Torche').socket2d`);
assert.deepEqual([comp.targetId,comp.socket,comp.rotationOffset],[heroId,'light',90],'Inspector wrote the component (rotation offset 90 for a Light 2D)');
await page.locator('#play').click();await page.waitForTimeout(700);
const p1=await st(`const t=state.entities.find(o=>o.name==='Torche');return [t.x,t.y,t.rotation]`);await page.screenshot({path:'/tmp/socket-play-1.png'});
await page.waitForTimeout(230);const p2=await st(`const t=state.entities.find(o=>o.name==='Torche');return [t.x,t.y,t.rotation]`);await page.screenshot({path:'/tmp/socket-play-2.png'});
assert.notDeepEqual(p1,p2,'the torch follows the walking hand');
await st(`state.entities.find(o=>o.name==='Torche').light2d.enabled=false;notify()`);await page.waitForTimeout(400);await page.screenshot({path:'/tmp/socket-play-off.png'});
await page.locator('#play').click();await page.waitForTimeout(400);
console.log('sockets',sockets,'component',JSON.stringify(comp),'play',JSON.stringify(p1),JSON.stringify(p2),'errors',JSON.stringify(errs));
await b.close();server.close();
