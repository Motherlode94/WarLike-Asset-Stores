// Serves the R2-hosted part of /assets/free/ at the same URLs as before (historic references keep working).
// Order: catalogue files and anything missing in R2 fall through to the static Pages file (context.next()).
const KEEP=new Set(['sprites.json','collection.json','index.json','models.json','ui.json','textures.json','preview.png','LICENSE.txt','README.md']);
// .r2-receipt.json is not in KEEP: it only exists in R2 (written by the sync workflow).
const TYPES={png:'image/png',json:'application/json; charset=utf-8',glb:'model/gltf-binary',webp:'image/webp',jpg:'image/jpeg',jpeg:'image/jpeg',ogg:'audio/ogg',wav:'audio/wav',zip:'application/zip',svg:'image/svg+xml'};
export function r2Key(pathname){
 let p;try{p=decodeURIComponent(pathname)}catch{return null}
 if(!p.startsWith('/assets/free/')||p.includes('..')||p.includes('\\')||p.endsWith('/'))return null;
 const key=p.slice(1);return KEEP.has(key.split('/').at(-1))?null:key;
}
export async function serveFromR2({request,env,next},binding='STORE_R2'){
 const bucket=env?.[binding];if(!bucket||!['GET','HEAD'].includes(request.method))return next();
 const key=r2Key(new URL(request.url).pathname);if(!key)return next();
 const object=await bucket.get(key,{onlyIf:request.headers});
 if(object===null)return next();
 const headers=new Headers();
 if(typeof object.writeHttpMetadata==='function')object.writeHttpMetadata(headers);
 const ext=key.split('.').at(-1).toLowerCase();if(!headers.get('content-type'))headers.set('content-type',TYPES[ext]||'application/octet-stream');
 headers.set('etag',object.httpEtag);headers.set('cache-control','public, max-age=86400, stale-while-revalidate=604800');
 headers.set('access-control-allow-origin','*');headers.set('x-content-type-options','nosniff');headers.set('x-warlike-source','r2');
 if(!('body' in object)||object.body==null){
  // R2 returns no body when a condition fails: If-Match / If-Unmodified-Since → 412, If-None-Match / If-Modified-Since → 304.
  const h=request.headers,failedPrecondition=h.has('if-match')||(h.has('if-unmodified-since')&&!h.has('if-none-match')&&!h.has('if-modified-since'));
  return new Response(null,{status:failedPrecondition?412:304,headers});
 }
 if(request.method==='HEAD'){headers.set('content-length',String(object.size));return new Response(null,{status:200,headers})}
 return new Response(object.body,{status:200,headers});
}
