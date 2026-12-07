import {inspectModelColors} from './material-preview.js';
const MAX=25*1024*1024,CACHE_BYTES=32*1024*1024;
const cache=new Map();let cacheBytes=0,viewerReady=null;
const abort=()=>new DOMException('Aperçu annulé','AbortError');
export function prepareModelViewer(){
 if(customElements.get('model-viewer'))return Promise.resolve();
 viewerReady??=import('https://cdn.jsdelivr.net/npm/@google/model-viewer@4.1.0/dist/model-viewer.min.js')
  .then(()=>customElements.whenDefined('model-viewer')).catch(error=>{viewerReady=null;throw error});
 return viewerReady;
}
/** Verified bytes are reused by the viewer, not fetched a second time for self-contained GLBs. */
export async function loadPreviewAsset(asset,{signal,onProgress=()=>{},fetcher=fetch,origin=location.origin,maxBytes=MAX}={}){
 const url=new URL(asset.url,origin);
 if(url.origin!==origin||!url.pathname.startsWith('/assets/free/')||!url.pathname.toLowerCase().endsWith('.glb'))throw Error('Source du modèle non autorisée');
 if(signal?.aborted)throw abort();
 const saved=cache.get(url.href);
 if(saved&&saved.blob.size<=maxBytes){cache.delete(url.href);cache.set(url.href,saved);onProgress(saved.blob.size,saved.blob.size);return saved}
 const response=await fetcher(url.href,{credentials:'same-origin',signal});
 if(!response.ok)throw Error('GLB : HTTP '+response.status);
 const total=Number(response.headers.get('content-length')||0);
 if(total>maxBytes){await response.body?.cancel();throw Error('Modèle trop volumineux')}
 const reader=response.body?.getReader(),chunks=[];let loaded=0;
 if(reader){
  try{for(;;){
   const {done,value}=await reader.read();if(done)break;
   if(signal?.aborted){await reader.cancel();throw abort()}
   loaded+=value.byteLength;if(loaded>maxBytes){await reader.cancel();throw Error('Modèle trop volumineux')}
   chunks.push(value);onProgress(loaded,total);
  }}finally{reader.releaseLock()}
 }else{
  const buffer=await response.arrayBuffer();loaded=buffer.byteLength;
  if(loaded>maxBytes)throw Error('Modèle trop volumineux');chunks.push(buffer);onProgress(loaded,total);
 }
 if(signal?.aborted)throw abort();
 const blob=new Blob(chunks,{type:'model/gltf-binary'}),report=inspectModelColors(await blob.arrayBuffer(),asset.name+'.glb');
 if(signal?.aborted)throw abort();
 const result={blob,report,url:url.href};
 if(cache.has(url.href))cacheBytes-=cache.get(url.href).blob.size;
 cache.set(url.href,result);cacheBytes+=blob.size;
 while(cacheBytes>CACHE_BYTES||cache.size>4){const key=cache.keys().next().value;cacheBytes-=cache.get(key).blob.size;cache.delete(key)}
 return result;
}
export function createModelPreviewSession(){
 let controller=null,objectUrl=null;
 const clear=()=>{controller?.abort();controller=null;if(objectUrl)URL.revokeObjectURL(objectUrl);objectUrl=null};
 return {clear,async load(asset,options={}){
  clear();const current=controller=new AbortController();
  const result=await loadPreviewAsset(asset,{...options,signal:current.signal});
  if(current.signal.aborted)throw abort();
  // Relative sidecar textures must still resolve against the original model folder.
  const external=result.report.externalImages.length||result.report.externalBuffers.length;
  const src=external?result.url:(objectUrl=URL.createObjectURL(result.blob));
  return {...result,src};
 }};
}
export const previewDownloadText=(loaded,total)=>'Téléchargement du modèle… '+(total>0?Math.min(100,Math.round(loaded/total*100))+' %':(loaded/1024/1024).toFixed(1)+' Mo');
