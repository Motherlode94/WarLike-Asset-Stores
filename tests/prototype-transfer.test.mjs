import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {generatePrototypeAssets} from '../scripts/generate-prototype-assets.mjs';
import {prepareLibraryAsset,transferFrameReferences,STORE_ORIGIN} from '../library-client.js';
const sha=b=>createHash('sha256').update(b).digest('hex');
test('real prototype assets survive Store packet serialization; all animation references resolve at Store',async()=>{
 const dir=await mkdtemp(path.join(tmpdir(),'warlike-p05-'));
 try{
  const {models,sprites}=await generatePrototypeAssets(dir),animated=sprites.filter(a=>Object.values(a.frames||{}).some(f=>f.length>1));
  assert.ok(animated.length>=12);
  const fetcher=async url=>{
   assert.equal(new URL(url).origin,STORE_ORIGIN);
   const name=path.basename(new URL(url).pathname);
   return new Response(await readFile(path.join(dir,name)),{headers:{'content-type':name.endsWith('.glb')?'model/gltf-binary':'image/png'}});
  };
  for(const a of [...models,...sprites]){
   const pack=JSON.parse(JSON.stringify(await prepareLibraryAsset(a,{origin:STORE_ORIGIN,fetcher})));
   const actual=Buffer.from(pack.binary.data,'base64');
   assert.equal(pack.schema,'warlike.store.asset.v1');
   assert.equal(pack.asset.id,a.id);assert.equal(pack.asset.author,a.author);assert.equal(pack.asset.license,a.license);
   assert.equal(pack.binary.byteLength,actual.length);assert.equal(pack.binary.sha256,sha(actual));assert.equal(pack.binary.sha256,a.sha256);
   assert.equal(new URL(pack.asset.providerUrl).origin,STORE_ORIGIN);
   if(a.thumbnailUrl)assert.equal(pack.asset.thumbnail,new URL(a.thumbnailUrl,STORE_ORIGIN+'/').href);
   if(a.spriteUrl){assert.equal(pack.asset.width,a.width);assert.equal(pack.asset.height,a.height)}
   for(const [clip,frames] of Object.entries(pack.asset.frames||{})){
    assert.equal(frames.length,a.frames[clip].length);
    for(const frame of frames){
     assert.equal(new URL(frame).origin,STORE_ORIGIN);
     const bytes=Buffer.from(await (await fetcher(frame)).arrayBuffer());
     assert.equal(bytes.toString('hex',0,8),'89504e470d0a1a0a');
     assert.equal(bytes.readUInt32BE(16),a.width);assert.equal(bytes.readUInt32BE(20),a.height);
    }
   }
  }
 }finally{await rm(dir,{recursive:true,force:true})}
});
test('unsafe animation references are rejected before transfer',()=>{
 for(const bad of ['https://untrusted.invalid/a.png','/private/a.png','/assets/free/a.glb']){
  assert.throws(()=>transferFrameReferences({walk:[bad]},STORE_ORIGIN));
 }
 assert.deepEqual(transferFrameReferences({idle:['./assets/free/warlike-genre-packs/prototype/x.png']},STORE_ORIGIN),{idle:[STORE_ORIGIN+'/assets/free/warlike-genre-packs/prototype/x.png']});
});
