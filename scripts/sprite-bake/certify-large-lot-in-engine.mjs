// Real certification, in WarLike Engine (Chrome + Playwright), of every model of the Store collections baked from the GLB
// masters (glb-<collection>/sprites.json). One fresh 2D project per model; every check is recorded per model:
//  import     every catalogue entry of the model (side / top / iso pages, mounted parts, wrecks) built as a zip by the
//             Store's own code (sprite-sheet.js) and imported through Engine's « Importer mes sprites PNG » input,
//             each object keeping exactly the clips and sockets of its JSON;
//  side/top/iso  at least one base page and one wreck per view imported and drawn on the Engine canvas in Play;
//  animations every clip of more than one frame really advances in Engine (spriteSheetFrame2d between two instants);
//  sockets    every base socket of the catalogue exists in Engine; each part attached by Sprite Socket 2D to its
//             base's mount_<part> socket sits on it (< 1.5 px) in Play;
//  pivots     parts: JSON pivot at the cell centre (1 px) — the import ignores JSON pivots (docs/engine-anomaly-json-pivot.md);
//             bases: the JSON pivot is reported, not applied by Engine (known anomaly, not counted as a failure);
//  recolour   the iso page recoloured with the material mask (Store's recolorPixels, « hiver » preset), changed pixels,
//             re-imported with the same clips;
//  save       saveProject, reload of the editor, openProject: same objects, clips, image bytes and socket attachments;
//  export     exportGamePackage (Export Web): the package carries the selected sprite subset; it is unzipped, served and started in a
//             new page without error, its canvas drawing the scene.
// LARGE LOT VARIANT: export covers a bounded subset, not every sprite. This is a sampled export check, not full export parity.
// Usage: WARLIKE_ENGINE=<Engine checkout> WARLIKE_STORE=<Store checkout> node certify-large-lot-in-engine.mjs <out dir> glb-<collection>… [--only <model3dId>]
import {createServer} from 'node:http';import {readFile,stat,mkdir,writeFile,rm} from 'node:fs/promises';import path from 'node:path';
const engine=path.resolve(process.env.WARLIKE_ENGINE||'../WarLike-Engine'),store=path.resolve(process.env.WARLIKE_STORE||'.');
const {chromium}=await import(path.join(engine,'node_modules','playwright','index.mjs')).catch(()=>import('playwright'));
const args=process.argv.slice(2),out=path.resolve(args[0]),only=args.includes('--only')?args[args.indexOf('--only')+1]:null;
const colls=args.slice(1).filter(a=>a.startsWith('glb-'));await mkdir(out,{recursive:true});
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.wasm':'application/wasm','.png':'image/png','.svg':'image/svg+xml','.glb':'model/gltf-binary','.hdr':'application/octet-stream'};
const serve=roots=>{const s=createServer(async(req,res)=>{try{const url=decodeURIComponent(new URL(req.url,'http://x').pathname);const [base,rel]=roots(url);let f=path.resolve(base,'.'+rel);if(!f.startsWith(base)){res.writeHead(403).end();return}if((await stat(f)).isDirectory())f=path.join(f,'index.html');res.setHeader('Content-Type',mime[path.extname(f)]||'application/octet-stream');res.end(await readFile(f))}catch{res.writeHead(404).end()}});return new Promise(r=>s.listen(0,'127.0.0.1',()=>r(s)))};
const server=await serve(url=>url.startsWith('/store/')?[store,url.slice(6)]:[engine,url]);const origin='http://127.0.0.1:'+server.address().port;
const exportRoot=path.join(out,'export');let exportServer=await serve(url=>[exportRoot,url]);const exportOrigin='http://127.0.0.1:'+exportServer.address().port;
const unzipStored=bytes=>{const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),files=new Map(),dec=new TextDecoder();let end=-1;for(let i=bytes.length-22;i>=0;i--)if(v.getUint32(i,true)===0x06054b50){end=i;break}
 const n=v.getUint16(end+10,true);let p=v.getUint32(end+16,true);for(let k=0;k<n;k++){const method=v.getUint16(p+10,true),size=v.getUint32(p+20,true),nl=v.getUint16(p+28,true),el=v.getUint16(p+30,true),cl=v.getUint16(p+32,true),local=v.getUint32(p+42,true);const name=dec.decode(bytes.subarray(p+46,p+46+nl));p+=46+nl+el+cl;if(method!==0)throw Error('compressed entry '+name);const start=local+30+v.getUint16(local+26,true)+v.getUint16(local+28,true);files.set(name,bytes.subarray(start,start+size))}return files};
