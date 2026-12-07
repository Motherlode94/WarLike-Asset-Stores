// After scripts/build-store.mjs: removes from dist/ only the files whose R2 copy is attested by the sync receipt,
// writes dist/_routes.json and refuses a deploy above the Cloudflare Pages file limit.
import {readdir,rm,writeFile,readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {readR2Config,offloadEnabled,routesFor,prunable,isOffloaded} from './r2-plan.mjs';
const root=path.resolve(import.meta.dirname,'..'),dist=path.join(root,'dist'),free=path.join(dist,'assets/free');
const config=await readR2Config(root),enabled=offloadEnabled(config);
async function walk(dir,base=''){const out=[];for(const e of await readdir(dir,{withFileTypes:true})){const rel=base?base+'/'+e.name:e.name;if(e.isDirectory())out.push(...await walk(path.join(dir,e.name),rel));else out.push(rel)}return out}
let removed=0,kept=0;
if(enabled){
 const receipts={};
 for(const folder of config.folders){
  const url=config.receiptOrigin+'/assets/free/'+folder+'/'+config.receipt;
  try{const r=await fetch(url,{headers:{'cache-control':'no-cache'}});if(r.ok)receipts[folder]=await r.json();else console.warn('R2 receipt unavailable ('+r.status+'): '+url)}
  catch(e){console.warn('R2 receipt unreachable: '+url+' ('+e.message+')')}
 }
 const files=[];
 for(const rel of await walk(free))if(isOffloaded(rel,config))files.push({rel,sha256:createHash('sha256').update(await readFile(path.join(free,rel))).digest('hex')});
 const go=prunable(files,config,receipts);
 for(const {rel} of go){await rm(path.join(free,rel));removed++}
 kept=files.length-go.length;
}
await writeFile(path.join(dist,'_routes.json'),JSON.stringify(routesFor(config,enabled),null,1)+'\n');
const total=(await walk(dist)).length;
console.log('R2 offload '+(enabled?'ON':'off')+': '+removed+' files served from R2 ('+config.bucket+')'+(kept?', '+kept+' kept on Pages (not attested by the R2 receipt yet)':'')+', '+total+' files on Pages (limit '+config.maxPagesFiles+').');
if(total>config.maxPagesFiles){console.error('Too many files for Cloudflare Pages ('+total+'). Enable the R2 offload, run the R2 sync, or add a folder to "folders".');process.exit(1)}
