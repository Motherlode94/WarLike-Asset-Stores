import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {isOffloaded,routesFor,offloadEnabled,prunable,receiptFor,assertPagesFileBudget} from '../scripts/r2-plan.mjs';
import {createHash} from 'node:crypto';
import {toStoreAsset,storeVariants} from '../catalog-bundled.js';
import {variantsFor} from '../scripts/build-model-variants.mjs';
import {r2Key,serveFromR2,serveStoreAsset,preconditionStatus,parseRange,contentTypeFor,cacheControlFor,CORS} from '../functions/_r2-assets.js';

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

// R2.06 / R2.07 / R2.08 — store-side HTTP contract. These run against a stand-in bucket: they check the Function's
// logic, not Cloudflare itself. The live check is scripts/check-r2-http.mjs, to be run against the deployed site.
const rangeBucket=objects=>({
 async head(key){const o=objects[key];return o?{httpEtag:'"'+o.etag+'"',size:o.body.length,uploaded:o.uploaded}:null},
 async get(key,{range}={}){const o=objects[key];if(!o)return null;const body=range?o.body.slice(range.offset,range.offset+range.length):o.body;
  return {httpEtag:'"'+o.etag+'"',size:o.body.length,uploaded:o.uploaded,body:new Blob([body]).stream(),writeHttpMetadata(){}}}});
const GLB='assets/free/warlike-originals/military/hexa-rifleman.glb',glbEnv=()=>({STORE_R2:rangeBucket({[GLB]:{body:'0123456789ABCDEF',etag:'g1',uploaded:new Date('2026-12-01T10:00:00Z')}})});

test('byte ranges are parsed as RFC 9110 §14.1.2 asks',()=>{
 assert.deepEqual(parseRange('bytes=0-3',16),{offset:0,length:4});assert.deepEqual(parseRange('bytes=4-',16),{offset:4,length:12});
 assert.deepEqual(parseRange('bytes=-5',16),{offset:11,length:5});assert.deepEqual(parseRange('bytes=10-99',16),{offset:10,length:6},'the end is clamped to the file');
 assert.deepEqual(parseRange('bytes=-99',16),{offset:0,length:16});
 assert.equal(parseRange('bytes=16-',16),'unsatisfiable');assert.equal(parseRange('bytes=5-2',16),'unsatisfiable');assert.equal(parseRange('bytes=-0',16),'unsatisfiable');
 assert.equal(parseRange(null,16),null);assert.equal(parseRange('items=0-3',16),null);assert.equal(parseRange('bytes=0-1,4-5',16),null,'several ranges: the whole file is sent');assert.equal(parseRange('bytes=-',16),null);
});

test('Range requests: 206 with Content-Range, 416 past the end, If-Range guards a changed file',async()=>{
 let r=await serveFromR2(ctx('/'+GLB,glbEnv(),'GET',{range:'bytes=4-7'}));
 assert.equal(r.status,206);assert.equal(await r.text(),'4567');assert.equal(r.headers.get('content-range'),'bytes 4-7/16');assert.equal(r.headers.get('content-length'),'4');
 assert.equal(r.headers.get('accept-ranges'),'bytes');assert.equal(r.headers.get('etag'),'"g1"');assert.equal(r.headers.get('content-type'),'model/gltf-binary');
 r=await serveFromR2(ctx('/'+GLB,glbEnv(),'GET',{range:'bytes=-4'}));assert.equal(r.status,206);assert.equal(await r.text(),'CDEF');assert.equal(r.headers.get('content-range'),'bytes 12-15/16');
 r=await serveFromR2(ctx('/'+GLB,glbEnv(),'GET',{range:'bytes=40-'}));assert.equal(r.status,416);assert.equal(r.headers.get('content-range'),'bytes */16');assert.equal(r.headers.get('access-control-allow-origin'),'*');
 r=await serveFromR2(ctx('/'+GLB,glbEnv(),'GET',{range:'bytes=0-3','if-range':'"g1"'}));assert.equal(r.status,206);
 r=await serveFromR2(ctx('/'+GLB,glbEnv(),'GET',{range:'bytes=0-3','if-range':'"old"'}));assert.equal(r.status,200,'the file changed: the whole new file, not a slice of it');assert.equal(await r.text(),'0123456789ABCDEF');
 r=await serveFromR2(ctx('/'+GLB,glbEnv(),'GET',{range:'bytes=0-1,4-5'}));assert.equal(r.status,200);
 r=await serveFromR2(ctx('/'+GLB,glbEnv(),'HEAD',{range:'bytes=0-3'}));assert.equal(r.status,200);assert.equal(r.headers.get('content-length'),'16');assert.equal(r.headers.get('accept-ranges'),'bytes');
 r=await serveFromR2(ctx('/assets/free/warlike-originals/military/absent.glb',glbEnv(),'GET',{range:'bytes=0-3'}));assert.equal(r.headers.get('x-from'),'pages','a ranged miss falls back to Pages');
});

