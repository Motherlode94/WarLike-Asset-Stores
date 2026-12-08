// Serves the R2-hosted part of /assets/free/ at the same URLs as before (historic references keep working).
// Order: catalogue files and anything missing in R2 fall through to the static Pages file (context.next()).
const KEEP=new Set(['sprites.json','collection.json','index.json','models.json','ui.json','textures.json','preview.png','LICENSE.txt','README.md']);
// .r2-receipt.json is not in KEEP: it only exists in R2 (written by the sync workflow).
const TYPES={png:'image/png',json:'application/json; charset=utf-8',glb:'model/gltf-binary',gltf:'model/gltf+json',bin:'application/octet-stream',ktx2:'image/ktx2',basis:'application/octet-stream',webp:'image/webp',avif:'image/avif',jpg:'image/jpeg',jpeg:'image/jpeg',
 ogg:'audio/ogg',mp3:'audio/mpeg',wav:'audio/wav',zip:'application/zip',svg:'image/svg+xml',txt:'text/plain; charset=utf-8',md:'text/markdown; charset=utf-8',wasm:'application/wasm'};
export const contentTypeFor=key=>TYPES[String(key).split('.').at(-1).toLowerCase()]||'application/octet-stream';
// Cross-origin readers (WarLike Engine, WarLike Library) may read these response headers and send these request headers.
export const CORS={'access-control-allow-origin':'*','access-control-expose-headers':'ETag, Content-Length, Content-Range, Accept-Ranges, Last-Modified, X-WarLike-Source','timing-allow-origin':'*','cross-origin-resource-policy':'cross-origin'};
const PREFLIGHT={...CORS,'access-control-allow-methods':'GET, HEAD, OPTIONS','access-control-allow-headers':'Range, If-Range, If-None-Match, If-Modified-Since, If-Match, If-Unmodified-Since','access-control-max-age':'86400'};
export const preflight=()=>new Response(null,{status:204,headers:PREFLIGHT});
// A URL that names its content (?v=<sha256 of the file>, given by the catalogue) never changes: it can be cached for a year.
export const cacheControlFor=url=>/^[0-9a-f]{16,64}$/.test(new URL(url).searchParams.get('v')||'')?'public, max-age=31536000, immutable':'public, max-age=86400, stale-while-revalidate=604800';
/**
 * One byte range of a file of `size` bytes (RFC 9110 §14.1.2): {offset, length}, 'unsatisfiable', or null when the
 * header is absent, is not in bytes, or asks for several ranges (then the whole file is sent, as the RFC allows).
 */
export function parseRange(header,size){
 if(!header)return null;const m=/^bytes=(\d*)-(\d*)$/.exec(String(header).trim());if(!m||(m[1]===''&&m[2]===''))return null;
 if(m[1]===''){const n=Number(m[2]);if(n===0)return 'unsatisfiable';const length=Math.min(n,size);return {offset:size-length,length}}
 const start=Number(m[1]),end=m[2]===''?size-1:Math.min(Number(m[2]),size-1);if(start>=size||start>end)return 'unsatisfiable';return {offset:start,length:end-start+1}}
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
 const bucket=env?.[binding];if(request.method==='OPTIONS'&&bucket&&r2Key(new URL(request.url).pathname))return preflight();
 if(!bucket||!['GET','HEAD'].includes(request.method))return next();
 const key=r2Key(new URL(request.url).pathname);if(!key)return next();
 // Range (R2.06): one byte range, honoured only when If-Range is absent or names the current entity (RFC 9110 §13.1.5).
 let range=null;const asked=request.headers.get('range');
 if(asked&&request.method==='GET'&&typeof bucket.head==='function'){const meta=await bucket.head(key);if(meta===null)return next();
  const ifRange=request.headers.get('if-range');if(ifRange===null||ifRange===meta.httpEtag){range=parseRange(asked,meta.size);
   if(range==='unsatisfiable')return new Response(null,{status:416,headers:{...CORS,'content-range':'bytes */'+meta.size,'accept-ranges':'bytes','x-warlike-source':'r2'}})}}
 const object=await bucket.get(key,{onlyIf:request.headers,...(range?{range}:{})});
 if(object===null)return next();
 const headers=new Headers();
 if(typeof object.writeHttpMetadata==='function')object.writeHttpMetadata(headers);
 if(!headers.get('content-type'))headers.set('content-type',contentTypeFor(key));
 headers.set('etag',object.httpEtag);headers.set('cache-control',cacheControlFor(request.url));headers.set('accept-ranges','bytes');
 if(object.uploaded)headers.set('last-modified',new Date(object.uploaded).toUTCString());
 for(const [k,v] of Object.entries(CORS))headers.set(k,v);headers.set('x-content-type-options','nosniff');headers.set('x-warlike-source','r2');
 if(!('body' in object)||object.body==null){
  // R2 returns no body when a condition fails; which one decides the status (RFC 9110 §13.2.2).
  return new Response(null,{status:preconditionStatus(request.headers,object.httpEtag,object.uploaded),headers});
 }
 if(request.method==='HEAD'){headers.set('content-length',String(object.size));return new Response(null,{status:200,headers})}
 if(range){headers.set('content-range','bytes '+range.offset+'-'+(range.offset+range.length-1)+'/'+object.size);headers.set('content-length',String(range.length));return new Response(object.body,{status:206,headers})}
 headers.set('content-length',String(object.size));return new Response(object.body,{status:200,headers});
}

/** A new/changed asset kept by this deployment must never be shadowed by stale R2 bytes. */
export function serveStoreAsset(context,keptKeys){
 const key=r2Key(new URL(context.request.url).pathname);
 if(key&&keptKeys.has(key)&&['GET','HEAD'].includes(context.request.method))return context.next();
 return serveFromR2(context);
}
