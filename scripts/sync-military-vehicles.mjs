// STORE.SYNC.03b: versioned replacement of 14 historical master references.
// The former binary URLs stay intact. The published Store IDs do not change.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {prepare,applyPlan} from './sync-warlike-collections.mjs';
export const REVISION='39995eb714a97cf3de7293f2e8089a43df252078';
export const FAMILY='military-vehicles';
export const LEGACY='./assets/free/warlike-originals/military-vehicles/';
export const VERSIONED=LEGACY+'v2/';
const SOURCE='./assets/free/warlike/military-vehicles/';
const MANIFEST='assets/free/warlike-originals/models.json';
const digest=raw=>createHash('sha256').update(raw).digest('hex');
export function planMigration(engine,store,records,manifest){
 const selected=records.filter(a=>a.url?.startsWith(SOURCE));
 const masters=selected.filter(a=>!a.stateOf&&!a.variantOf&&!/-damaged(?:-light)?$/.test(a.id));
 if(selected.length!==78||masters.length!==26)throw Error('Unexpected source count: '+selected.length+'/'+masters.length);
 const old=manifest.filter(a=>a.id.startsWith('warlike-originals-vehicle-')&&!a.stateOf&&!a.variantOf);
 if(old.length!==14)throw Error('Expected exactly 14 published master IDs');
 const aliases=new Map(old.map(a=>[a.engineId,a.id]));
 if(aliases.size!==14||old.some(a=>!masters.some(m=>m.id===a.engineId)))throw Error('Legacy alias coverage mismatch');
 const mapId=id=>aliases.get(id)||id;
 const current=manifest.filter(a=>a.url?.startsWith(VERSIONED));
 if(current.length){
  if(current.length!==78||selected.some(a=>!current.some(c=>c.id===mapId(a.id)&&c.engineId===a.id)))throw Error('Partial or ambiguous versioned migration');
  return {entries:[],files:[],existing:selected.map(a=>a.id),missingPreviews:[],legacy:[],nextManifest:manifest};
 }
 const legacy=old.map(a=>{
  const v=a.variants?.find(v=>v.level==='lod0'&&v.compression==='none');
  if(!a.url.startsWith(LEGACY)||!v||v.url!==a.url||!v.sha256)throw Error('Unverified legacy reference: '+a.id);
  const bytes=fs.readFileSync(path.join(store,a.url.slice(2)));
  if(digest(bytes)!==v.sha256||bytes.length!==v.bytes)throw Error('Legacy bytes differ: '+a.id);
  return {id:a.id,engineId:a.engineId,url:a.url,sha256:v.sha256,bytes:v.bytes};
 });
 const oldIds=new Set(old.map(a=>a.id)),remaining=manifest.filter(a=>!oldIds.has(a.id));
 const raw=prepare(engine,store,records,remaining,[FAMILY]);
 if(raw.entries.length!==78||raw.existing.length)throw Error('Unexpected previously published military record');
 const walk=v=>{
  if(Array.isArray(v))return v.map(walk);
  if(v&&typeof v==='object')return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,k==='engineId'?x:walk(x)]));
  if(typeof v!=='string')return v;
  if(v.startsWith(LEGACY))return VERSIONED+v.slice(LEGACY.length);
  return mapId(v);
 };
 const entries=raw.entries.map(a=>{
  const original=old.find(x=>x.engineId===a.engineId),entry=walk(a);
  if(original){entry.pack=original.pack;entry.packName=original.packName;entry.genres=original.genres;}
  if(entry.states){
   for(const [state,suffix] of [['damagedLight','-damaged-light'],['damaged','-damaged']]){
    const target=selected.find(x=>x.id===(a.states[state]?.id||a[state]?.id||a.engineId+suffix));
    if(!target||!entry.states[state])throw Error('Missing explicit state '+a.id+'/'+state);
    entry.states[state].id=mapId(target.id);
   }
  }
  return entry;
 });
 const replacements=new Map(entries.filter(a=>oldIds.has(a.id)).map(a=>[a.id,a]));
 if(replacements.size!==14)throw Error('Legacy replacement coverage mismatch');
 const nextManifest=[...manifest.map(a=>replacements.get(a.id)||a),...entries.filter(a=>!oldIds.has(a.id))];
 if(new Set(nextManifest.map(a=>a.id)).size!==nextManifest.length)throw Error('Duplicate Store ID');
 const files=raw.files.map(f=>({...f,target:VERSIONED+f.target.slice(LEGACY.length)}));
 if(raw.files.some(f=>!f.target.startsWith(LEGACY)))throw Error('Unexpected target family');
 return {...raw,entries,files,legacy,nextManifest};
}
async function main(){
 const args=process.argv.slice(2),engineArg=args.shift();
 if(!engineArg||args.some(a=>a!=='--apply')||args.length>1)throw Error('Usage: node scripts/sync-military-vehicles.mjs ENGINE [--apply]');
 const engine=fs.realpathSync(engineArg),store=fs.realpathSync(fileURLToPath(new URL('..',import.meta.url)));
 const git=(...a)=>execFileSync('git',['-C',engine,...a],{encoding:'utf8'}).trim();
 if(git('rev-parse','HEAD')!==REVISION||git('status','--porcelain'))throw Error('Engine checkout must match pinned clean revision');
 const {warlikeRegistryModels3d:records}=await import(pathToFileURL(path.join(engine,'js/assets/warlike-collection-index.js')).href);
 const original=fs.readFileSync(path.join(store,MANIFEST),'utf8'),manifest=JSON.parse(original);
 const plan=planMigration(engine,store,records,manifest);
 if(git('rev-parse','HEAD')!==REVISION||git('status','--porcelain'))throw Error('Engine changed during planning');
 if(args.includes('--apply'))applyPlan(engine,store,plan,manifest,original);
 console.log(JSON.stringify({engineRevision:REVISION,additions:plan.entries.map(a=>a.id),existing:plan.existing,files:plan.files.length,missingPreviews:plan.missingPreviews,legacy:plan.legacy},null,2));
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))main().catch(e=>{console.error(e.message);process.exitCode=1});
