import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {toStoreAsset} from '../catalog-bundled.js';
import {recommendedGenres} from '../genre-relevance.js';
const file=path=>new URL('../'+path,import.meta.url);
const chars=JSON.parse(readFileSync(file('assets/free/warlike-originals/models.json'),'utf8')).filter(m=>m.id.startsWith('warlike-originals-character-'));
const CLIPS=['Idle','Walk','Run','Sprint','Jump','Crouch','Sit','Attack','Aim','Carry','Interact','Death'];

test('the WarLike Originals characters are rigged, skinned, animated GLB files with their technical sheet',()=>{
 assert.ok(chars.length>=20,String(chars.length));
 assert.equal(new Set(chars.map(c=>c.id)).size,chars.length);
 for(const c of chars){
  assert.equal(c.license,'CC0-1.0');assert.equal(c.original,true);assert.equal(c.category,'Characters');
  const raw=readFileSync(file(c.url));assert.equal(raw.toString('ascii',0,4),'glTF',c.id);assert.equal(raw.readUInt32LE(8),raw.length,c.id);
  const doc=JSON.parse(raw.toString('utf8',20,20+raw.readUInt32LE(12)).trim());
  assert.equal(doc.skins?.length,1,c.id+' has a skin');assert.equal(doc.skins[0].joints.length,c.rig.bones,c.id);
  assert.ok(doc.nodes.some(n=>n.name==='mixamorig:Hips')&&doc.nodes.some(n=>n.name==='mixamorig:RightHand'),c.id+' Mixamo bone names');
  const names=doc.animations.map(a=>a.name);// Body clips first, then the facial expressions of Engine's face rig (Face_*).
  assert.deepEqual(names.slice(0,CLIPS.length),CLIPS,c.id);assert.ok(names.slice(CLIPS.length).every(n=>/^Face_[A-Za-z]+$/.test(n)),c.id+' extra clips are facial expressions');assert.deepEqual(c.animationClips,names);
  assert.ok(doc.meshes.every(m=>m.primitives.every(p=>p.attributes.JOINTS_0!==undefined&&p.attributes.WEIGHTS_0!==undefined)),c.id+' skinned primitives');
  for(const s of c.rig.sockets)assert.ok(doc.nodes.some(n=>n.name===s),c.id+' socket '+s);
  assert.equal(doc.asset.extras?.warlikeCharacter?.author,'WarLike Originals');
  assert.ok(c.triangles>1000&&c.triangles<8000,c.id);assert.ok(c.rig.materials.length>0&&c.rig.garments.includes('Body'));
  assert.ok(existsSync(file(c.thumbnailUrl)),c.id);
  const store=toStoreAsset(c,'WarLike Originals');assert.ok(store?.url&&store.thumb,c.id);assert.equal(store.animationClips,names.length);
  assert.ok(recommendedGenres(c).length>0,c.id);
 }
});
