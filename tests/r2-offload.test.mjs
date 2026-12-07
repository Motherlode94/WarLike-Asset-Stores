import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {isOffloaded,routesFor,offloadEnabled} from '../scripts/r2-plan.mjs';
import {r2Key,serveFromR2} from '../functions/_r2-assets.js';

const config=JSON.parse(await readFile(new URL('../r2-offload.json',import.meta.url),'utf8'));

test('the R2 plan keeps catalogues on Pages and sends the heavy files of listed folders to R2',()=>{
 assert.equal(config.bucket,'warlike-asset-store');assert.equal(config.binding,'STORE_R2');
 assert.ok(config.folders.includes('warlike-originals-2d'));
 assert.equal(isOffloaded('warlike-originals-2d/military/side/usa-fusilier.png',config),true);
 assert.equal(isOffloaded('warlike-originals-2d/military/side/usa-fusilier.sprites.json',config),true);
 assert.equal(isOffloaded('warlike-originals-2d/military/sprites.json',config),false,'catalogue stays on Pages');
 assert.equal(isOffloaded('warlike-originals-2d/index.json',config),false);
 assert.equal(isOffloaded('warlike-originals-2d/military/preview.png',config),false);
 assert.equal(isOffloaded('kenney/tanks/tank.png',config),false,'folders not listed stay on Pages');
 assert.equal(isOffloaded('warlike-originals-2d/../kenney/x.png',config),false);
 assert.deepEqual(routesFor(config,false),{version:1,include:['/__warlike-r2-disabled'],exclude:[]},'disabled: the Function never runs');
 assert.deepEqual(routesFor(config,true).include,config.folders.map(f=>'/assets/free/'+f+'/*'));
 assert.equal(offloadEnabled({enabled:false},{WARLIKE_R2_OFFLOAD:'1'}),true);assert.equal(offloadEnabled({enabled:true},{WARLIKE_R2_OFFLOAD:'0'}),false);
 assert.equal(offloadEnabled({enabled:false},{}),false);
});

test('the Function keys R2 objects by their historic URL and refuses unsafe paths',()=>{
 assert.equal(r2Key('/assets/free/warlike-originals-2d/population/side/pompier.png'),'assets/free/warlike-originals-2d/population/side/pompier.png');
 assert.equal(r2Key('/assets/free/warlike-originals-2d/population/sprites.json'),null);
 assert.equal(r2Key('/assets/free/warlike-originals-2d/%2e%2e/x.png'),null);assert.equal(r2Key('/other/x.png'),null);assert.equal(r2Key('/assets/free/%E0%A4%A'),null);
});

const fakeBucket=objects=>({async get(key,{onlyIf}={}){const o=objects[key];if(!o)return null;const etag='"'+o.etag+'"';
 if(onlyIf?.get?.('if-none-match')===etag)return {httpEtag:etag,size:o.body.length,writeHttpMetadata(h){h.set('content-type',o.type)}};
 return {httpEtag:etag,size:o.body.length,body:new Blob([o.body]).stream(),writeHttpMetadata(h){h.set('content-type',o.type)}}}});
const ctx=(url,env,method='GET',headers={})=>({request:new Request('https://warlike-asset-stores.pages.dev'+url,{method,headers}),env,next:async()=>new Response('static',{status:200,headers:{'x-from':'pages'}})});

test('R2 hit: bytes, type, ETag, cache and CORS; miss or no binding: the static Pages file',async()=>{
 const env={STORE_R2:fakeBucket({'assets/free/warlike-originals-2d/a/b.png':{body:'PNGDATA',etag:'e1',type:'image/png'}})};
 let r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/b.png',env));
 assert.equal(r.status,200);assert.equal(await r.text(),'PNGDATA');assert.equal(r.headers.get('content-type'),'image/png');
 assert.equal(r.headers.get('etag'),'"e1"');assert.equal(r.headers.get('access-control-allow-origin'),'*');assert.equal(r.headers.get('x-warlike-source'),'r2');
 r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/b.png',env,'GET',{'if-none-match':'"e1"'}));assert.equal(r.status,304);
 r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/b.png',env,'HEAD'));assert.equal(r.status,200);assert.equal(r.headers.get('content-length'),'7');
 r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/missing.png',env));assert.equal(r.headers.get('x-from'),'pages','missing in R2 → Pages');
 r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/sprites.json',env));assert.equal(r.headers.get('x-from'),'pages','catalogue → Pages');
 r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/b.png',{}));assert.equal(r.headers.get('x-from'),'pages','no binding → Pages');
 r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/b.png',env,'POST'));assert.equal(r.headers.get('x-from'),'pages');
});

test('the build runs the R2 post-build step and the sync workflow only copies',async()=>{
 const pkg=JSON.parse(await readFile(new URL('../package.json',import.meta.url),'utf8'));assert.match(pkg.scripts.build,/r2-postbuild\.mjs/);
 const wf=await readFile(new URL('../.github/workflows/r2-sync.yml',import.meta.url),'utf8');
 assert.match(wf,/rclone copy/);assert.doesNotMatch(wf,/rclone (sync|delete|purge)/,'objects are never deleted: old references stay valid');
});
