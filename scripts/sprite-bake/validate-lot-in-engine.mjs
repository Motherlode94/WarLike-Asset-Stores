// Real-browser check (Playwright + Chrome) of a lot of sprites baked from the GLB masters, in WarLike Engine itself.
// The listed 32 px/m pages are imported through Engine's own zip input with their clips and sockets; each mounted layer
// is attached by Sprite Socket 2D to its base's mount_<layer> socket and must sit on it; the chosen clips play in Play
// with no console error. A screenshot is written next to the spec.
// Usage: WARLIKE_ENGINE=<Engine checkout> WARLIKE_STORE=<Store checkout> node validate-lot-in-engine.mjs <spec.json>
//   spec: {"pages":["military-aircraft/animations/attack-helicopter.iso.32", …],
//          "attach":[["military-aircraft/animations/attack-helicopter.rotor.iso.32","military-aircraft/animations/attack-helicopter.iso.32","mount_rotor"]],
//          "play":{"<page>":"<clip>"}, "screenshot":"/tmp/lot.png"}
import {createServer} from 'node:http';import {readFile,stat} from 'node:fs/promises';import path from 'node:path';import assert from 'node:assert/strict';
const engine=path.resolve(process.env.WARLIKE_ENGINE||'../WarLike-Engine'),store=path.resolve(process.env.WARLIKE_STORE||'.');
const {chromium}=await import(path.join(engine,'node_modules','playwright','index.mjs')).catch(()=>import('playwright'));
const spec=JSON.parse(await readFile(process.argv[2],'utf8'));
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.wasm':'application/wasm','.png':'image/png','.svg':'image/svg+xml'};
const server=createServer(async(req,res)=>{try{const url=decodeURIComponent(new URL(req.url,'http://x').pathname),base=url.startsWith('/store/')?store:engine,rel=url.startsWith('/store/')?url.slice(6):url;let f=path.resolve(base,'.'+rel);if((await stat(f)).isDirectory())f=path.join(f,'index.html');res.setHeader('Content-Type',mime[path.extname(f)]||'application/octet-stream');res.end(await readFile(f))}catch{res.writeHead(404).end()}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port;
const b=await chromium.launch({executablePath:process.env.WARLIKE_CHROMIUM||undefined,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader']});const page=await (await b.newContext({viewport:{width:1400,height:900}})).newPage();
const errs=[];page.on('pageerror',e=>errs.push(e.message));page.on('console',m=>{if(m.type()==='error'&&!/404|Failed to load/.test(m.text()))errs.push(m.text())});page.on('dialog',d=>d.accept());
try{
 await page.goto(origin+'/',{waitUntil:'load'});await page.locator('#hubOverlay .hub-window').first().waitFor();
 const I=p=>`(globalThis.__WARLIKE_IMPORT__?globalThis.__WARLIKE_IMPORT__('${p}'):import('${p}'))`;
 const st=code=>page.evaluate(`(async()=>{const {state,notify}=await ${I('/js/core/state.js')};${code}})()`);
 await page.evaluate(`(async()=>{(await ${I('/js/core/project-hub.js')}).createProject('Sprites GLB','2d')})()`);if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});
 await page.waitForTimeout(1000);
 const R='/store/assets/free/warlike-originals-2d/master-sprites/';
 const made=await page.evaluate(async({R,pages})=>{const S=await import('/store/sprite-sheet.js');
  const b64=u8=>{let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return btoa(t)};
  const out=[];for(const p of pages){const name=p.split('/').pop();const png=new Uint8Array(await (await fetch(R+p+'.png')).arrayBuffer()),json=new Uint8Array(await (await fetch(R+p+'.sprites.json')).arrayBuffer());
   out.push({filename:name+'.zip',b64:b64(S.storedZip([{name:name+'.png',bytes:png},{name:name+'.sprites.json',bytes:json}]))})}return out},{R,pages:spec.pages});
 await page.locator('.free-sprite-import input[type=file]').first().setInputFiles(made.map(m=>({name:m.filename,mimeType:'application/zip',buffer:Buffer.from(m.b64,'base64')})));
 for(let t=0;t<120;t++){if(await st(`return state.entities.filter(o=>o.spriteAnimation2d).length`)>=spec.pages.length)break;await page.waitForTimeout(250)}
 const info=await st(`return state.entities.filter(o=>o.spriteAnimation2d).map(o=>({name:o.name,clips:(o.spriteAnimation2d.clips||[]).map(c=>c.name),sockets:Object.keys(o.spriteAnimation2d.sockets||{})}))`);
 assert.equal(info.length,spec.pages.length,'every page imported');
 const nm=p=>p.split('/').pop();
 for(const [p,clip] of Object.entries(spec.play||{}))assert.ok(info.find(o=>o.name===nm(p))?.clips.includes(clip),nm(p)+' has '+clip);
 for(const [child,base,socket] of spec.attach||[])assert.ok(info.find(o=>o.name===nm(base))?.sockets.includes(socket),nm(base)+' has '+socket);
 await st(`const A=await ${I('/js/core/sprite-animation-2d.js')};const ents=state.entities.filter(o=>o.spriteAnimation2d);const g=n=>ents.find(o=>o.name===n);
  const attach=${JSON.stringify((spec.attach||[]).map(([c,b,s])=>[nm(c),nm(b),s]))},play=${JSON.stringify(Object.fromEntries(Object.entries(spec.play||{}).map(([p,c])=>[nm(p),c])))};
  const children=new Set(attach.map(a=>a[0]));let i=0;
  for(const o of ents){if(children.has(o.name))continue;Object.assign(o,{x:60+(i%4)*330,y:60+Math.floor(i/4)*280});i++}
  for(const [c,b,s] of attach){g(c).socket2d={enabled:true,targetId:g(b).id,socket:s,offset:[0,0],rotationOffset:0,followRotation:false}}
  for(const [n,c] of Object.entries(play))A.switchSpriteClip2d(g(n).spriteAnimation2d,c);
  state.selected=[];state.camera.x=0;state.camera.y=0;state.camera.zoom=1;notify()`);
 await page.waitForTimeout(400);await page.locator('#play').click();await page.waitForTimeout(1000);
 const placed=await st(`const S=await ${I('/js/core/sprite-sockets-2d.js')};const g=n=>state.entities.find(o=>o.name===n);
  return ${JSON.stringify((spec.attach||[]).map(([c,b,s])=>[nm(c),nm(b),s]))}.map(([c,b,s])=>{const t=g(c),h=g(b),p=S.spriteSocketWorld2d(h,s,performance.now()/1000,true);return {c,d:p?Math.hypot(t.x+t.w/2-p.x,t.y+t.h/2-p.y):null}})`);
 for(const p of placed)assert.ok(p.d!==null&&p.d<1.5,p.c+' sits on its mount socket ('+p.d+')');
 if(spec.screenshot)await page.screenshot({path:spec.screenshot});
 await page.locator('#play').click();await page.waitForTimeout(300);
 assert.deepEqual(errs,[]);
 console.log('lot in Engine: OK',JSON.stringify(info.map(o=>o.name+':'+o.clips.length+' clips/'+o.sockets.length+' sockets')),JSON.stringify(placed));
}finally{await b.close();server.close()}
