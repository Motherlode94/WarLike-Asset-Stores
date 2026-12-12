// BAKER.04a — isolated high-resolution capture pilot; never publishes catalogue assets.
// Usage: WARLIKE_ENGINE=/path/to/Engine node scripts/sprite-bake/bake-frames-pilot.mjs plan.json /new/staging-dir
import {readFileSync,writeFileSync,mkdirSync,mkdtempSync,renameSync,rmSync,existsSync} from 'node:fs';
import path from 'node:path';
import {installLayerRoute} from './layer-route.mjs';
import {pathToFileURL} from 'node:url';

const safeName = s => typeof s === 'string' && /^[a-zA-Z0-9][a-zA-Z0-9_.-]*$/.test(s) && !s.includes('..');
export function validatePlan(plan) {
  if (!Array.isArray(plan?.models) || !plan.models.length) throw Error('Explicit nonempty model plan required');
  const ids = new Set();
  for (const model of plan.models) {
    if (!safeName(model.id) || ids.has(model.id)) throw Error('Invalid/duplicate model id');
    ids.add(model.id);
    if (!Array.isArray(model.variants) || !model.variants.length) throw Error('No variants: '+model.id);
    const names = new Set();
    for (const variant of model.variants) {
      if (typeof variant.url !== 'string' || !variant.url || variant.url.includes('..') ||
          /[:?#\\]/.test(variant.url) || variant.url.startsWith('//')) throw Error('Invalid local GLB URL');
      if (!Array.isArray(variant.jobs) || !variant.jobs.length) throw Error('No capture jobs');
      for (const j of variant.jobs) {
        if (!safeName(j.name) || names.has(j.name) || j.name.endsWith('.key')) throw Error('Invalid/duplicate job name');
        names.add(j.name);
        if (![j.width,j.height].every(v=>Number.isInteger(v)&&v>0&&v<=8192)) throw Error('Capture dimensions outside 1..8192');
        if (!Number.isFinite(j.ppm)||j.ppm<=0) throw Error('Invalid capture scale');
      }
    }
  }
}

async function main() {
  const [planFile,outDir] = process.argv.slice(2);
  if (!planFile || !outDir || !process.env.WARLIKE_ENGINE) throw Error('Explicit plan, fresh output and WARLIKE_ENGINE required');
  const plan=JSON.parse(readFileSync(planFile,'utf8'));
  validatePlan(plan);
  const dest=path.resolve(outDir);
  if (existsSync(dest)) throw Error('Output already exists: '+dest);
  const engine=path.resolve(process.env.WARLIKE_ENGINE);
  const {serve,launch}=await import(pathToFileURL(path.join(engine,'scripts/ws-export-browser.mjs')).href);
  mkdirSync(path.dirname(dest),{recursive:true});
  const stage=mkdtempSync(path.join(path.dirname(dest),'.baker04-pilot-'));
  let server,browser;
  try {
    const served=await serve(engine);server=served.server;
    browser=await launch();
    const page=await browser.newPage();
    await installLayerRoute(page,served.origin,process.env.WARLIKE_LAYER_DIR);
    await page.goto(served.origin+'/index.html',{waitUntil:'load'});
    for (const model of plan.models) {
      const dir=path.join(stage,model.id);mkdirSync(dir);
      for (const variant of model.variants) {
        const key=variant.keyColors && Object.keys(variant.keyColors).length ? variant.keyColors : null;
        await page.evaluate(async({url,key})=>{
          const {createSpriteBaker,createTexturedSpriteBaker,spriteFramePng}=await import('/scripts/sprite-baker/capture.mjs');
          const response=await fetch(url);
          if(!response.ok) throw Error('GLB unavailable: '+url+' '+response.status);
          const data=await response.arrayBuffer();
          // A textured tint is not a categorical mask. The synchronous factory rejects
          // textured GLBs: fail closed until the dedicated textured mask path is certified.
          const baker=key ? createSpriteBaker(data) : await createTexturedSpriteBaker(data);
          globalThis.__warBakePilot={baker,spriteFramePng,key};
        },{url:'/'+variant.url.replace(/^\.\//,'').replace(/^\//,''),key});
        try {
          for (const j of variant.jobs) {
            const shot=await page.evaluate(async j=>{
              const {baker,spriteFramePng,key}=globalThis.__warBakePilot;
              const base={width:j.width,height:j.height,pixelsPerMeter:j.ppm,yaw:j.yaw,pitch:j.pitch,pivot:j.pivot||[0,0,0],anchor:j.anchor,clip:j.clip,time:j.time,loop:j.loop??!!j.clip,supersample:j.supersample??2};
              const capture=async (colors,supersample)=>{
                const frame=baker.captureTiled({...base,materialColors:colors,supersample,tileSize:2048});
                const png=await spriteFramePng(frame);
                const bytes=new Uint8Array(png instanceof Blob?await png.arrayBuffer():png);
                let binary='';
                for(let i=0;i<bytes.length;i+=32768)binary+=String.fromCharCode(...bytes.subarray(i,i+32768));
                return btoa(binary);
              };
              // Keep coverage identical between colour and keyed passes.
              return {rgba:await capture({},base.supersample),keyed:key?await capture(key,base.supersample):null};
            },j);
            writeFileSync(path.join(dir,j.name+'.png'),Buffer.from(shot.rgba,'base64'),{flag:'wx'});
            if(shot.keyed)writeFileSync(path.join(dir,j.name+'.key.png'),Buffer.from(shot.keyed,'base64'),{flag:'wx'});
          }
        }finally{
          await page.evaluate(()=>{globalThis.__warBakePilot?.baker.dispose();delete globalThis.__warBakePilot});
        }
      }
    }
    writeFileSync(path.join(stage,'capture-plan.json'),JSON.stringify(plan,null,2)+'\n');
    if(existsSync(dest))throw Error('Output already exists: '+dest);
    renameSync(stage,dest);
  }finally{
    try{if(browser)await browser.close()}finally{if(server)server.close();rmSync(stage,{recursive:true,force:true})}
  }
}

if(process.argv[1] && import.meta.url===pathToFileURL(path.resolve(process.argv[1])).href)await main();
