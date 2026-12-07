import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {isOffloaded,routesFor,offloadEnabled,prunable,receiptFor} from '../scripts/r2-plan.mjs';
import {r2Key,serveFromR2,preconditionStatus} from '../functions/_r2-assets.js';

const config=JSON.parse(await readFile(new URL('../r2-offload.json',import.meta.url),'utf8'));

test('the R2 plan keeps catalogues on Pages and sends the heavy files of listed folders to R2',()=>{
 assert.equal(config.bucket,'warlike-asset-store');assert.equal(config.binding,'STORE_R2');
 assert.ok(config.folders.includes('warlike-originals-2d'));
 assert.equal(isOffloaded('warlike-originals-2d/military/side/usa-fusilier.png',config),true);
 assert.equal(isOffloaded('warlike-originals-2d/military/side/usa-fusilier.sprites.json',config),true);
 assert.equal(isOffloaded('warlike-originals-2d/military/sprites.json',config),false,'catalogue stays on Pages');
 assert.equal(isOffloaded('warlike-originals-2d/index.json',config),false);
 assert.equal(isOffloaded('warlike-originals-2d/military/preview.png',config),false);
 // R2.02: the 3D WarLike Originals (Kit 2, characters, soldiers, creatures, vehicles) follow; their catalogue stays on Pages.
 assert.ok(config.folders.includes('warlike-originals'));
 assert.equal(isOffloaded('warlike-originals/military/hexa-rifleman.glb',config),true);assert.equal(isOffloaded('warlike-originals/military/previews/hexa-rifleman.png',config),true);
 assert.equal(isOffloaded('warlike-originals/kit2/iso/tank.png',config),true);assert.equal(isOffloaded('warlike-originals/models.json',config),false,'the 3D catalogue stays on Pages');
 assert.equal(isOffloaded('warlike-originals/sprites.json',config),false);assert.equal(config.enabled,false,'nothing leaves Pages until the copy is attested and the offload is switched on');
 assert.equal(isOffloaded('kenney/tanks/tank.png',config),false,'folders not listed stay on Pages');
 assert.equal(isOffloaded('warlike-originals-2d/../kenney/x.png',config),false);
 assert.deepEqual(routesFor(config,false),{version:1,include:config.folders.map(f=>'/assets/free/'+f+'/.r2-receipt.json'),exclude:[]},'disabled: only the receipts reach the Function');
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
 if(onlyIf?.get?.('if-none-match')===etag||(onlyIf?.get?.('if-match')&&onlyIf.get('if-match')!==etag))return {httpEtag:etag,size:o.body.length,writeHttpMetadata(h){h.set('content-type',o.type)}};
 return {httpEtag:etag,size:o.body.length,body:new Blob([o.body]).stream(),writeHttpMetadata(h){h.set('content-type',o.type)}}}});
const ctx=(url,env,method='GET',headers={})=>({request:new Request('https://warlike-asset-stores.pages.dev'+url,{method,headers}),env,next:async()=>new Response('static',{status:200,headers:{'x-from':'pages'}})});

test('R2 hit: bytes, type, ETag, cache and CORS; miss or no binding: the static Pages file',async()=>{
 const env={STORE_R2:fakeBucket({'assets/free/warlike-originals-2d/a/b.png':{body:'PNGDATA',etag:'e1',type:'image/png'}})};
 let r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/b.png',env));
 assert.equal(r.status,200);assert.equal(await r.text(),'PNGDATA');assert.equal(r.headers.get('content-type'),'image/png');
 assert.equal(r.headers.get('etag'),'"e1"');assert.equal(r.headers.get('access-control-allow-origin'),'*');assert.equal(r.headers.get('x-warlike-source'),'r2');
 r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/b.png',env,'GET',{'if-none-match':'"e1"'}));assert.equal(r.status,304);
 r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/b.png',env,'GET',{'if-match':'"other"'}));assert.equal(r.status,412,'failed If-Match → 412, not 304');
 r=await serveFromR2(ctx('/assets/free/warlike-originals-2d/a/b.png',env,'GET',{'if-match':'"e1"','if-none-match':'"e1"'}));assert.equal(r.status,304,'If-Match passes, If-None-Match matches → 304, not 412 (RFC 9110 §13.2.2)');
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

test('a file leaves Pages only when the R2 receipt attests the same SHA-256',()=>{
 const files=[{rel:'warlike-originals-2d/a/x.png',sha256:'aa'},{rel:'warlike-originals-2d/a/new.png',sha256:'bb'},{rel:'warlike-originals-2d/a/changed.png',sha256:'cc'},
  {rel:'warlike-originals-2d/a/sprites.json',sha256:'dd'},{rel:'kenney/x.png',sha256:'ee'}];
 const receipt=receiptFor(config,'warlike-originals-2d',[{rel:'a/x.png',sha256:'aa'},{rel:'a/changed.png',sha256:'old'},{rel:'a/sprites.json',sha256:'dd'}],'2026-12-07T00:00:00Z');
 assert.deepEqual(prunable(files,config,{'warlike-originals-2d':receipt}).map(f=>f.rel),['warlike-originals-2d/a/x.png'],'new and changed files stay on Pages');
 assert.deepEqual(prunable(files,config,{}),[],'no receipt: nothing is removed');
 assert.deepEqual(prunable(files,config,{'warlike-originals-2d':{...receipt,bucket:'other'}}),[],'receipt of another bucket ignored');
 assert.equal(r2Key('/assets/free/warlike-originals-2d/.r2-receipt.json'),'assets/free/warlike-originals-2d/.r2-receipt.json','the receipt is read from R2');
});

test('R2 conditional requests follow RFC 9110 §13.2.2 order',()=>{
 const H=o=>new Headers(o),etag='"e1"',up=new Date('2026-12-01T10:00:00Z');
 assert.equal(preconditionStatus(H({'if-match':'"x"'}),etag,up),412);
 assert.equal(preconditionStatus(H({'if-match':'"e1"','if-none-match':'"e1"'}),etag,up),304,'If-Match passes, then If-None-Match decides');
 assert.equal(preconditionStatus(H({'if-match':'*','if-none-match':'W/"e1"'}),etag,up),304,'weak comparison for If-None-Match');
 assert.equal(preconditionStatus(H({'if-match':'W/"e1"'}),etag,up),412,'strong comparison for If-Match');
 assert.equal(preconditionStatus(H({'if-unmodified-since':'Sun, 30 Nov 2026 00:00:00 GMT'}),etag,up),412);
 assert.equal(preconditionStatus(H({'if-match':'"e1"','if-unmodified-since':'Sun, 30 Nov 2026 00:00:00 GMT','if-modified-since':'Wed, 02 Dec 2026 00:00:00 GMT'}),etag,up),304,'If-Unmodified-Since ignored with If-Match');
 assert.equal(preconditionStatus(H({'if-modified-since':'Wed, 02 Dec 2026 00:00:00 GMT'}),etag,up),304);
 assert.equal(preconditionStatus(H({'if-none-match':'"zz"','if-modified-since':'Wed, 02 Dec 2026 00:00:00 GMT'}),etag,up),412,'If-Modified-Since ignored with If-None-Match');
});
