// Reproduction: WarLike Engine's sprite-sheet import ignores the "pivot" of a warlike.animated.sprites.v1 JSON.
// Builds in the browser a 2-cell sheet (64 × 32 cells) whose JSON declares pivot {x: 0.25, y: 0.75}, and a parent sheet
// with a socket "mount" at (40, 20) in every frame; imports both through Engine's own « Importer mes sprites PNG »
// input; attaches the child to the socket with Sprite Socket 2D; prints what Engine did and what was expected.
// Exit code 1 while the anomaly is present (expected behaviour below), 0 once Engine honours the pivot.
// Usage: WARLIKE_ENGINE=<Engine checkout> WARLIKE_STORE=<Store checkout> node scripts/sprite-bake/repro-engine-json-pivot.mjs
import {createServer} from 'node:http';import {readFile,stat} from 'node:fs/promises';import path from 'node:path';
const engine=path.resolve(process.env.WARLIKE_ENGINE||'../WarLike-Engine'),store=path.resolve(process.env.WARLIKE_STORE||'.');
const {chromium}=await import(path.join(engine,'node_modules','playwright','index.mjs')).catch(()=>import('playwright'));
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.wasm':'application/wasm','.png':'image/png','.svg':'image/svg+xml'};
const server=createServer(async(req,res)=>{try{const url=decodeURIComponent(new URL(req.url,'http://x').pathname),base=url.startsWith('/store/')?store:engine,rel=url.startsWith('/store/')?url.slice(6):url;let f=path.resolve(base,'.'+rel);if((await stat(f)).isDirectory())f=path.join(f,'index.html');res.setHeader('Content-Type',mime[path.extname(f)]||'application/octet-stream');res.end(await readFile(f))}catch{res.writeHead(404).end()}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port;
const b=await chromium.launch({executablePath:process.env.WARLIKE_CHROMIUM||undefined,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader']});
let code=0;
try{
 const page=await (await b.newContext({viewport:{width:1200,height:800}})).newPage();page.on('dialog',d=>d.accept());
 await page.goto(origin+'/',{waitUntil:'load'});await page.locator('#hubOverlay .hub-window').first().waitFor();
 const I=p=>`(globalThis.__WARLIKE_IMPORT__?globalThis.__WARLIKE_IMPORT__('${p}'):import('${p}'))`;
 await page.evaluate(`(async()=>{(await ${I('/js/core/project-hub.js')}).createProject('Pivot JSON','2d')})()`);if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});
 await page.waitForTimeout(800);
 const zips=await page.evaluate(async()=>{const S=await import('/store/sprite-sheet.js');
  const b64=u8=>{let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return btoa(t)};
  const sheet=async(name,w,h,draw,json)=>{const c=document.createElement('canvas');c.width=w*2;c.height=h;const g=c.getContext('2d');draw(g);
   const png=new Uint8Array(await (await new Promise(r=>c.toBlob(r,'image/png'))).arrayBuffer());
   return {filename:name+'.zip',b64:b64(S.storedZip([{name:name+'.png',bytes:png},{name:name+'.sprites.json',bytes:new TextEncoder().encode(JSON.stringify({schema:'warlike.animated.sprites.v1',image:name+'.png',cell:{width:w,height:h},...json}))}]))}};
  const clip={name:'Idle',fps:2,loop:true,grid:{columns:2,rows:1,sequence:[0,1],durations:[1,1]}};
  // child: the point that must sit on the socket is its pivot (16, 24) = (0.25 × 64, 0.75 × 32), drawn as a red cross
  const child=await sheet('child-pivot',64,32,g=>{for(const ox of [0,64]){g.fillStyle='#3a6';g.fillRect(ox,0,64,32);g.fillStyle='#f00';g.fillRect(ox+15,18,2,12);g.fillRect(ox+10,23,12,2)}},
   {spriteAnimation2d:{activeClip:'Idle',clips:[clip]},pivot:{x:.25,y:.75}});
  const parent=await sheet('parent-socket',80,40,g=>{for(const ox of [0,80]){g.fillStyle='#456';g.fillRect(ox,0,80,40);g.fillStyle='#ff0';g.fillRect(ox+39,19,2,2)}},
   {spriteAnimation2d:{activeClip:'Idle',clips:[clip]},pivot:{x:.5,y:.5},sockets:{mount:{clips:{Idle:[{x:40,y:20,angle:0},{x:40,y:20,angle:0}]}}}});
  return [child,parent]});
 await page.locator('.free-sprite-import input[type=file]').first().setInputFiles(zips.map(m=>({name:m.filename,mimeType:'application/zip',buffer:Buffer.from(m.b64,'base64')})));
 const st=c=>page.evaluate(`(async()=>{const {state,notify}=await ${I('/js/core/state.js')};${c}})()`);
 for(let t=0;t<60&&await st(`return state.entities.filter(o=>o.spriteAnimation2d).length`)<2;t++)await page.waitForTimeout(200);
 const r=await st(`const S=await ${I('/js/core/sprite-sockets-2d.js')},P=await ${I('/js/core/sprite-pivot-2d.js')};const g=n=>state.entities.find(o=>o.name===n);
  const c=g('child-pivot'),p=g('parent-socket');Object.assign(p,{x:200,y:200});
  c.socket2d={enabled:true,targetId:p.id,socket:'mount',offset:[0,0],rotationOffset:0,followRotation:false};
  S.applySpriteSockets2d(state.entities,0,false);notify();
  const sock=S.spriteSocketWorld2d(p,'mount',0,false),pivotPoint={x:c.x+c.w*.25,y:c.y+c.h*.75},used=P.spritePivot2d(c);
  return {jsonPivot:{x:.25,y:.75},importedPivot:c.spriteRenderer2d?{x:c.spriteRenderer2d.pivotX,y:c.spriteRenderer2d.pivotY}:null,enginePivotUnit:P.spritePivotUnit2d(c),
   socket:sock,childRect:{x:c.x,y:c.y,w:c.w,h:c.h},jsonPivotLandsAt:pivotPoint,errorPx:Math.hypot(pivotPoint.x-sock.x,pivotPoint.y-sock.y),enginePlacedPoint:used}`);
 await page.screenshot({path:process.env.SHOT||'/tmp/repro-json-pivot.png'});
 console.log(JSON.stringify(r,null,1));
 const ok=r.errorPx<.5;
 console.log(ok?'FIXED: Engine honours the JSON pivot.':'ANOMALY: Engine kept pivot '+JSON.stringify(r.enginePivotUnit)+' instead of the JSON pivot {x:0.25,y:0.75}; the JSON pivot lands '+r.errorPx.toFixed(1)+' px from the socket.');
 code=ok?0:1;
}finally{await b.close();server.close()}
process.exit(code);
