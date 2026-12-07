import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {generatePrototypeAssets} from '../scripts/generate-prototype-assets.mjs';
test('P04 metric building blocks have real dimensions, open passages, named material slots and three projections',async()=>{
 const dir=await mkdtemp(path.join(tmpdir(),'warlike-p04-'));
 try{
  const {models,sprites}=await generatePrototypeAssets(dir);
  const expected={'grid-1m':[1,.102,1],'grid-2m':[2,.102,2],'grid-8m':[8,.102,8],'wall-2m':[2,3,.2],'wall-corner':[2,3,2],'wall-door':[4,3,.2],'wall-window':[4,3,.2],'half-wall':[4,1,.3],'stairs-landing':[2,1,2.6],'roof-gable':[4,1.2,4],'platform-bridge':[4,1.11,1.5],'road-corner':[4,.11,4]};
  for(const [slug,dimensions] of Object.entries(expected)){
   const id='warlike-prototype-'+slug,m=models.find(x=>x.id===id);assert.ok(m,id);
   const raw=await readFile(path.join(dir,slug+'.glb')),len=raw.readUInt32LE(12),doc=JSON.parse(raw.toString('utf8',20,20+len));
   const positions=doc.meshes.map(mesh=>doc.accessors[mesh.primitives[0].attributes.POSITION]);
   for(let i=0;i<3;i++){const size=Math.max(...positions.map(a=>a.max[i]))-Math.min(...positions.map(a=>a.min[i]));assert.ok(Math.abs(size-dimensions[i])<1e-5,id+' axis '+i+' '+size)}
   assert.deepEqual(m.materialSlots.map(s=>s.name),doc.materials.map(s=>s.name));
   m.materialSlots.forEach((s,i)=>assert.deepEqual(s.baseColorFactor,doc.materials[i].pbrMetallicRoughness.baseColorFactor));
   assert.equal(sprites.filter(s=>s.id.startsWith('free-'+id+'-')).length,3);
  }
  for(const [slug,point] of [['wall-door',[0,1,0]],['wall-window',[0,1.5,0]]]){
   const raw=await readFile(path.join(dir,slug+'.glb')),len=raw.readUInt32LE(12),doc=JSON.parse(raw.toString('utf8',20,20+len)),bin=28+len;
   // No triangle in the middle of the opening intersects its central vertical ray along Z.
   for(const mesh of doc.meshes){
    const a=doc.accessors[mesh.primitives[0].attributes.POSITION],v=doc.bufferViews[a.bufferView];
    for(let i=0;i<a.count;i+=3){const vs=Array.from({length:3},(_,j)=>Array.from({length:3},(_,k)=>raw.readFloatLE(bin+v.byteOffset+(i+j)*12+k*4)));
     assert.ok(!(Math.min(...vs.map(v=>v[0]))<point[0]&&Math.max(...vs.map(v=>v[0]))>point[0]&&Math.min(...vs.map(v=>v[1]))<point[1]&&Math.max(...vs.map(v=>v[1]))>point[1]),slug+' opening obstructed');
    }
   }
  }
 }finally{await rm(dir,{recursive:true,force:true})}
});
