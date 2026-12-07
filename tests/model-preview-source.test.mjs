import test from 'node:test';
import assert from 'node:assert/strict';
import {loadPreviewAsset,createModelPreviewSession} from '../model-preview-source.js';
import {glb} from './fixture.mjs';
const origin='https://store.example',asset=name=>({name,url:origin+'/assets/free/kenney/'+name+'.glb'});
test('a self-contained preview uses the verified blob and a bounded session cache',async()=>{
 let reads=0;const progress=[],session=createModelPreviewSession();
 const options={origin,fetcher:async()=>{reads++;return new Response(glb())},onProgress:(loaded,total)=>progress.push([loaded,total])};
 const first=await session.load(asset('cache'),options);assert.match(first.src,/^blob:/);
 assert.deepEqual(await(await fetch(first.src)).arrayBuffer(),glb());
 const second=await session.load(asset('cache'),options);assert.equal(reads,1);assert.match(second.src,/^blob:/);assert.ok(progress.length);
 await assert.rejects(fetch(first.src),'old object URL is released when replaced');
 session.clear();await assert.rejects(fetch(second.src),'object URL is released on close');
});
test('relative texture paths retain the original GLB base URL',async()=>{
 const session=createModelPreviewSession(),item=asset('external');
 const source=await session.load(item,{origin,fetcher:async()=>new Response(glb(true))});
 assert.equal(source.src,item.url);assert.equal(source.report.externalImages.length,1);session.clear();
});
test('closing a preview aborts its in-flight request',async()=>{
 const session=createModelPreviewSession();let observed;
 const result=session.load(asset('abort'),{origin,fetcher:(_url,{signal})=>new Promise((resolve,reject)=>{
  observed=signal;signal.addEventListener('abort',()=>reject(new DOMException('cancelled','AbortError')));
 })});
 session.clear();assert.equal(observed.aborted,true);await assert.rejects(result,{name:'AbortError'});
});
test('streaming enforces the byte limit even without Content-Length and cancels the reader',async()=>{
 let cancelled=false;const stream=new ReadableStream({start(controller){controller.enqueue(new Uint8Array(48))},cancel(){cancelled=true}});
 await assert.rejects(loadPreviewAsset(asset('oversized'),{origin,maxBytes:32,fetcher:async()=>new Response(stream)}),/volumineux/);
 assert.equal(cancelled,true);
});
test('HTTP failures, wrong origins and invalid GLB headers stay explicit',async()=>{
 await assert.rejects(loadPreviewAsset(asset('missing'),{origin,fetcher:async()=>new Response(null,{status:404})}),/HTTP 404/);
 await assert.rejects(loadPreviewAsset({name:'remote',url:'https://remote.example/assets/free/x.glb'},{origin}),/non autorisée/);
 await assert.rejects(loadPreviewAsset(asset('invalid'),{origin,fetcher:async()=>new Response(new Uint8Array(24))}),/GLB/);
});