const browser=await chromium.launch({executablePath:process.env.WARLIKE_CHROMIUM||undefined,args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const I=p=>`(globalThis.__WARLIKE_IMPORT__?globalThis.__WARLIKE_IMPORT__('${p}'):import('${p}'))`;
// Engine ≥ #665 sizes imported sheets physically (UNITS_PER_METRE scene units per metre, from the JSON pixelsPerMeter)
const UNITS=await (async()=>{try{const t=await readFile(path.join(engine,'js/core/scene-contract.js'),'utf8');const m=/UNITS_PER_METRE\s*=\s*(\d+)/.exec(t);return /spriteImportScale2d/.test(t)&&m?Number(m[1]):0}catch{return 0}})();
const catalogue=[];for(const c of colls)catalogue.push(...JSON.parse(await readFile(path.join(store,'assets/free/warlike-originals-2d',c,'sprites.json'),'utf8')));
// --tag <tag>: certify only the catalogue entries carrying that tag (e.g. endommage, the damaged-light views added to a certified lot)
const tag=args.includes('--tag')?args[args.indexOf('--tag')+1]:null;if(tag)for(let i=catalogue.length-1;i>=0;i--)if(!catalogue[i].tags?.includes(tag))catalogue.splice(i,1);
const models=[...new Set(catalogue.map(a=>a.model3dId))].filter(m=>!only||m===only);
const report={exportCoverage:'sampled-subset',engine:process.env.WARLIKE_ENGINE_REF||'',started:new Date().toISOString(),models:{}};
for(const model of models){
 const every=catalogue.filter(a=>a.model3dId===model),r={entries:every.length,checks:{},failures:[],notes:[]};report.models[model]=r;
 const ok=(k,cond,msg)=>{r.checks[k]??=true;if(!cond){r.checks[k]=false;r.failures.push(k+': '+msg)}};
 // A model whose pages decode to more than 400 MB (cargo plane) is certified view by view, one project each: all its pages
 // at once exhaust the tab's memory on this machine (7 GB).
 const decoded=every.reduce((n,a)=>n+a.width*a.height*4,0);
 const groups=decoded>400e6?['side','topdown','iso'].map(p=>every.filter(a=>a.perspective===p)):[every];
 if(groups.length>1)r.notes.push('pages decode to '+Math.round(decoded/1e6)+' MB: certified in '+groups.length+' projects (one per view)');
 for(const entries of groups){
 const ctx=await browser.newContext({viewport:{width:1600,height:1000}}),page=await ctx.newPage();const errs=[];
 page.on('pageerror',e=>errs.push(e.message));page.on('console',m=>{if(m.type()==='error'&&!/404|Failed to load resource/.test(m.text()))errs.push(m.text().slice(0,200))});page.on('dialog',d=>d.accept());page.setDefaultTimeout(60000);
 const st=c=>page.evaluate(`(async()=>{const {state,notify}=await ${I('/js/core/state.js')};${c}})()`);
 try{
  await page.goto(origin+'/',{waitUntil:'load'});await page.locator('#hubOverlay .hub-window').first().waitFor();
  const pid=await page.evaluate(`(async()=>{const H=await ${I('/js/core/project-hub.js')};H.createProject(${JSON.stringify(model.slice(0,40))},'2d');return H.hub.projectId})()`);
  if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});await page.waitForTimeout(500);
  const T0=Date.now(),stage=n=>process.env.CERT_DEBUG&&console.log('  ['+model+'] '+n+' +'+((Date.now()-T0)/1000).toFixed(0)+'s');stage('project');
  // ---- import: zips made by the Store code
  const made=await page.evaluate(async({entries})=>{const S=await import('/store/sprite-sheet.js');const res=p=>'/store/'+p.replace(/^\.\//,'');
   const b64=u8=>{let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return btoa(t)};const out=[];
   for(const a of entries){const jsonPath=a.sheet?.json||a.engineSheet,doc=await (await fetch(res(jsonPath))).json();let zip;
    if(a.sheet)zip=(await S.engineSheetZip(a,{resolve:res})).bytes;
    else{const png=new Uint8Array(await (await fetch(res(a.spriteUrl))).arrayBuffer()),js=new Uint8Array(await (await fetch(res(jsonPath))).arrayBuffer());zip=S.storedZip([{name:doc.image,bytes:png},{name:doc.image.replace(/\.png$/,'.sprites.json'),bytes:js}])}
    out.push({id:a.id,name:doc.image.replace(/\.png$/,''),kind:a.kind,persp:a.perspective,wreck:a.tags.includes('epave'),light:a.tags.includes('endommage'),mount:a.mount?.socket||null,relativeTo:a.mount?.relativeTo||null,
     ppm:doc.pixelsPerMeter??doc.warlikeOriginals?.pixelsPerMeter,clips:doc.spriteAnimation2d.clips.map(c=>c.name),frames:Object.fromEntries(doc.spriteAnimation2d.clips.map(c=>[c.name,c.grid.sequence.length])),sockets:Object.keys(doc.sockets||{}),catSockets:Object.keys(a.sockets||{}),pivot:doc.pivot,cell:doc.cell,b64:b64(zip),filename:doc.image.replace(/\.png$/,'.zip')})}
   // recolour: first iso base page, « hiver » preset, Store's recolorPixels in a canvas
   const iso=entries.find(a=>a.perspective==='iso'&&a.kind!=='part'&&a.sheet&&!a.tags.includes('epave'))||entries.find(a=>a.perspective==='iso'&&a.atlas&&a.materials&&!a.tags.includes('epave'));let variant=null;
   if(iso){const load=src=>new Promise((ok,ko)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=ko;i.src=src});const [img,mask]=await Promise.all([load(res(iso.spriteUrl)),load(res(iso.materials.mask))]);
    const px=im=>{const c=document.createElement('canvas');c.width=im.naturalWidth;c.height=im.naturalHeight;const g=c.getContext('2d');g.drawImage(im,0,0);return {c,g,d:g.getImageData(0,0,c.width,c.height)}};
    const a=px(img),m=px(mask),before=a.d.data.slice(),opaque=a.d.data.reduce((n,v,i)=>i%4===3&&v>0?n+1:n,0),preset=S.MATERIAL_PRESETS.find(p=>p.id==='hiver')||S.MATERIAL_PRESETS[0];a.d.data.set(S.recolorPixels(a.d.data,m.d.data,iso.materials.slots,preset.colors));a.g.putImageData(a.d,0,0);
    let changed=0;for(let i=0;i<before.length;i+=4)if(before[i]!==a.d.data[i]||before[i+1]!==a.d.data[i+1]||before[i+2]!==a.d.data[i+2])changed++;
    const png=new Uint8Array(await (await new Promise(r=>a.c.toBlob(r,'image/png'))).arrayBuffer()),doc=await (await fetch(res(iso.sheet?.json||iso.engineSheet))).json(),{name,json}=S.variantSheetJson(doc,{suffix:preset.id,colors:preset.colors});
    variant={id:iso.id+'-'+preset.id,name,kind:'variant',clips:doc.spriteAnimation2d.clips.map(c=>c.name),changed,opaque,b64:b64(S.storedZip([{name:name+'.png',bytes:png},{name:name+'.sprites.json',bytes:new TextEncoder().encode(JSON.stringify(json))}])),filename:name+'.zip'}}
   return {out,variant}},{entries});
  stage('zips '+made.out.length);
  const all=[...made.out,...(made.variant?[made.variant]:[])];
  if(entries.some(a=>a.perspective==='iso'&&(a.sheet||a.atlas&&a.materials)&&!a.tags.includes('epave')))ok('recolour',!!made.variant&&(made.variant.changed>100||made.variant.changed>=.01*made.variant.opaque),'recoloured pixels: '+(made.variant?.changed??'no iso page')+' of '+(made.variant?.opaque??0));
  // Engine's import input takes at most 24 files per selection (visual-asset-packs.js): hand them over in batches
  for(let i=0;i<all.length;i+=24){const batch=all.slice(i,i+24);
   await page.locator('.free-sprite-import input[type=file]').first().setInputFiles(batch.map(m=>({name:m.filename,mimeType:'application/zip',buffer:Buffer.from(m.b64,'base64')})));
   for(let t=0;t<240&&await st(`return state.entities.filter(o=>o.spriteAnimation2d).length`)<i+batch.length;t++)await page.waitForTimeout(250)}
  stage('files handed to Engine');
  const imported=await st(`return state.entities.filter(o=>o.spriteAnimation2d).map(o=>({id:o.id,name:o.name,w:o.w,h:o.h,clips:o.spriteAnimation2d.clips.map(c=>c.name),sockets:Object.keys(o.spriteAnimation2d.sockets||{}),bytes:o.spriteDataUrl.length}))`);
  const byName=new Map(imported.map(o=>[o.name,o]));
  for(const m of all){const o=byName.get(m.name);ok('import',!!o,m.filename+' not imported');if(!o)continue;ok('import',JSON.stringify(o.clips)===JSON.stringify(m.clips),m.name+' clips differ');
   if(m.cell){const f=UNITS/m.ppm,native=Math.abs(o.w-m.cell.width*f)<.01&&Math.abs(o.h-m.cell.height*f)<.01,legacy=o.w===m.cell.width&&o.h===m.cell.height;
    if(UNITS)ok('dimensions',native,m.name+' is '+o.w+'×'+o.h+' units, expected '+(m.cell.width*f)+'×'+(m.cell.height*f)+' ('+m.ppm+' px/m, '+UNITS+' units/m, no manual compensation)');else ok('import',legacy,m.name+' size '+o.w+'×'+o.h)}
   if(m.sockets)ok('sockets',m.sockets.every(s=>o.sockets.includes(s))&&m.catSockets.every(s=>o.sockets.includes(s)),m.name+' sockets '+o.sockets.join(','));}
  if(made.variant)ok('recolour',byName.has(made.variant.name)&&JSON.stringify(byName.get(made.variant.name).clips)===JSON.stringify(made.variant.clips),'variant not imported with its clips');
  for(const [v,p] of [['side','side'],['top','topdown'],['iso','iso']].filter(([,p])=>entries.some(a=>a.perspective===p))){ok(v,made.out.filter(m=>m.persp===p).every(m=>byName.has(m.name)),'a page of this view was not imported');if(!tag){ok(v,made.out.some(m=>m.persp===p&&(m.kind!=='part'&&m.kind!=='variant')&&!m.wreck&&!m.light&&byName.has(m.name)),'no base page imported');if(made.out.some(m=>m.wreck))ok(v,made.out.some(m=>m.persp===p&&m.wreck&&byName.has(m.name)),'no wreck imported')}}
  stage('imported '+imported.length);
  // ---- animations: each clip of more than one frame advances in Engine
  const anim=await st(`const A=await ${I('/js/core/sprite-animation-2d.js')};let n=0,bad=[];for(const o of state.entities.filter(o=>o.spriteAnimation2d)){for(const c of o.spriteAnimation2d.clips){if(c.grid.sequence.length<2)continue;
   const seen=new Set();for(let k=0;k<c.grid.sequence.length;k++)seen.add(A.spriteSheetFrame2d({...c,enabled:true,frames:c.grid.sequence.length,preview:true},(k+.5)/c.fps,true).index);n++;if(seen.size<2)bad.push(o.name+':'+c.name)}}return {n,bad}`);
  ok('animations',!anim.bad.length,'clips that do not advance: '+anim.bad.slice(0,5).join(', '));r.notes.push(anim.n?anim.n+' multi-frame clips advance in Engine':'no multi-frame clip in this model (Idle only)');
  // ---- pivots
  ok('pivots',true,'');// no part: nothing to centre
  for(const m of made.out.filter(m=>m.kind==='part'))ok('pivots',Math.abs(m.pivot.x-.5)*m.cell.width<=1&&Math.abs(m.pivot.y-.5)*m.cell.height<=1,m.name+' pivot '+JSON.stringify(m.pivot));
  // Engine ≥ #664 applies the JSON pivot at import: every object must carry exactly its JSON pivot (no manual compensation)
  const enginePivots=await st(`return state.entities.filter(o=>o.spriteAnimation2d).map(o=>({name:o.name,x:o.spriteRenderer2d?.pivotX,y:o.spriteRenderer2d?.pivotY}))`);
  const native=enginePivots.some(p=>p.x!==undefined);
  if(native)for(const m of made.out){const p=enginePivots.find(p=>p.name===m.name);ok('pivots',p&&Math.abs(p.x-m.pivot.x)<1e-4&&Math.abs(p.y-m.pivot.y)<1e-4,m.name+' pivot in Engine '+JSON.stringify(p)+' vs JSON '+JSON.stringify(m.pivot))}
  r.notes.push(native?'JSON pivots applied natively by Engine to every object':'JSON pivots not applied by this Engine (before #664): parts are centred so they attach exactly');
  stage('animations');
  // ---- layout, sockets, Play, canvas
  const plan=made.out.filter(m=>m.kind==='part').map(m=>{const base=made.out.find(b=>m.relativeTo?.includes(b.id)&&b.sockets.includes(m.mount));return [m.name,base?.name,m.mount]});
  for(const [c,b] of plan)ok('sockets',!!b,c+' has no base page carrying its mount socket');
  await st(`const A=await ${I('/js/core/sprite-animation-2d.js')};const ents=state.entities.filter(o=>o.spriteAnimation2d),g=n=>ents.find(o=>o.name===n),plan=${JSON.stringify(plan.filter(p=>p[1]))};const kids=new Set(plan.map(p=>p[0]));
   let x=0,y=0,row=0;for(const o of ents){if(kids.has(o.name))continue;if(x+o.w>4200){x=0;y+=row+20;row=0}o.x=x;o.y=y;x+=o.w+20;row=Math.max(row,o.h)}
   for(const [c,b,s] of plan)g(c).socket2d={enabled:true,targetId:g(b).id,socket:s,offset:[0,0],rotationOffset:0,followRotation:false};
   for(const o of ents){const c=o.spriteAnimation2d.clips.find(c=>c.grid.sequence.length>1);if(c)A.switchSpriteClip2d(o.spriteAnimation2d,c.name)}
   const W=Math.max(...ents.map(o=>o.x+o.w)),H=Math.max(...ents.map(o=>o.y+o.h)),cv=document.getElementById('canvas');state.selected=[];state.camera.zoom=Math.min(1,cv.clientWidth/(W+40),cv.clientHeight/(H+40));state.camera.x=10;state.camera.y=10;notify()`);
  await page.waitForTimeout(300);await page.locator('#play').click();await page.waitForTimeout(1500);
  const live=await st(`const S=await ${I('/js/core/sprite-sockets-2d.js')},P=await ${I('/js/core/sprite-pivot-2d.js')};const g=n=>state.entities.find(o=>o.name===n),t=performance.now()/1000;
   const socks=${JSON.stringify(plan.filter(p=>p[1]))}.map(([c,b,s])=>{const k=g(c),h=g(b),p=S.spriteSocketWorld2d(h,s,t,true),q=P.spritePivot2d(k);return {c,d:p?Math.hypot(q.x-p.x,q.y-p.y):null}});
   const cv=document.getElementById('canvas'),gx=cv.getContext('2d'),dpr=cv.width/cv.clientWidth,cam=state.camera;
   // drawn = the pixels of its rectangle change when the object alone is hidden (thin parts such as a rotor seen edge-on included)
   const frame=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))),drawn=[];
   const saved={x:cam.x,y:cam.y,zoom:cam.zoom};
   for(const o of state.entities.filter(o=>o.spriteAnimation2d)){
    // an object too small at the overview zoom (a part of a ship at 16 px/m) is framed alone before sampling
    if(Math.max(o.w,o.h)*saved.zoom*dpr<60||Math.min(o.w,o.h)*saved.zoom*dpr<6){cam.zoom=Math.min(8,320/Math.max(o.w,o.h));cam.x=20-o.x*cam.zoom;cam.y=20-o.y*cam.zoom;notify();await frame()}
    else if(cam.zoom!==saved.zoom){Object.assign(cam,saved);notify();await frame()}
    const x=Math.max(0,Math.floor((o.x*cam.zoom+cam.x)*dpr)),y=Math.max(0,Math.floor((o.y*cam.zoom+cam.y)*dpr)),w=Math.max(1,Math.ceil(o.w*cam.zoom*dpr)),h=Math.max(1,Math.ceil(o.h*cam.zoom*dpr));
    if(x+w>cv.width||y+h>cv.height){drawn.push({name:o.name,colours:-1});continue}
    // a mounted part is sampled with its base hidden: a small part (periscope seen from above) may share the hull's colours
    const base=o.socket2d?state.entities.find(e=>e.id===o.socket2d.targetId):null;if(base){base.visible=false;await frame()}
    const a=gx.getImageData(x,y,w,h).data;o.visible=false;await frame();const b=gx.getImageData(x,y,w,h).data;o.visible=true;if(base)base.visible=true;await frame();
    let n=0;for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2])>12)n++;drawn.push({name:o.name,colours:n})}
   // leave the scene cheap to draw: a software GPU redrawing dozens of large sheets starves the page's main thread
   for(const o of state.entities.filter(o=>o.spriteAnimation2d))o.visible=false;Object.assign(cam,saved);cam.zoom=.02;notify();await frame();
   return {socks,drawn,playing:state.playing}`);
  stage('play checked');await page.screenshot({path:path.join(out,model+'.play.png')});
  for(const s of live.socks)ok('sockets',s.d!==null&&s.d<1.5*(UNITS?UNITS/32:1),s.c+' is '+(s.d===null?'without socket':s.d.toFixed(2)+' px')+' from its mount in Play');
  const offscreen=live.drawn.filter(d=>d.colours<0).length;if(offscreen)r.notes.push(offscreen+' objects outside the visible canvas (not sampled)');
  for(const d of live.drawn.filter(d=>d.colours>=0)){const m=all.find(m=>m.name===d.name);const key=m?.kind==='variant'?'recolour':m?.persp==='topdown'?'top':m?.persp||'import';ok(key,d.colours>0,d.name+' not drawn (no pixel changes when hidden)')}
  ok('play',live.playing===true,'Play did not start');
  // zoom far out first: dozens of large sheets drawn every frame by a software GPU starve the page's main thread
  stage('stopping Play');await page.locator('#play').click({timeout:120000});await page.waitForTimeout(400);stage('Play stopped');
  // ---- save and reopen
  const before=await st(`return state.entities.filter(o=>o.spriteAnimation2d).map(o=>({name:o.name,clips:o.spriteAnimation2d.clips.length,bytes:o.spriteDataUrl.length,socket:o.socket2d?.socket||null,target:o.socket2d?state.entities.find(e=>e.id===o.socket2d.targetId)?.name:null}))`);
  const saved=await page.evaluate(`(async()=>{const H=await ${I('/js/core/project-hub.js')},D=await ${I('/js/core/durable-storage.js')};const ok=H.saveProject();await D.flushDurableStorage();return ok})()`);
  ok('save',saved===true,'saveProject returned '+saved);
  await page.reload({waitUntil:'load'});await page.locator('#hubOverlay .hub-window').first().waitFor().catch(()=>{});
  await page.evaluate(`(async()=>{(await ${I('/js/core/project-hub.js')}).openProject(${JSON.stringify(pid)})})()`);if(await page.locator('#hubOverlay').isVisible())await page.locator('#hubClose').click().catch(()=>{});await page.waitForTimeout(800);
  const after=await st(`return state.entities.filter(o=>o.spriteAnimation2d).map(o=>({name:o.name,clips:o.spriteAnimation2d.clips.length,bytes:o.spriteDataUrl.length,socket:o.socket2d?.socket||null,target:o.socket2d?state.entities.find(e=>e.id===o.socket2d.targetId)?.name:null}))`);
  ok('save',JSON.stringify(after)===JSON.stringify(before),'reopened scene differs ('+after.length+' vs '+before.length+' objects)');
  const re=await st(`const S=await ${I('/js/core/sprite-sockets-2d.js')},P=await ${I('/js/core/sprite-pivot-2d.js')};S.applySpriteSockets2d(state.entities,0,false);const g=n=>state.entities.find(o=>o.name===n);
   return state.entities.filter(o=>o.socket2d).map(o=>{const p=S.spriteSocketWorld2d(state.entities.find(e=>e.id===o.socket2d.targetId),o.socket2d.socket,0,false);const q=P.spritePivot2d(o);return p?Math.hypot(q.x-p.x,q.y-p.y):99})`);
  ok('save',re.every(d=>d<1.5*(UNITS?UNITS/32:1)),'after reopening, parts off their sockets: '+re.filter(d=>d>=1.5).length);
  await page.screenshot({path:path.join(out,model+'.reopened.png')});
  stage('saved and reopened');
  // ---- web export (before the reload, from the live scene)
  const exp=await Promise.race([new Promise(r=>setTimeout(()=>r({error:'export did not finish within 5 min'}),300000)),page.evaluate(`(async()=>{const {state}=await ${I('/js/core/state.js')},G=await ${I('/js/core/game-build.js')};
   // a scene of at most 8 sprite objects (parts with their bases first): a whole page group of a long airliner makes a
   // package of hundreds of MB that the browser cannot hand back in one piece
   for(const o of state.entities)if(o.spriteAnimation2d)o.visible=true;const all=state.entities.filter(o=>o.spriteAnimation2d),pick=new Set();for(const o of all.filter(o=>o.socket2d)){pick.add(o);pick.add(all.find(e=>e.id===o.socket2d.targetId))}
   for(const o of all){if(pick.size>=8)break;pick.add(o)}
   const scene=state.entities.filter(o=>!o.spriteAnimation2d||pick.has(o));state.entities.splice(0,state.entities.length,...scene);globalThis.__certExportCount=[...pick].filter(Boolean).length;
   const {blob,files}=await G.exportGamePackage({entities:scene,camera:state.camera,mode:'2d'});const u8=new Uint8Array(await blob.arrayBuffer());
   let t='';for(let i=0;i<u8.length;i+=32768)t+=String.fromCharCode(...u8.subarray(i,i+32768));return {b64:btoa(t),files,count:globalThis.__certExportCount}})()`).catch(e=>({error:String(e.message||e).slice(0,300)}))]);
  stage('export package built ('+(exp.b64?Math.round(exp.b64.length/1e6)+' MB base64':'error')+')');
  if(exp.error)ok('export',false,'exportGamePackage: '+exp.error);
  else{const files=unzipStored(new Uint8Array(Buffer.from(exp.b64,'base64'))),game=JSON.parse(new TextDecoder().decode(files.get('game.json')));
   const ents=game.project.scenes.flatMap(s=>s.entities).filter(o=>o.spriteAnimation2d);ok('export',ents.length===exp.count,'package carries '+ents.length+'/'+exp.count+' sprite objects of the exported scene');
   ok('export',ents.every(o=>typeof o.spriteDataUrl==='string'&&o.spriteDataUrl.startsWith('data:image/png')),'a sprite lost its image in the package');
   await rm(exportRoot,{recursive:true,force:true});for(const [n,b] of files){const f=path.join(exportRoot,n);await mkdir(path.dirname(f),{recursive:true});await writeFile(f,b)}
   const gp=await ctx.newPage(),gerr=[];gp.on('pageerror',e=>gerr.push(e.message));gp.on('console',m=>{if(m.type()==='error'&&!/404|Failed to load resource|favicon/.test(m.text()))gerr.push(m.text().slice(0,200))});
   stage('export unzipped');await gp.goto(exportOrigin+'/index.html',{waitUntil:'load',timeout:120000});stage('exported game loaded');await gp.waitForTimeout(2500);
   const start=gp.locator('button:has-text("Jouer"), button:has-text("Play"), #startGame, .start-button').first();if(await start.count()&&await start.isVisible().catch(()=>false)){await start.click().catch(()=>{});await gp.waitForTimeout(2000)}
   const painted=await gp.evaluate(()=>{const c=[...document.querySelectorAll('canvas')].sort((a,b)=>b.width*b.height-a.width*a.height)[0];if(!c)return -1;const g=c.getContext('2d');if(!g)return -2;const d=g.getImageData(0,0,c.width,c.height).data,h=new Map();for(let i=0;i<d.length;i+=4){const k=d[i]<<16|d[i+1]<<8|d[i+2];h.set(k,(h.get(k)||0)+1)}let bg=0;for(const v of h.values())bg=Math.max(bg,v);return d.length/4-bg});// pixels that are not the background
   await gp.screenshot({path:path.join(out,model+'.export.png')});await gp.close();
   ok('export',!gerr.length,'exported game errors: '+gerr.slice(0,3).join(' | '));ok('export',painted>=40,'exported game draws '+painted+' non-background pixels');r.notes.push('export: '+exp.files+' files, game started, '+painted+' sprite pixels drawn')}
  stage('exported');
  ok('console',!errs.length,errs.slice(0,3).join(' | '));
 }catch(e){r.failures.push('run: '+String(e.message||e).slice(0,300));r.checks.run=false}
 finally{await ctx.close()}
 }
 const keys=['import','side','top','iso','animations','sockets','pivots','recolour','save','export',...(UNITS?['dimensions']:[])].filter(k=>!tag||k!=='sockets'||r.checks.sockets!==undefined);
 r.certified=keys.every(k=>r.checks[k]===true)&&!r.failures.length;
 console.log((r.certified?'CERTIFIED ':'NOT CERTIFIED ')+model,keys.map(k=>k+':'+(r.checks[k]===true?'ok':r.checks[k]===false?'FAIL':'-')).join(' '),r.failures.slice(0,3).join(' | '));
 await writeFile(path.join(out,'report.json'),JSON.stringify(report,null,1));
}
report.finished=new Date().toISOString();await writeFile(path.join(out,'report.json'),JSON.stringify(report,null,1));
await browser.close();server.close();exportServer.close();
const n=Object.values(report.models).filter(m=>m.certified).length;console.log(n+'/'+Object.keys(report.models).length+' models passed sampled-export certification in Engine');process.exit(n===Object.keys(report.models).length?0:1);
