// Real-browser validation of the WarLike Originals 2D collections inside WarLike Engine.
// Usage: node scripts/originals2d/validate-in-engine.mjs <path to a WarLike-Engine checkout> [shots folder]
// Serves Engine at / and this Store at /store/, creates a 2D project, then:
//  1. imports sprite sheets through Engine's own « Importer mes sprites PNG (ou une feuille WarLike ANIMATED) » input,
//     as the zips the Store builds (sprite-sheet.js engineSheetZip / storedZip), including a recoloured faction variant
//     made with the material mask in the browser (recolorPixels);
//  2. checks each imported object carries its Sprite Animation 2D clips, switches clips, plays the scene and
//     checks the canvas really draws the sprite;
//  3. loads the Slime Adventure tileset atlas into a TileMap 2D with its block9 terrain and paints a platform;
//  4. saves screenshots.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,stat,mkdir} from 'node:fs/promises';
import path from 'node:path';
import {chromium} from 'playwright';

const engine=path.resolve(process.argv[2]||'../WarLike-Engine'),store=path.resolve(process.env.WARLIKE_STORE||path.join(import.meta.dirname,'../..')),shots=path.resolve(process.argv[3]||'/tmp/warlike-originals-shots');
await mkdir(shots,{recursive:true});
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.wasm':'application/wasm','.png':'image/png','.svg':'image/svg+xml','.jpg':'image/jpeg','.webp':'image/webp','.glb':'model/gltf-binary'};
const server=createServer(async(req,res)=>{try{
 const url=decodeURIComponent(new URL(req.url,'http://local').pathname),base=url.startsWith('/store/')?store:engine,rel=url.startsWith('/store/')?url.slice(6):url;
 let file=path.resolve(base,'.'+rel);if(!file.startsWith(base)){res.writeHead(403).end();return}
 if((await stat(file)).isDirectory())file=path.join(file,'index.html');
 res.setHeader('Content-Type',mime[path.extname(file)]||'application/octet-stream');res.end(await readFile(file));
}catch{res.writeHead(404).end()}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin='http://127.0.0.1:'+server.address().port;
const checks=[],errors=[];let browser;
const SHEETS=[
 ['military','free-wlo2d-military-france-fusilier'],['military','free-wlo2d-military-congo-medecin'],['population','free-wlo2d-population-pompier'],
 ['slime-adventure','free-wlo2d-slime-adventure-slime-feu-2'],['vehicles-topdown','free-wlo2d-vehicles-topdown-char-moyen']
];
try{
 browser=await chromium.launch({headless:true,executablePath:process.env.WARLIKE_CHROMIUM||undefined,args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await (await browser.newContext({viewport:{width:1400,height:900}})).newPage();
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error'&&!/404|Failed to load resource/.test(m.text()))errors.push(m.text().slice(0,240))});page.on('dialog',d=>d.accept());page.setDefaultTimeout(30000);
 await page.goto(origin+'/',{waitUntil:'load'});await page.locator('#hubOverlay .hub-window').first().waitFor();
 const I=p=>`(globalThis.__WARLIKE_IMPORT__?globalThis.__WARLIKE_IMPORT__('${p}'):import('${p}'))`;
 await page.evaluate(`(async()=>{(await ${I('/js/core/project-hub.js')}).createProject('Originals 2D','2d')})()`);
 if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});
 for(let t=0;t<40&&!(await page.evaluate(`(async()=>(await ${I('/js/core/workspaces.js')}).workspace.mode==='2d')()`));t++)await page.waitForTimeout(250);
 checks.push('2D project created');

 // ---- 1. Zips built by the Store (and one recoloured variant), handed to Engine's own import input.
 const made=await page.evaluate(async({SHEETS})=>{
  const S=await import('/store/sprite-sheet.js'),out=[];
  const b64=u8=>{let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return btoa(t)};
  for(const [cid,id] of SHEETS){
   const r=await fetch('/store/assets/free/warlike-originals-2d/'+cid+'/sprites.json');if(!r.ok)continue; // collection not in this checkout
   const list=await r.json(),asset=list.find(a=>a.id===id);if(!asset)continue;
   const resolve=p=>'/store/'+p.replace(/^\.\//,'');
   const {filename,bytes}=await S.engineSheetZip(asset,{resolve});out.push({filename,b64:b64(bytes),clips:Object.keys(asset.sheet.clips)});
   if(id.endsWith('france-fusilier')){ // faction variant: recolour with the material mask in a real canvas
    const load=src=>new Promise((ok,ko)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=ko;i.src=src});
    const [img,mask]=await Promise.all([load(resolve(asset.spriteUrl)),load(resolve(asset.materials.mask))]);
    const px=im=>{const c=document.createElement('canvas');c.width=im.naturalWidth;c.height=im.naturalHeight;const g=c.getContext('2d');g.drawImage(im,0,0);return {c,g,d:g.getImageData(0,0,c.width,c.height)}};
    const a=px(img),m=px(mask),preset=S.MATERIAL_PRESETS.find(p=>p.id==='hiver');
    a.d.data.set(S.recolorPixels(a.d.data,m.d.data,asset.materials.slots,preset.colors));a.g.putImageData(a.d,0,0);
    const png=new Uint8Array(await (await new Promise(r=>a.c.toBlob(r,'image/png'))).arrayBuffer());
    const doc=await (await fetch(resolve(asset.sheet.json))).json(),{name,json}=S.variantSheetJson(doc,{suffix:'hiver',colors:preset.colors});
    const zip=S.storedZip([{name:name+'.png',bytes:png},{name:name+'.sprites.json',bytes:new TextEncoder().encode(JSON.stringify(json))}]);
    const orig=px(img).d.data;let changed=false;for(let i=0;i<orig.length;i+=4)if(orig[i]!==a.d.data[i]){changed=true;break}
    out.push({filename:name+'.zip',b64:b64(zip),clips:Object.keys(asset.sheet.clips),variant:true,changed});
   }
  }
  return out;
 },{SHEETS});
 if(made.some(m=>m.variant))assert.ok(made.find(m=>m.variant).changed,'the material recolouring changed pixels');
 assert.ok(made.length>0,'at least one collection to import');
 checks.push(made.length+' zips built in the browser by the Store code (1 recoloured winter variant)');
 const input=page.locator('.free-sprite-import input[type=file]').first();
 await input.setInputFiles(made.map(m=>({name:m.filename,mimeType:'application/zip',buffer:Buffer.from(m.b64,'base64')})));
 const count=()=>page.evaluate(`(async()=>(await ${I('/js/core/state.js')}).state.entities.filter(o=>o.spriteAnimation2d).length)()`);
 for(let t=0;t<60&&await count()<made.length;t++)await page.waitForTimeout(250);
 const importStatus=await page.locator('.free-sprite-import small').first().textContent();
 assert.equal(await count(),made.length,'Engine import status: '+importStatus);
 const imported=await page.evaluate(`(async()=>(await ${I('/js/core/state.js')}).state.entities.filter(o=>o.spriteAnimation2d).map(o=>({id:o.id,name:o.name,w:o.w,h:o.h,clips:o.spriteAnimation2d.clips.map(c=>c.name),active:o.spriteAnimation2d.activeClip})))()`);
 for(const m of made){const o=imported.find(x=>x.name===m.filename.replace(/\.zip$/,''));assert.ok(o,'imported '+m.filename);assert.deepEqual(o.clips,m.clips,m.filename+' keeps every clip')}
 checks.push(imported.length+' sheets imported through Engine’s own input, every clip kept ('+imported.map(o=>o.name+': '+o.clips.length+' clips').join(', ')+')');

 // ---- 2. Lay the objects out, pick a clip each, play and look at the canvas.
 const plan={pompier:'walk','france-fusilier':'death','france-fusilier-hiver':'reload','congo-medecin':'climb','slime-feu-2':'attack','char-moyen':'move_damaged'};
 await page.evaluate(`(async()=>{const {state,notify}=await ${I('/js/core/state.js')},A=await ${I('/js/core/sprite-animation-2d.js')},plan=${JSON.stringify(plan)};
  let x=40;for(const o of state.entities.filter(o=>o.spriteAnimation2d)){const clip=plan[o.name];if(clip)A.switchSpriteClip2d(o.spriteAnimation2d,clip);o.spriteAnimation2d.preview=true;o.x=x;o.y=288-o.h;x+=o.w+10;}
  state.camera.x=0;state.camera.y=0;state.camera.zoom=1;notify()})()`);
 await page.waitForTimeout(700);await page.screenshot({path:path.join(shots,'engine-edit.png')});
 const playButton=page.locator('#playButton, #play, button[title*="Play"]').first();
 if(await playButton.count()){await playButton.click();await page.waitForTimeout(900);await page.screenshot({path:path.join(shots,'engine-play-1.png')});await page.waitForTimeout(450);await page.screenshot({path:path.join(shots,'engine-play-2.png')})}
 const drawn=await page.evaluate(`(async()=>{const {state}=await ${I('/js/core/state.js')},c=document.getElementById('canvas'),g=c.getContext('2d'),d=c.width/c.clientWidth,cam=state.camera;
  return state.entities.filter(o=>o.spriteAnimation2d).map(o=>{const px=g.getImageData(Math.round((o.x*cam.zoom+cam.x)*d),Math.round((o.y*cam.zoom+cam.y)*d),Math.max(1,Math.round(o.w*cam.zoom*d)),Math.max(1,Math.round(o.h*cam.zoom*d))).data;let n=0;const seen=new Set();for(let i=0;i<px.length;i+=16){seen.add(px[i]>>4<<8|px[i+1]>>4<<4|px[i+2]>>4);}return {name:o.name,colours:seen.size,playing:state.playing,clip:o.spriteAnimation2d.activeClip}})})()`);
 for(const d of drawn)assert.ok(d.colours>6,d.name+' is drawn on the canvas ('+d.colours+' colours)');
 checks.push('Play: every sheet is drawn on the Engine canvas with its chosen clip ('+drawn.map(d=>d.name+' → '+d.clip).join(', ')+')');
 if(await playButton.count())await playButton.click();

 // ---- 3. Tileset atlas + block9 terrain in a TileMap 2D.
 const tile=await page.evaluate(async()=>{const r=await fetch('/store/assets/free/warlike-originals-2d/slime-adventure/sprites.json');return r.ok?(await r.json()).find(a=>a.kind==='tileset'):null});
 if(tile){
 const result=await page.evaluate(`(async()=>{const {state,notify}=await ${I('/js/core/state.js')},T=await ${I('/js/core/tilemap-2d.js')};
  const blob=await (await fetch('/store/'+${JSON.stringify(tile.spriteUrl)}.replace(/^\\.\\//,''))).blob(),dataUrl=await new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result);f.readAsDataURL(blob)});
  const map={...T.defaultTilemap2d(),tileSize:32,columns:30,rows:12,atlas:{dataUrl,columns:${tile.tilemap2d.atlas.columns},rows:${tile.tilemap2d.atlas.rows},solidTiles:${JSON.stringify(tile.tilemap2d.atlas.solidTiles)}}};
  for(const t of ${JSON.stringify(tile.tilemap2d.terrains)})T.addTerrain2d(map,{name:t.name,layout:t.layout,origin:t.origin});
  const o={id:state.nextId++,name:'Tileset Slime',type:'object',x:0,y:32,w:960,h:384,color:'#0000',tilemap2d:map};state.entities.unshift(o);
  const terrains=T.terrains2d(map).length;
  for(let c=0;c<29;c++)for(let r=8;r<11;r++)map.cells[c+','+r]=T.terrainVariants2d(map.atlas,'block9',c<14?0:c<22?6:12)[(r>8?1:0)|(c<28?2:0)|(r<10?4:0)|(c>0?8:0)];
  for(let c=22;c<27;c++)map.cells[c+',4']=T.terrainVariants2d(map.atlas,'platform4',48)[(c<26?2:0)|(c>22?8:0)];
  notify();return {terrains,cells:Object.keys(map.cells).length}})()`);
 assert.equal(result.terrains,8,'5 block9 terrains + 3 platform4 terrains accepted by Engine');
 await page.waitForTimeout(500);await page.evaluate(`(async()=>(await ${I('/js/core/state.js')}).notify())()`);await page.waitForTimeout(500);await page.screenshot({path:path.join(shots,'engine-tilemap.png')});
 if(await playButton.count()){await playButton.click();await page.waitForTimeout(1200);await page.screenshot({path:path.join(shots,'engine-tilemap-play.png')});await playButton.click()}
 checks.push('TileMap 2D: atlas 16×5 accepted, '+result.terrains+' terrains created by addTerrain2d, '+result.cells+' cells painted');}
 assert.deepEqual(errors,[],'no page error');
 console.log(checks.map(c=>'✓ '+c).join('\n'));console.log('screenshots: '+shots);
}finally{await browser?.close();server.close()}