test('full responses carry length, validators, cache and the CORS headers a cross-origin loader needs',async()=>{
 let r=await serveFromR2(ctx('/'+GLB,glbEnv()));
 assert.equal(r.status,200);assert.equal(r.headers.get('content-length'),'16');assert.equal(r.headers.get('last-modified'),'Tue, 01 Dec 2026 10:00:00 GMT');
 assert.equal(r.headers.get('cache-control'),'public, max-age=86400, stale-while-revalidate=604800');
 for(const [k,v] of Object.entries(CORS))assert.equal(r.headers.get(k),v,k);
 for(const h of ['ETag','Content-Length','Content-Range','Accept-Ranges'])assert.ok(CORS['access-control-expose-headers'].includes(h),h+' is readable cross-origin');
 r=await serveFromR2(ctx('/'+GLB+'?v='+'a'.repeat(64),glbEnv()));assert.equal(r.headers.get('cache-control'),'public, max-age=31536000, immutable','a URL that names its content is cached for a year');
 assert.equal(cacheControlFor('https://x/'+GLB+'?v=latest'),'public, max-age=86400, stale-while-revalidate=604800');
 r=await serveFromR2(ctx('/'+GLB,glbEnv(),'OPTIONS',{origin:'https://warlike-engine.pages.dev','access-control-request-headers':'range'}));
 assert.equal(r.status,204);assert.match(r.headers.get('access-control-allow-headers'),/Range/);assert.match(r.headers.get('access-control-allow-methods'),/GET, HEAD, OPTIONS/);assert.equal(r.headers.get('access-control-allow-origin'),'*');
 r=await serveFromR2(ctx('/'+GLB,glbEnv(),'POST'));assert.equal(r.headers.get('x-from'),'pages','writes never reach R2');
});

test('content types cover models, compressed textures and audio',()=>{
 for(const [f,t] of [['a.glb','model/gltf-binary'],['a.gltf','model/gltf+json'],['a.ktx2','image/ktx2'],['a.bin','application/octet-stream'],['a.WEBP','image/webp'],['a.avif','image/avif'],['a.mp3','audio/mpeg'],['a.wasm','application/wasm'],['a.unknown','application/octet-stream']])assert.equal(contentTypeFor(f),t,f);
});

test('static Pages files get the same CORS headers as R2 files',async()=>{
 const h=await readFile(new URL('../_headers',import.meta.url),'utf8'),block=h.slice(h.indexOf('/assets/free/*\n'));
 assert.match(block,/Access-Control-Allow-Origin: \*/);assert.match(block,/Access-Control-Expose-Headers: .*Content-Range.*Accept-Ranges/);
 // Pages joins the values of rules that match the same path, so no Cache-Control is set here: static files keep the
 // Pages default (revalidated by ETag on every use), and only R2 responses carry a lifetime.
 assert.doesNotMatch(block.split('\n/')[0],/Cache-Control/);
 const fn=await readFile(new URL('../functions/assets/free/[[path]].js',import.meta.url),'utf8');for(const m of ['onRequestGet','onRequestHead','onRequestOptions'])assert.match(fn,new RegExp(m));
});

