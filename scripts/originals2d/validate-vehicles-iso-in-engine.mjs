// Real-browser check (Playwright + Chrome) of the WAR MILITARY COLLECTION isometric vehicles (MIL.07) in WarLike Engine: hull
// and turret sheets are imported through Engine's own zip input with their 8-direction clips and sockets; each turret is
// attached to the hull socket of the same name (Sprite Socket 2D), lands on it, follows the hull in Play and moves to the
// new mount point when the hull turns to another direction.
// Usage: WARLIKE_ENGINE=<Engine checkout> node scripts/originals2d/validate-vehicles-iso-in-engine.mjs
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
await page.evaluate(`(async()=>{(await ${I('/js/core/project-hub.js')}).createProject('Vehicules iso','2d')})()`);if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});
await page.waitForTimeout(1200);
const P='free-wlo2d-vehicles-iso-';
const PAIRS=[['char-combat-principal','tourelle'],['lance-roquettes','tourelle'],['radar-mobile','antenne'],['robot-deminage','bras']];
const IDS=PAIRS.flatMap(([h,t])=>[P+h,P+h+'-'+t]).concat([P+'mrap',P+'obusier-tracte',P+'obusier-tracte-canon']);
const made=await page.evaluate(async ids=>{const S=await import('/store/sprite-sheet.js');const list=await (await fetch('/store/assets/free/warlike-originals-2d/vehicles-iso/sprites.json')).json();
 const b64=u8=>{let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return btoa(t)};
 const out=[];for(const id of ids){const a=list.find(x=>x.id===id);const {filename,bytes}=await S.engineSheetZip(a,{resolve:p=>'/store/'+p.replace(/^\.\//,'')});out.push({filename,b64:b64(bytes)})}return out},IDS);
await page.locator('.free-sprite-import input[type=file]').first().setInputFiles(made.map(m=>({name:m.filename,mimeType:'application/zip',buffer:Buffer.from(m.b64,'base64')})));
for(let t=0;t<80;t++){if(await st(`return state.entities.filter(o=>o.spriteAnimation2d).length`)>=IDS.length)break;await page.waitForTimeout(250)}
const info=await st(`return state.entities.filter(o=>o.spriteAnimation2d).map(o=>({name:o.name,clips:(o.spriteAnimation2d.clips||[]).map(c=>c.name),sockets:Object.keys(o.spriteAnimation2d.sockets||{})}))`);
assert.equal(info.length,IDS.length);
const by=n=>info.find(o=>o.name===n);
for(const [h,t] of PAIRS){
 assert.equal(by(h).clips.length,40,h+': 5 clips × 8 directions');assert.ok(by(h).sockets.includes(t),h+' socket '+t);
 assert.ok(by(h+'-'+t).clips.includes('idle_ne')&&by(h+'-'+t).clips.includes('destroyed_sw'),h+'-'+t+' turret clips');
}
assert.ok(by('char-combat-principal-tourelle').sockets.includes('muzzle'));assert.ok(by('radar-mobile-antenne').clips.includes('radar_se'));
// Scene: every part rides its hull's socket; hulls move and fire in different directions.
await st(`const A=await ${I('/js/core/sprite-animation-2d.js')};const g=n=>state.entities.find(o=>o.name===n);
 const spots={'char-combat-principal':[260,260],'lance-roquettes':[700,260],'radar-mobile':[1100,260],'robot-deminage':[260,620],'mrap':[620,620],'obusier-tracte':[980,620]};
 for(const [n,[x,y]] of Object.entries(spots)){const o=g(n);Object.assign(o,{x:x-o.w/2,y:y-o.h/2})}
 const pairs=${JSON.stringify(PAIRS)}.concat([['obusier-tracte','canon']]);
 for(const [h,t] of pairs){const hull=g(h),part=g(h+'-'+t);part.socket2d={enabled:true,targetId:hull.id,socket:t,offset:[0,0],rotationOffset:0,followRotation:false}}
 A.switchSpriteClip2d(g('char-combat-principal').spriteAnimation2d,'move_se');A.switchSpriteClip2d(g('char-combat-principal-tourelle').spriteAnimation2d,'attack_e');
 A.switchSpriteClip2d(g('lance-roquettes').spriteAnimation2d,'idle_sw');A.switchSpriteClip2d(g('lance-roquettes-tourelle').spriteAnimation2d,'attack_sw');
 A.switchSpriteClip2d(g('radar-mobile').spriteAnimation2d,'idle_s');A.switchSpriteClip2d(g('radar-mobile-antenne').spriteAnimation2d,'radar_s');
 A.switchSpriteClip2d(g('robot-deminage').spriteAnimation2d,'move_ne');A.switchSpriteClip2d(g('robot-deminage-bras').spriteAnimation2d,'attack_ne');
 A.switchSpriteClip2d(g('mrap').spriteAnimation2d,'move_damaged_w');
 A.switchSpriteClip2d(g('obusier-tracte').spriteAnimation2d,'idle_nw');A.switchSpriteClip2d(g('obusier-tracte-canon').spriteAnimation2d,'attack_nw');
 state.selected=[];state.camera.x=0;state.camera.y=0;state.camera.zoom=1;notify()`);
await page.waitForTimeout(400);
await page.locator('#play').click();await page.waitForTimeout(900);
// The turret's pivot sits on the hull's socket of the frame drawn now.
const where=`const S=await ${I('/js/core/sprite-sockets-2d.js')};const g=n=>state.entities.find(o=>o.name===n);const h=g('char-combat-principal'),t=g('char-combat-principal-tourelle');
 const s=S.spriteSocketWorld2d(h,'tourelle',performance.now()/1000,true);
 return {hull:[h.x,h.y],part:[t.x+t.w/2,t.y+t.h/2],socket:s&&[s.x,s.y]}`;
const p1=await st(where);assert.ok(p1.socket&&Math.hypot(p1.part[0]-p1.socket[0],p1.part[1]-p1.socket[1])<1.5,'the turret ring sits on the hull socket: '+JSON.stringify(p1));await page.screenshot({path:'/tmp/vehicles-iso-play-1.png'});
await st(`const h=state.entities.find(o=>o.name==='char-combat-principal');h.x+=80;h.y+=40;notify()`);await page.waitForTimeout(300);
const p2=await st(where);
assert.ok(Math.abs(p2.part[0]-p1.part[0]-80)<1.5&&Math.abs(p2.part[1]-p1.part[1]-40)<1.5,'the turret follows the hull: '+JSON.stringify([p1,p2]));
await st(`const A=await ${I('/js/core/sprite-animation-2d.js')};const h=state.entities.find(o=>o.name==='char-combat-principal');A.switchSpriteClip2d(h.spriteAnimation2d,'idle_n');notify()`);
await page.waitForTimeout(300);const p3=await st(where);assert.ok(Math.hypot(p3.part[0]-p3.socket[0],p3.part[1]-p3.socket[1])<1.5,'still on the socket after the turn');
assert.ok(Math.hypot(p3.part[0]-p2.part[0],p3.part[1]-p2.part[1])>2,'the mount point moves when the hull turns: '+JSON.stringify([p2,p3]));
await page.screenshot({path:'/tmp/vehicles-iso-play-2.png'});
await page.locator('#play').click();await page.waitForTimeout(400);
assert.deepEqual(errs,[]);
console.log('isometric vehicles in Engine: OK',JSON.stringify(info.map(o=>o.name+':'+o.clips.length+' clips, '+o.sockets.length+' sockets')),JSON.stringify([p1,p2,p3]));
await b.close();server.close();
