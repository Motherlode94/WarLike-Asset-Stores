// Independent verification of actual synchronized assets and retained old binaries.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {toStoreAsset} from '../catalog-bundled.js';
import {recommendedGenres} from '../genre-relevance.js';
import {REVISION,LEGACY,VERSIONED} from './sync-military-vehicles.mjs';
const m=JSON.parse(fs.readFileSync('assets/free/warlike-originals/models.json'));
const applied=JSON.parse(fs.readFileSync(process.argv[2])),repeat=JSON.parse(fs.readFileSync(process.argv[3]));
assert.equal(applied.engineRevision,REVISION);assert.equal(repeat.engineRevision,REVISION);
assert.equal(applied.additions.length,78);assert.equal(repeat.additions.length,0);assert.equal(repeat.existing.length,78);
assert.equal(applied.legacy.length,14);
assert.equal(new Set(m.map(x=>x.id)).size,m.length);
assert.equal(new Set(m.filter(x=>x.engineId).map(x=>x.engineId)).size,m.filter(x=>x.engineId).length);
const hash=raw=>createHash('sha256').update(raw).digest('hex');
const hashes=new Map();
function verify(url,declared){
 assert.ok(url.startsWith(VERSIONED)&&!url.split('/').includes('..'),url);
 const raw=fs.readFileSync(url),sha=hash(raw);
 if(declared.sha256)assert.equal(sha,declared.sha256,url);
 if(declared.bytes!==undefined)assert.equal(raw.length,declared.bytes,url);
 assert.equal(raw.toString('ascii',0,4),'glTF');assert.equal(raw.readUInt32LE(4),2);assert.equal(raw.readUInt32LE(8),raw.length);
 hashes.set(url,sha);
 return JSON.parse(raw.toString('utf8',20,20+raw.readUInt32LE(12)).trim());
}
const all=m.filter(a=>a.url?.startsWith(VERSIONED)),masters=all.filter(a=>!a.stateOf&&!a.variantOf&&!/-damaged(?:-light)?$/.test(a.id));
assert.equal(masters.length,26);assert.equal(all.length,78);
for(const old of applied.legacy){
 assert.ok(old.url.startsWith(LEGACY)&&!old.url.startsWith(VERSIONED));
 const bytes=fs.readFileSync(old.url);assert.equal(hash(bytes),old.sha256);assert.equal(bytes.length,old.bytes);
 assert.ok(masters.some(a=>a.id===old.id&&a.engineId===old.engineId),old.id);
}
for(const a of masters){
 const doc=verify(a.url,a);
 assert.deepEqual((doc.animations||[]).map(x=>x.name).filter(Boolean),a.animationClips);
 assert.equal(a.license,'CC0-1.0');assert.ok(a.thumbnailUrl&&fs.statSync(a.thumbnailUrl).size>0);assert.ok(toStoreAsset(a,'WarLike Originals')?.thumb);assert.ok(recommendedGenres(a).length>0);
 assert.ok(a.states?.master&&a.states?.damagedLight&&a.states?.damaged);
 for(const [state,s] of Object.entries(a.states)){verify(s.url,s);if(state!=='master'){const v=all.find(v=>v.id===s.id);assert.ok(v&&v.stateOf===a.id&&v.assetState===state&&v.url===s.url,a.id+' '+state)}}
 const variants=all.filter(v=>v.stateOf===a.id||v.variantOf===a.id);
 assert.equal(variants.length,2);assert.equal(new Set(variants.map(v=>v.assetState)).size,2);
 for(const v of variants){verify(v.url,v);assert.equal(v.variants.length,1);verify(v.variants[0].url,v.variants[0]);}
 assert.equal(a.lods.length,2);for(const l of a.lods)verify(l.url,l);
 assert.deepEqual(a.variants.map(v=>v.level),['lod0','lod1','lod2']);for(const v of a.variants){assert.equal(v.contentType,'model/gltf-binary');verify(v.url,v);}
 assert.equal(toStoreAsset(a,'WarLike Originals').variants.length,3);
}
assert.equal(hashes.size,130);
console.log(JSON.stringify({schema:'warlike.store.sync.receipt.v1',engineRevision:REVISION,families:[{family:'military-vehicles',masters:26,stateRecords:78}],legacyPreserved:applied.legacy,verifiedGlbFiles:hashes.size,missingPreviews:applied.missingPreviews,sha256:Object.fromEntries([...hashes].sort())},null,2));