test('every WarLike Originals model declares its variants with the exact size, hash and type of the file',async()=>{
 const models=JSON.parse(await readFile(new URL('../assets/free/warlike-originals/models.json',import.meta.url),'utf8')),glb=models.filter(m=>/\.glb$/.test(m.url||''));
 assert.ok(glb.length>=332);
 for(const m of glb){assert.deepEqual(m.variants,variantsFor(m),m.id+' — relancer node scripts/build-model-variants.mjs');
  const [first]=m.variants;assert.equal(first.level,'lod0');assert.equal(first.compression,'none');assert.equal(first.url,m.url);if(m.bytes!=null)assert.equal(first.bytes,m.bytes,m.id);assert.equal(first.contentType,'model/gltf-binary');
  assert.equal(new Set(m.variants.map(v=>v.level+'/'+v.compression)).size,m.variants.length,m.id+' : one file per level and encoding');
  assert.deepEqual(toStoreAsset(m,'WarLike Originals').variants.map(v=>v.sha256),m.variants.map(v=>v.sha256),m.id)}
 const m=glb.find(m=>m.id==='warlike-originals-military-fluvia-rifleman'),data=await readFile(new URL('../'+m.url.slice(2),import.meta.url));
 assert.equal(createHash('sha256').update(data).digest('hex'),m.variants[0].sha256);
 assert.deepEqual(storeVariants([{level:'lod9',compression:'none',url:m.url,bytes:1,sha256:'a'.repeat(64)},{level:'lod1',compression:'zip',url:m.url,bytes:1,sha256:'a'.repeat(64)},{level:'lod1',compression:'none',url:'https://evil.example/x.glb',bytes:1,sha256:'a'.repeat(64)},{level:'lod1',compression:'meshopt',url:m.url,bytes:10,sha256:'b'.repeat(64),triangles:900}]).map(v=>v.level+'/'+v.compression),['lod1/meshopt'],'malformed or foreign variants are dropped');
 assert.equal(toStoreAsset({id:'x',name:'x',url:m.url},'Kenney').variants,undefined);
});

test('the live HTTP check exists and only reports what it really requested',async()=>{
 const s=await readFile(new URL('../scripts/check-r2-http.mjs',import.meta.url),'utf8');
 for(const w of ['if-none-match','bytes=0-11','416','OPTIONS','sha256','process.exit(report.failures.length?1:0)'])assert.ok(s.includes(w),w);
});

test('the configured file limit stays under the Cloudflare Pages ceiling of the Free plan',()=>{
 // Cloudflare Pages refuses a deployment above 20,000 files on the Free plan (developers.cloudflare.com/pages/platform/limits).
 // The margin is what protects a deployment from a miscount; it must not reach zero.
 assert.ok(config.maxPagesFiles<=19960,'limit '+config.maxPagesFiles);assert.ok(20000-config.maxPagesFiles>=40,'at least 40 files of margin under the 20,000 ceiling');
});

test('the actual Pages budget permits the limit and rejects even one extra deployed file',()=>{
 assert.equal(assertPagesFileBudget(config.maxPagesFiles,config),config.maxPagesFiles);
 assert.throws(()=>assertPagesFileBudget(config.maxPagesFiles+1,config),/Too many files/);
 assert.throws(()=>assertPagesFileBudget(1,{maxPagesFiles:20000}),/Invalid Pages file budget/);
 assert.throws(()=>assertPagesFileBudget(NaN,config),/Invalid Pages file budget/);
});

test('new or changed local files take precedence over stale R2 objects in GET and HEAD',async()=>{
 const key='assets/free/warlike-originals-2d/a/b.png';
 const env={STORE_R2:fakeBucket({[key]:{body:'STALE',etag:'old',type:'image/png'}})};
 const local=new Set([key]);
 for(const method of ['GET','HEAD']){const r=await serveStoreAsset(ctx('/'+key+'?v=latest',env,method),local);assert.equal(r.headers.get('x-from'),'pages');}
 const r=await serveStoreAsset(ctx('/'+key,env),new Set());assert.equal(r.headers.get('x-warlike-source'),'r2');assert.equal(await r.text(),'STALE');
});
