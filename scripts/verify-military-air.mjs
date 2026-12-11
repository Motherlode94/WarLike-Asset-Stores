// Batch certification: verify actual bytes independently of the importer.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {toStoreAsset} from '../catalog-bundled.js';
const revision='6401b23473cec7af59bfe98c1b8a03ae9a5ebed7';
const manifest=JSON.parse(fs.readFileSync('assets/free/warlike-originals/models.json'));
const applied=JSON.parse(fs.readFileSync(process.argv[2])),repeat=JSON.parse(fs.readFileSync(process.argv[3]));
assert.equal(applied.engineRevision,revision);
assert.equal(repeat.engineRevision,revision);
assert.equal(repeat.additions.length,0,'second plan must be idempotent');
const rows=[];
const hashes=new Map();
function verify(url,declared){
 assert.match(url,/^\.\/assets\/free\/warlike-originals\/(?:military-artillery|military-aircraft|military-drones)\//);
 assert.ok(!url.split('/').includes('..'));
 const raw=fs.readFileSync(url);
 const hash=createHash('sha256').update(raw).digest('hex');
 if(declared.sha256)assert.equal(hash,declared.sha256,url);
 if(declared.bytes!==undefined)assert.equal(raw.length,declared.bytes,url);
 assert.equal(raw.toString('ascii',0,4),'glTF',url);
 assert.equal(raw.readUInt32LE(8),raw.length,url);
 hashes.set(url,hash);
}
assert.equal(new Set(manifest.map(a=>a.id)).size,manifest.length);
for(const [lot,family,expected] of [['Artillery','military-artillery',4],['Aircraft','military-aircraft',5],['Drones','military-drones',8]]){
 const all=manifest.filter(a=>a.url?.startsWith('./assets/free/warlike-originals/'+family+'/'));
 const masters=all.filter(a=>!a.stateOf&&!a.variantOf&&!/-damaged(?:-light)?$/.test(a.id));
 assert.equal(masters.length,expected,lot+' masters');
 assert.equal(all.length,expected*3,lot+' state records');
 for(const a of masters){
  assert.equal(a.id,a.engineId);
  assert.equal(a.license,'CC0-1.0');
  assert.ok(a.thumbnailUrl&&fs.statSync(a.thumbnailUrl).size>0,a.id+' thumbnail');
  assert.ok(toStoreAsset(a,'WarLike Originals')?.thumb,a.id+' Store card');
  assert.ok(a.states?.master&&a.states?.damagedLight&&a.states?.damaged,a.id+' three states');
  for(const s of Object.values(a.states))verify(s.url,s);
  const variants=all.filter(v=>v.stateOf===a.id||v.variantOf===a.id);
  assert.equal(variants.length,2,a.id+' variant records');
  assert.equal(new Set(variants.map(v=>v.assetState)).size,2,a.id+' variant kinds');
  for(const v of variants)verify(v.url,v);
  assert.equal(a.lods?.length,2,a.id+' LODs');
  for(const l of a.lods)verify(l.url,l);
  assert.deepEqual(a.variants.map(v=>v.level),['lod0','lod1','lod2']);
  for(const v of a.variants){assert.equal(v.contentType,'model/gltf-binary');verify(v.url,v)}
  assert.equal(toStoreAsset(a,'WarLike Originals').variants.length,3);
  verify(a.url,a);
 }
 rows.push({lot,family,masters:masters.length,stateRecords:all.length});
}
assert.equal(hashes.size,85,'17 masters with three states and two LODs');
console.log(JSON.stringify({schema:'warlike.store.sync.receipt.v1',engineRevision:revision,families:rows,verifiedGlbFiles:hashes.size,missingPreviews:applied.missingPreviews,sha256:Object.fromEntries([...hashes].sort())},null,2));
