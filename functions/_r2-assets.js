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
const tags=(/** @type {string} */v)=>v.split(',').map(t=>t.trim()).filter(Boolean);
const opaque=(/** @type {string} */t)=>t.replace(/^W\//,'');
/**
 * Status of a GET/HEAD whose body R2 withheld, evaluated in RFC 9110 §13.2.2 order:
 * If-Match (strong) → If-Unmodified-Since (only without If-Match) → If-None-Match (weak) → If-Modified-Since (only without If-None-Match).
 * The first failing condition decides: 412 for the first two, 304 for the last two.
 */
export function preconditionStatus(headers,etag,uploaded){
 const h=name=>headers.get(name),time=v=>{const t=Date.parse(v);return Number.isFinite(t)?t:null};
 const modified=uploaded?Math.floor(new Date(uploaded).getTime()/1000)*1000:null;
 if(h('if-match')!==null){const list=tags(h('if-match'));if(!(list.includes('*')||list.some(t=>!t.startsWith('W/')&&t===etag)))return 412}
 else if(h('if-unmodified-since')!==null){const t=time(h('if-unmodified-since'));if(t!==null&&modified!==null&&modified>t)return 412}
 if(h('if-none-match')!==null){const list=tags(h('if-none-match'));if(list.includes('*')||list.some(t=>opaque(t)===opaque(etag)))return 304}
 else if(h('if-modified-since')!==null){const t=time(h('if-modified-since'));if(t!==null&&modified!==null&&modified<=t)return 304}
 return 412;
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
  // R2 returns no body when a condition fails; which one decides the status (RFC 9110 §13.2.2).
  return new Response(null,{status:preconditionStatus(request.headers,object.httpEtag,object.uploaded),headers});
 }
 if(request.method==='HEAD'){headers.set('content-length',String(object.size));return new Response(null,{status:200,headers})}
 return new Response(object.body,{status:200,headers});
}
