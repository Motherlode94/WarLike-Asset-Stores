import {test} from 'node:test';
import assert from 'node:assert/strict';
import {validatePlan} from './bake-frames-pilot.mjs';

const plan=()=>({models:[{id:'pilot',variants:[{url:'assets/pilot.glb',jobs:[{name:'static.iso.ne.Idle.0',width:8192,height:4096,ppm:64}]}]}]});
test('accepts explicit 8192px master capture',()=>assert.doesNotThrow(()=>validatePlan(plan())));
test('rejects oversized or invalid dimensions and scale',()=>{
  for(const [field,value] of [['width',8193],['height',0],['width',1.5],['ppm',0],['ppm',NaN]]){
    const p=plan();p.models[0].variants[0].jobs[0][field]=value;
    assert.throws(()=>validatePlan(p));
  }
});
test('rejects empty or colliding jobs and unsafe file names',()=>{
  assert.throws(()=>validatePlan({models:[]}));
  const p=plan();p.models[0].variants[0].jobs.push({...p.models[0].variants[0].jobs[0]});
  assert.throws(()=>validatePlan(p));
  for(const name of ['../escape','x/y','frame.key']){
    const q=plan();q.models[0].variants[0].jobs[0].name=name;assert.throws(()=>validatePlan(q));
  }
});
test('rejects external GLB URL',()=>{
  const p=plan();p.models[0].variants[0].url='https://example.com/model.glb';assert.throws(()=>validatePlan(p));
});


// Guard both capture entry points against reintroducing a different sampling
// grid for the keyed pass. Actual GLB edge coverage is certified separately.
test('colour and key use the same supersampling in tiled and legacy capture',async()=>{
  const {readFile}=await import('node:fs/promises');
  const tiled=await readFile(new URL('./bake-frames-pilot.mjs',import.meta.url),'utf8');
  const legacy=await readFile(new URL('./bake-frames.mjs',import.meta.url),'utf8');
  assert.match(tiled,/rgba:await capture\(\{\},base\.supersample\),keyed:key\?await capture\(key,base\.supersample\)/);
  assert.match(legacy,/b\.capture\(\{\.\.\.base,materialColors:\{\}\}\)/);
  assert.match(legacy,/b\.capture\(\{\.\.\.base,materialColors:key\}\)/);
});


test('isolated layer route serves only files inside the run directory',async()=>{
  const {mkdtemp,writeFile,mkdir,rm,realpath}=await import('node:fs/promises');
  const {tmpdir}=await import('node:os');
  const {join}=await import('node:path');
  const {installLayerRoute}=await import('./layer-route.mjs');
  const temp=await mkdtemp(join(tmpdir(),'baker-route-'));
  try{
    const root=join(temp,'layers');await mkdir(root);
    await writeFile(join(root,'pilot.base.glb'),'glb');
    await writeFile(join(temp,'outside.glb'),'outside');
    let handler,pattern;
    const page={route:async(p,h)=>{pattern=p;handler=h}};
    const origin='http://127.0.0.1:12345';
    await installLayerRoute(page,origin,root);
    assert.equal(pattern,origin+'/.sprite-bake-layers/**');
    const request=async name=>{
      let result;
      await handler({request:()=>({url:()=>origin+'/.sprite-bake-layers/'+name}),fulfill:async r=>{result=r}});
      return result;
    };
    assert.equal((await request('pilot.base.glb')).path,join(await realpath(root),'pilot.base.glb'));
    for(const name of ['missing.glb','%2e%2e%2foutside.glb','sub/pilot.base.glb','outside.glb','pilot.txt']){
      assert.equal((await request(name)).status,404);
    }
    await installLayerRoute(page,origin,undefined);
    assert.equal((await request('pilot.base.glb')).status,404);
  }finally{await rm(temp,{recursive:true,force:true})}
});
