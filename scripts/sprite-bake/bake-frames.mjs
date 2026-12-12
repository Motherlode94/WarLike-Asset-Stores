// WAR Sprite Baker, Store side (Claude 2D): captures the frames of WarLike Originals GLB masters with Engine's
// Sprite Baker (WarLike-Engine scripts/sprite-baker/capture.mjs, Engine's own PBR shader, GLB parser and clip
// evaluator) in Chromium, without touching the renderer. One RGBA frame per view, direction, clip and time, plus the
// same frame with the paint materials in pure red / green / blue (material mask pass).
// Usage: WARLIKE_ENGINE=<Engine checkout with SB.01> node scripts/sprite-bake/bake-frames.mjs <plan.json> <out dir>
// The plan is written by bake_masters.py; the frames are packed into atlases by the same script.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import path from 'node:path';
import {installLayerRoute} from './layer-route.mjs';
import {pathToFileURL} from 'node:url';
const engine=path.resolve(process.env.WARLIKE_ENGINE||'../WarLike-Engine');
const {serve,launch}=await import(pathToFileURL(path.join(engine,'scripts/ws-export-browser.mjs')).href);
const [planFile,outDir]=process.argv.slice(2);
const plan=JSON.parse(readFileSync(planFile,'utf8'));
const {server,origin}=await serve(engine);const browser=await launch();
try{
 const page=await browser.newPage();
 await installLayerRoute(page,origin,process.env.WARLIKE_LAYER_DIR);
 await page.goto(origin+'/index.html',{waitUntil:'load'});
 for(const model of plan.models){
  const dir=path.join(outDir,model.id);mkdirSync(dir,{recursive:true});
  for(const variant of model.variants){  // master, wreck…: one baker per GLB
   const shots=await page.evaluate(async({url,jobs,key})=>{
    const {createSpriteBaker,spriteFramePng}=await import('/scripts/sprite-baker/capture.mjs');
    const b=createSpriteBaker(await (await fetch(url)).arrayBuffer());
    const b64=async blob=>{const a=new Uint8Array(blob instanceof Blob?await blob.arrayBuffer():blob);let t='';for(let i=0;i<a.length;i+=32768)t+=String.fromCharCode(...a.subarray(i,i+32768));return btoa(t)};
    const out=[];
    try{for(const j of jobs){
     const base={width:j.width,height:j.height,pixelsPerMeter:j.ppm,yaw:j.yaw,pitch:j.pitch,pivot:j.pivot||[0,0,0],anchor:j.anchor,clip:j.clip,time:j.time,loop:j.loop??!!j.clip,supersample:j.supersample||2};
     let rgba;try{rgba=await b64(await spriteFramePng(b.capture({...base,materialColors:{}})))}catch(e){throw Error(j.name+' ('+url+'): '+e.message)}
     const keyed=key?await b64(await spriteFramePng(b.capture({...base,materialColors:key}))):null;
     out.push({name:j.name,rgba,keyed});
    }}finally{b.dispose()}
    return out},{url:'/'+variant.url.replace(/^\.\//,''),jobs:variant.jobs,key:variant.keyColors||null});
   for(const s of shots){
    writeFileSync(path.join(dir,s.name+'.png'),Buffer.from(s.rgba,'base64'));
    if(s.keyed)writeFileSync(path.join(dir,s.name+'.key.png'),Buffer.from(s.keyed,'base64'));
   }
   console.log(model.id,variant.name,shots.length,'frames');
  }
 }
}finally{await browser.close();server.close()}
