import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {generatePrototypeAssets} from '../scripts/generate-prototype-assets.mjs';
test('two mannequins have real skins, inverse bind matrices and six nonconstant animations',async()=>{
 const dir=await mkdtemp(path.join(tmpdir(),'warlike-rig-'));
 try{
  const {models}=await generatePrototypeAssets(dir),rigged=models.filter(m=>m.id.includes('mannequin-rig-'));
  assert.equal(rigged.length,2);
  for(const m of rigged){
   const b=await readFile(path.join(dir,path.basename(m.url))),jlen=b.readUInt32LE(12),doc=JSON.parse(b.toString('utf8',20,20+jlen)),bin=28+jlen;
   assert.equal(b.readUInt32LE(8),b.length);
   const get=(i)=>{const a=doc.accessors[i],v=doc.bufferViews[a.bufferView],n={SCALAR:1,VEC3:3,VEC4:4,MAT4:16}[a.type],size=a.componentType===5123?2:4,offset=bin+v.byteOffset+(a.byteOffset||0);return Array.from({length:a.count*n},(_,j)=>size===2?b.readUInt16LE(offset+j*size):b.readFloatLE(offset+j*size))};
   const skin=doc.skins[0];assert.equal(skin.joints.length,22);assert.equal(doc.accessors[skin.inverseBindMatrices].count,22);
   const parents=new Map();doc.nodes.forEach((node,i)=>(node.children||[]).forEach(j=>parents.set(j,i)));
   function rest(j){const t=doc.nodes[j].translation||[0,0,0];return parents.has(j)?rest(parents.get(j)).map((v,i)=>v+t[i]):t}
   const inverse=get(skin.inverseBindMatrices);
   skin.joints.forEach((j,i)=>rest(j).forEach((v,k)=>assert.ok(Math.abs(inverse[i*16+12+k]+v)<1e-5)));
   const used=new Set();
   for(const node of doc.nodes.filter(n=>n.mesh!==undefined)){
    assert.equal(node.skin,0);
    const a=doc.meshes[node.mesh].primitives[0].attributes,weights=get(a.WEIGHTS_0),joints=get(a.JOINTS_0);
    assert.equal(doc.accessors[a.POSITION].count,doc.accessors[a.JOINTS_0].count);
    for(let i=0;i<weights.length;i+=4){assert.equal(weights.slice(i,i+4).reduce((a,b)=>a+b),1);assert.ok(joints[i]<skin.joints.length);used.add(joints[i])}
   }
   assert.ok(used.size>=18);
   assert.deepEqual(doc.animations.map(a=>a.name),['Idle','Walk','Run','Jump','Crouch','Interact']);assert.deepEqual(m.animationClips,doc.animations.map(a=>a.name));
   for(const clip of doc.animations){
    let varying=false;
    for(const ch of clip.channels){
     const s=clip.samplers[ch.sampler],times=get(s.input),values=get(s.output),size=ch.target.path==='rotation'?4:3;
     assert.ok(skin.joints.includes(ch.target.node));assert.equal(values.length,times.length*size);assert.ok(times.every((t,i)=>!i||t>times[i-1]));
     if(ch.target.path==='rotation')for(let i=0;i<values.length;i+=4)assert.ok(Math.abs(Math.hypot(...values.slice(i,i+4))-1)<1e-5);
     if(values.some((v,i)=>Math.abs(v-values[i%size])>1e-5))varying=true;
    }
    assert.ok(varying,clip.name);
   }
   const jump=doc.animations.find(a=>a.name==='Jump'),track=jump.channels.find(c=>c.target.path==='translation'),vals=get(jump.samplers[track.sampler].output);assert.ok(Math.max(...vals.filter((_,i)=>i%3===1))-vals[1]>.3);
  }
 }finally{await rm(dir,{recursive:true,force:true})}
});
