import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {generatePrototypeAssets} from '../scripts/generate-prototype-assets.mjs';
import {prepareLibraryAsset,STORE_ORIGIN} from '../library-client.js';
import {toStoreAsset} from '../catalog-bundled.js';
import {digestHex,bundleFingerprintInput} from '../store-bundle.js';
test('real animated prototype files are embedded, deduplicated and hashed with their metadata',async()=>{
 const dir=await mkdtemp(path.join(tmpdir(),'store-p05b-'));
 try{
  const {models,sprites}=await generatePrototypeAssets(dir);
  const a=sprites.find(s=>Object.keys(s.frames||{}).length>3),requests=[];
  const fetcher=async url=>{assert.equal(new URL(url).origin,STORE_ORIGIN);requests.push(url);return new Response(await readFile(path.join(dir,path.basename(new URL(url).pathname))),{headers:{'content-type':url.endsWith('.glb')?'model/gltf-binary':'image/png'}})};
  const p=await prepareLibraryAsset(a,{origin:STORE_ORIGIN,fetcher});
  const urls=[...new Set(Object.values(p.asset.frames).flat())];
  assert.equal(p.bundle.frames.length,urls.length);assert.equal(new Set(requests).size,requests.length);
  assert.deepEqual(p.bundle.metadata.pivot,a.pivot);assert.equal(p.bundle.metadata.pixelsPerMeter,a.pixelsPerMeter);assert.deepEqual(p.bundle.metadata.clipFps,a.clipFps);assert.deepEqual(p.bundle.metadata.clipDurations,a.clipDurations);
  for(const f of p.bundle.frames){const raw=Buffer.from(f.data,'base64');assert.equal(raw.length,f.byteLength);assert.equal(await digestHex(raw),f.sha256);assert.deepEqual(raw,await readFile(path.join(dir,path.basename(new URL(f.url).pathname))))}
  assert.equal(p.bundle.sha256,await digestHex(bundleFingerprintInput(p.bundle.metadata,p.bundle.frames)));
  const m=models.find(m=>m.materialSlots?.length>1);assert.deepEqual(toStoreAsset(m,m.author).materialSlots,m.materialSlots);
  const mp=await prepareLibraryAsset(m,{origin:STORE_ORIGIN,fetcher});assert.deepEqual(mp.bundle.metadata.materialSlots,m.materialSlots);assert.deepEqual(mp.bundle.frames,[]);
  await assert.rejects(prepareLibraryAsset(a,{origin:STORE_ORIGIN,fetcher:async url=>url===p.asset.providerUrl?fetcher(url):new Response('missing',{status:404})}),/HTTP 404/);
 }finally{await rm(dir,{recursive:true,force:true})}
});
