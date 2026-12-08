// Real-browser check (Playwright + Chrome) of the sprites baked from the GLB masters in WarLike Engine: 32 px/m pages are
// imported through Engine's own zip input (8 orientations, clips, sockets); the turret layer is attached by Sprite Socket 2D
// to the base's mount_turret socket, sits on it, sweeps in Play; the checkpoint barrier opens.
// Usage: WARLIKE_ENGINE=<Engine checkout> node scripts/sprite-bake/validate-masters-in-engine.mjs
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
await page.evaluate(`(async()=>{(await ${I('/js/core/project-hub.js')}).createProject('Sprites GLB','2d')})()`);if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});
await page.waitForTimeout(1200);
const R='/store/assets/free/warlike-originals-2d/master-sprites/';
const PAGES=[['vehicles/main-battle-tank/','main-battle-tank.iso.32'],['structures/checkpoint/','checkpoint.iso.32']];
const {readdirSync,readFileSync}=await import('node:fs');const mbt=path.join(store,'assets/free/warlike-originals-2d/master-sprites/vehicles/main-battle-tank');
const turretPage=readdirSync(mbt).filter(f=>/turret\.iso\.32.*\.sprites\.json$/.test(f)).find(f=>JSON.parse(readFileSync(path.join(mbt,f),'utf8')).spriteAnimation2d.clips.some(c=>c.name==='TurretSweep_se'));
PAGES.push(['vehicles/main-battle-tank/',turretPage.replace('.sprites.json','')]);
const made=await page.evaluate(async({R,PAGES})=>{const S=await import('/store/sprite-sheet.js');
 const b64=u8=>{let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return btoa(t)};
 const out=[];for(const [dir,stem] of PAGES){const png=new Uint8Array(await (await fetch(R+dir+stem+'.png')).arrayBuffer()),json=new Uint8Array(await (await fetch(R+dir+stem+'.sprites.json')).arrayBuffer());
  out.push({filename:stem+'.zip',b64:b64(S.storedZip([{name:stem+'.png',bytes:png},{name:stem+'.sprites.json',bytes:json}]))})}return out},{R,PAGES});
await page.locator('.free-sprite-import input[type=file]').first().setInputFiles(made.map(m=>({name:m.filename,mimeType:'application/zip',buffer:Buffer.from(m.b64,'base64')})));
for(let t=0;t<80;t++){if(await st(`return state.entities.filter(o=>o.spriteAnimation2d).length`)>=PAGES.length)break;await page.waitForTimeout(250)}
const info=await st(`return state.entities.filter(o=>o.spriteAnimation2d).map(o=>({name:o.name,clips:(o.spriteAnimation2d.clips||[]).map(c=>c.name),sockets:Object.keys(o.spriteAnimation2d.sockets||{})}))`);
assert.equal(info.length,PAGES.length);
const hull=info.find(o=>o.name==='main-battle-tank.iso.32'),tur=info.find(o=>o.name.includes('turret'));
for(const o of ['e','se','s','sw','w','nw','n','ne'])assert.ok(hull.clips.includes('Drive_'+o)&&hull.clips.includes('Reverse_'+o),'hull '+o);
assert.ok(hull.sockets.includes('mount_turret')&&hull.sockets.includes('exhaust'),'hull sockets '+hull.sockets);
assert.ok(tur.clips.includes('TurretSweep_se')&&tur.sockets.includes('muzzle'),'turret clips and muzzle socket');
assert.ok(info.find(o=>o.name==='checkpoint.iso.32').clips.includes('BarrierOpen_sw'),'checkpoint barrier');
await st(`const A=await ${I('/js/core/sprite-animation-2d.js')};const g=n=>state.entities.find(o=>o.name===n);const h=g('main-battle-tank.iso.32'),t=state.entities.find(o=>o.name.includes('turret')),c=g('checkpoint.iso.32');
 Object.assign(h,{x:200,y:200});Object.assign(c,{x:620,y:180});
 t.socket2d={enabled:true,targetId:h.id,socket:'mount_turret',offset:[0,0],rotationOffset:0,followRotation:false};
 A.switchSpriteClip2d(h.spriteAnimation2d,'Drive_se');A.switchSpriteClip2d(t.spriteAnimation2d,'TurretSweep_se');A.switchSpriteClip2d(c.spriteAnimation2d,'BarrierOpen_sw');
 state.selected=[];state.camera.x=0;state.camera.y=0;state.camera.zoom=1;notify()`);
await page.waitForTimeout(400);await page.locator('#play').click();await page.waitForTimeout(900);
const where=`const S=await ${I('/js/core/sprite-sockets-2d.js')};const h=state.entities.find(o=>o.name==='main-battle-tank.iso.32'),t=state.entities.find(o=>o.name.includes('turret'));const s=S.spriteSocketWorld2d(h,'mount_turret',performance.now()/1000,true);return {part:[t.x+t.w/2,t.y+t.h/2],socket:s&&[s.x,s.y]}`;
const p1=await st(where);assert.ok(p1.socket&&Math.hypot(p1.part[0]-p1.socket[0],p1.part[1]-p1.socket[1])<1.5,'the turret sits on mount_turret: '+JSON.stringify(p1));
await page.screenshot({path:'/tmp/masters-play.png'});
await page.locator('#play').click();await page.waitForTimeout(300);
assert.deepEqual(errs,[]);console.log('GLB master sprites in Engine: OK',JSON.stringify(info.map(o=>o.name+':'+o.clips.length+' clips, '+o.sockets.length+' sockets')),JSON.stringify(p1));
await b.close();server.close();
