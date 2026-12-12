#!/usr/bin/env node
// STORE.SYNC.01: additive, offline, manifest-driven 3D synchronization.
// The Store remains independent at runtime. Default invocation is read-only.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {pathToFileURL,fileURLToPath} from 'node:url';

const FROM='./assets/free/warlike/', TO='./assets/free/warlike-originals/';
const MANIFEST='assets/free/warlike-originals/models.json';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const isId=x=>typeof x==='string'&&/^[a-z0-9][a-z0-9_.-]*$/i.test(x);
function checkUrl(url){
 if(typeof url!=='string'||!url.startsWith(FROM)||!/^\.\/assets\/free\/warlike\/[a-z0-9_./-]+$/i.test(url)||url.split('/').some(s=>s==='..')||url.includes('//'))throw Error('Unsupported asset path: '+url);
 return url;
}
function mapped(url){return TO+checkUrl(url).slice(FROM.length)}
function local(root,url){return path.join(root,url.slice(2))}
function readSafe(root,url){
 const file=local(root,checkUrl(url)),real=fs.realpathSync(file);
 if(!real.startsWith(fs.realpathSync(root)+path.sep)||!fs.statSync(real).isFile())throw Error('File escapes source checkout: '+url);
 return fs.readFileSync(real);
}
function glbInfo(raw,url){
 if(raw.length<20||raw.toString('ascii',0,4)!=='glTF'||raw.readUInt32LE(4)!==2||raw.readUInt32LE(8)!==raw.length||raw.readUInt32LE(16)!==0x4e4f534a||20+raw.readUInt32LE(12)>raw.length)throw Error('Invalid GLB: '+url);
 const doc=JSON.parse(raw.toString('utf8',20,20+raw.readUInt32LE(12)).trim());
 if(doc.asset?.version!=='2.0'||!doc.meshes?.length)throw Error('GLB has no mesh: '+url);
 if([...(doc.buffers||[]),...(doc.images||[])].some(x=>x.uri&&!x.uri.startsWith('data:')))throw Error('External GLB dependency: '+url);
 return (doc.animations||[]).map(x=>x.name).filter(x=>typeof x==='string');
}
// Preserve published IDs. These two explicit historical naming conventions predate engineId.
function legacyId(id){
 if(id.startsWith('warlike-original-'))return id.replace('warlike-original-','warlike-originals-');
 if(id.startsWith('warlike-character-'))return id.replace('warlike-character-','warlike-originals-character-');
 return null;
}
export function inventory(records,manifest,families=[]){
 if(!Array.isArray(records)||!Array.isArray(manifest))throw Error('Expected registry and manifest arrays');
 const existing=new Map(),aliases=new Map(),source=new Map();
 for(const a of manifest){
  if(!isId(a.id)||existing.has(a.id))throw Error('Invalid or duplicate Store ID: '+a.id);
  existing.set(a.id,a);
  if(a.engineId){if(!isId(a.engineId)||aliases.has(a.engineId))throw Error('Ambiguous engineId: '+a.engineId);aliases.set(a.engineId,a.id)}
 }
 for(const a of records){
  if(!isId(a.id)||source.has(a.id)||a.shape!=='glb')throw Error('Invalid or duplicate Engine model: '+a.id);
  checkUrl(a.url);source.set(a.id,a);
 }
 const idMap=new Map();
 for(const a of records){
  const matches=[existing.has(a.id)?a.id:null,aliases.get(a.id),existing.has(legacyId(a.id))?legacyId(a.id):null].filter(Boolean);
  if(new Set(matches).size>1)throw Error('Conflicting identity: '+a.id);
  idMap.set(a.id,matches[0]||a.id);
 }
 if(new Set(idMap.values()).size!==idMap.size)throw Error('Two Engine records resolve to the same Store ID');
 const known=new Set(records.map(a=>a.url.slice(FROM.length).split('/')[0]));
 for(const f of families)if(!known.has(f))throw Error('Unknown family: '+f);
 const selected=records.filter(a=>!families.length||families.includes(a.url.slice(FROM.length).split('/')[0]));
 return {idMap,existing:selected.filter(a=>existing.has(idMap.get(a.id))),missing:selected.filter(a=>!existing.has(idMap.get(a.id)))};
}
export function prepare(engine,store,records,manifest,families=[]){
 const inv=inventory(records,manifest,families),files=new Map(),missingPreviews=[],entries=[];
 const get=(url,declared={})=>{
  const target=mapped(url);
  let item=files.get(target);
  if(!item){
   const raw=readSafe(engine,url);
   item={source:url,target,bytes:raw.length,sha256:sha(raw),...(url.endsWith('.glb')?{clips:glbInfo(raw,url)}:{})};
   files.set(target,item);
  }
  if(declared.sha256!==undefined&&declared.sha256!==item.sha256)throw Error('SHA-256 mismatch: '+url);
  if(declared.bytes!==undefined&&declared.bytes!==item.bytes)throw Error('Byte length mismatch: '+url);
  return item;
 };
 const preview=url=>{
  const target=mapped(url);
  if(fs.existsSync(local(engine,url)))return get(url).target;
  const dir=url.slice(0,url.lastIndexOf('/')+1),name=url.slice(dir.length);
  const atlas=JSON.parse(readSafe(engine,dir+'atlas.json'));
  const rect=atlas.items?.[name];
  if(!Array.isArray(rect)||rect.length!==5||!rect.every(Number.isSafeInteger)||rect[0]<0||rect[1]<0||rect[2]<0||rect[3]<=0||rect[4]<=0)throw Error('Missing/invalid atlas thumbnail: '+url);
  const sheet=atlas.sheets?.[rect[0]];
  if(typeof sheet!=='string'||!/^[a-z0-9_.-]+\.webp$/i.test(sheet))throw Error('Invalid atlas sheet: '+url);
  const source=dir+sheet,raw=readSafe(engine,source);
  const out=target.replace(/\.[^.]+$/,'.png');
  const item={source,target:out,sourceSha:sha(raw),crop:rect.slice(1)};
  const old=files.get(out);
  if(old&&JSON.stringify(old)!==JSON.stringify(item))throw Error('Conflicting thumbnail: '+out);
  files.set(out,item);return out;
 };
 const rewrite=(v,key='',parent={})=>{
  if(Array.isArray(v))return v.map(x=>rewrite(x,key));
  if(v&&typeof v==='object')return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,rewrite(x,k,v)]));
  if(typeof v!=='string')return v;
  if(v.startsWith('./assets/'))return key==='thumbnailUrl'?preview(v):get(v,key==='url'?parent:{}).target;
  if(['variantOf','stateOf','assetId','model3dId'].includes(key)&&inv.idMap.has(v))return inv.idMap.get(v);
  return v;
 };
 for(const a of inv.missing){
  if(a.license!=='CC0-1.0'||!a.name)throw Error('Unapproved license or name: '+a.id);
  const parentId=a.stateOf||a.variantOf;
  if(parentId&&!inv.idMap.has(parentId))throw Error('Missing parent: '+a.id);
  const copy=structuredClone(a);
  // Expanded damaged-light records can inherit a master thumbnail; never advertise it as the actual damaged model.
  if(a.assetState==='damagedLight'&&a.thumbnailUrl===records.find(x=>x.id===parentId)?.thumbnailUrl)delete copy.thumbnailUrl;
  const primary=get(a.url,a);
  const entry=rewrite(copy);
  entry.id=inv.idMap.get(a.id);entry.engineId=a.id;entry.original=true;
  entry.bytes=primary.bytes;entry.sha256=primary.sha256;entry.animationClips=primary.clips;
  if(parentId){entry.stateOf=inv.idMap.get(parentId);entry.assetState=a.assetState||'damaged'}
  if(!entry.thumbnailUrl)missingPreviews.push(a.id);
  // Match scripts/build-model-variants.mjs exactly, including LOD0 on damage records.
  const describe=(url,level,compression,triangles,declared={})=>{
   const f=get(url,declared);
   return {level,compression,url:f.target,bytes:f.bytes,sha256:f.sha256,contentType:'model/gltf-binary',...(triangles?{triangles}:{})};
  };
  entry.variants=[describe(a.url,'lod0','none',a.triangles,a)];
  (a.lods||[]).forEach((l,i)=>{if(l?.url)entry.variants.push(describe(l.url,'lod'+(i+1),'none',l.triangles,l))});
  const levels=['lod0','lod1','lod2'],compressions=['none','draco','meshopt','ktx2','draco+ktx2','meshopt+ktx2'];
  for(const e of a.encodings||[])if(e?.url&&compressions.includes(e.compression))entry.variants.push(describe(e.url,levels.includes(e.level)?e.level:'lod0',e.compression,e.triangles,e));
  entries.push(entry);
 }
 return {entries,files:[...files.values()].sort((a,b)=>a.target.localeCompare(b.target)),existing:inv.existing.map(a=>a.id),missingPreviews};
}
function writeNew(root,item,raw,created){
 const dest=local(root,item.target);
 fs.mkdirSync(path.dirname(dest),{recursive:true});
 if(!fs.realpathSync(path.dirname(dest)).startsWith(fs.realpathSync(root)+path.sep))throw Error('Destination escapes Store: '+item.target);
 if(fs.existsSync(dest)){
  if(fs.lstatSync(dest).isSymbolicLink()||sha(fs.readFileSync(dest))!==sha(raw))throw Error('Refusing to overwrite: '+item.target);
  return;
 }
 fs.writeFileSync(dest,raw,{flag:'wx'});created.push(dest);
}
function materialize(engine,item){
 const raw=readSafe(engine,item.source);
 if(sha(raw)!==(item.crop?item.sourceSha:item.sha256))throw Error('Source changed during sync: '+item.source);
 if(!item.crop)return raw;
 // Pillow is also used by the existing collection importer.
 return execFileSync('python3',['-c',
 'import sys,io\nfrom PIL import Image\nim=Image.open(io.BytesIO(sys.stdin.buffer.read()))\nx,y,w,h=map(int,sys.argv[1:]);assert x+w<=im.width and y+h<=im.height\nout=io.BytesIO();im.crop((x,y,x+w,y+h)).save(out,format="PNG");sys.stdout.buffer.write(out.getvalue())',
 ...item.crop.map(String)],{input:raw,maxBuffer:16*1024*1024});
}
export function applyPlan(engine,store,plan,manifest,originalText){
 const manifestPath=path.join(store,MANIFEST),created=[],temp=manifestPath+'.sync-'+process.pid;
 if(fs.readFileSync(manifestPath,'utf8')!==originalText)throw Error('Store manifest changed; rerun plan');
 if(!plan.entries.length)return;
 let tempCreated=false;
 try{
  for(const item of plan.files)writeNew(store,item,materialize(engine,item),created);
  if(fs.readFileSync(manifestPath,'utf8')!==originalText)throw Error('Store manifest changed during sync');
  fs.writeFileSync(temp,JSON.stringify(plan.nextManifest??[...manifest,...plan.entries],null,2)+'\n',{flag:'wx'});tempCreated=true;
  fs.renameSync(temp,manifestPath);tempCreated=false;
 }catch(error){
  if(tempCreated)fs.rmSync(temp,{force:true});
  for(const f of created.reverse())fs.rmSync(f,{force:true});
  throw error;
 }
}
async function main(){
 const args=process.argv.slice(2),engineArg=args.shift();
 if(!engineArg||engineArg.startsWith('--'))throw Error('Usage: node scripts/sync-warlike-collections.mjs ENGINE [--family FOLDER ...] [--apply]');
 const families=[];let apply=false;
 while(args.length){const a=args.shift();if(a==='--family'&&args.length)families.push(args.shift());else if(a==='--apply')apply=true;else throw Error('Unknown argument: '+a)}
 if(apply&&!families.length)throw Error('--apply requires an explicit --family selection');
 const engine=fs.realpathSync(engineArg),store=fs.realpathSync(fileURLToPath(new URL('..',import.meta.url)));
 const git=(...a)=>execFileSync('git',['-C',engine,...a],{encoding:'utf8'}).trim();
 const revision=git('rev-parse','HEAD');
 if(git('status','--porcelain'))throw Error('Engine checkout must be clean');
 const {warlikeRegistryModels3d:records}=await import(pathToFileURL(path.join(engine,'js/assets/warlike-collection-index.js')).href);
 const original=fs.readFileSync(path.join(store,MANIFEST),'utf8'),manifest=JSON.parse(original);
 const plan=prepare(engine,store,records,manifest,families);
 if(git('rev-parse','HEAD')!==revision||git('status','--porcelain'))throw Error('Engine changed during planning');
 if(apply)applyPlan(engine,store,plan,manifest,original);
 console.log(JSON.stringify({mode:apply?'applied':'plan',engineRevision:revision,families,existing:plan.existing,additions:plan.entries.map(a=>a.id),files:plan.files.length,missingPreviews:plan.missingPreviews},null,2));
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))main().catch(e=>{console.error(e.message);process.exitCode=1});
