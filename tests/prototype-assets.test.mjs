import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {inflateSync} from 'node:zlib';
import {generatePrototypeAssets} from '../scripts/generate-prototype-assets.mjs';
import {toStoreAsset} from '../catalog-bundled.js';
import {isSpriteAsset} from '../sprite-catalog.js';
const digest=b=>createHash('sha256').update(b).digest('hex');
test('real distinct prototype GLBs, normals, metre pivots and three mesh-derived PNG views',async()=>{
 const dir=await mkdtemp(path.join(tmpdir(),'warlike-prototypes-'));
 try{
  const {models,sprites}=await generatePrototypeAssets(dir);
  assert.ok(models.length>=45);assert.equal(sprites.length,models.length*3+12);
  assert.equal(new Set(models.map(m=>m.id)).size,models.length);
  assert.equal(new Set(models.map(m=>m.sha256)).size,models.length);
  assert.equal(new Set(sprites.map(s=>s.id)).size,sprites.length);
  const docs=new Map();
  for(const m of models){
   assert.ok(toStoreAsset(m,'WarLike Prototyping Kit'),m.id);
   const b=await readFile(path.join(dir,path.basename(m.url))),jlen=b.readUInt32LE(12),doc=JSON.parse(b.toString('utf8',20,20+jlen)),bin=28+jlen;
   assert.equal(b.toString('ascii',0,4),'glTF');assert.equal(b.readUInt32LE(8),b.length);
   assert.equal(digest(b),m.sha256);assert.ok(m.triangles>0);assert.equal(doc.extras.unit,'m');
   let count=0,minY=Infinity;
   for(const mesh of doc.meshes){
    const attrs=mesh.primitives[0].attributes,p=doc.accessors[attrs.POSITION],n=doc.accessors[attrs.NORMAL];
    count+=p.count/3;assert.equal(n.count,p.count);minY=Math.min(minY,p.min[1]);
    const nv=doc.bufferViews[n.bufferView];
    for(let i=0;i<n.count;i++){const o=bin+nv.byteOffset+i*12;assert.ok(Math.abs(Math.hypot(b.readFloatLE(o),b.readFloatLE(o+4),b.readFloatLE(o+8))-1)<1e-5)}
   }
   assert.equal(count,m.triangles);assert.ok(Math.abs(minY)<1e-5,m.id+' ground pivot '+minY);docs.set(m.id,doc);
  }
  for(const s of sprites){
   assert.ok(isSpriteAsset(s),s.id);const b=await readFile(path.join(dir,path.basename(s.spriteUrl)));assert.equal(digest(b),s.sha256);
   assert.equal(b.readUInt32BE(16),s.width);assert.equal(b.readUInt32BE(20),s.height);
   const chunks=[];for(let i=8;i<b.length;){const n=b.readUInt32BE(i);if(b.toString('ascii',i+4,i+8)==='IDAT')chunks.push(b.subarray(i+8,i+8+n));i+=12+n}
   const pixels=inflateSync(Buffer.concat(chunks));let opaque=0,clear=0;
   for(let y=0;y<s.height;y++)for(let x=0;x<s.width;x++){const a=pixels[y*(s.width*4+1)+1+x*4+3];if(a)opaque++;else clear++}
   assert.ok(opaque>0&&clear>0,s.id);assert.equal(s.pixelsPerMeter,64);assert.ok(Number.isFinite(s.pivot.x)&&Number.isFinite(s.pivot.y));
  }
  const sphere=docs.get('warlike-prototype-sphere'),cube=docs.get('warlike-prototype-cube');assert.ok(sphere.accessors[0].count>cube.accessors[0].count);
  const thumbIds=models.map(m=>sprites.find(s=>s.spriteUrl===m.thumbnailUrl)?.sha256);
  assert.ok(thumbIds.every(Boolean));assert.ok(new Set(thumbIds).size>=models.length-1);
 }finally{await rm(dir,{recursive:true,force:true})}
});
