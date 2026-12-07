import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {generatePrototypeAssets} from '../scripts/generate-prototype-assets.mjs';
import {isAnimated,clipsOf,safeSpritePath} from '../sprite-catalog.js';
test('six animated mannequin projections and six VFX have distinct real frames at stable dimensions',async()=>{
 const dir=await mkdtemp(path.join(tmpdir(),'warlike-sprites-'));
 try{
  const {sprites}=await generatePrototypeAssets(dir),animated=sprites.filter(isAnimated);
  assert.equal(animated.length,12);
  assert.equal(animated.filter(a=>a.category==='Characters').length,6);
  assert.equal(animated.filter(a=>a.category==='Effects').length,6);
  for(const a of animated){
   assert.equal(clipsOf(a).length,a.category==='Characters'?6:1);
   for(const [name,frames] of clipsOf(a)){
    const hashes=new Set();assert.ok(frames.length>=8);
    for(const url of frames){
     assert.ok(safeSpritePath(url));const raw=await readFile(path.join(dir,path.basename(url)));
     assert.equal(raw.toString('hex',0,8),'89504e470d0a1a0a');assert.equal(raw.readUInt32BE(16),a.width);assert.equal(raw.readUInt32BE(20),a.height);
     hashes.add(createHash('sha256').update(raw).digest('hex'));
    }
    assert.ok(hashes.size>=2,a.id+' '+name);
    assert.ok(a.clipFps[name]>0);
   }
   assert.ok(Number.isFinite(a.pivot.x)&&Number.isFinite(a.pivot.y));
  }
 }finally{await rm(dir,{recursive:true,force:true})}
});
