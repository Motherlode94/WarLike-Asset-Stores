// After scripts/build-store.mjs: moves R2-served files out of dist/, writes dist/_routes.json and refuses a deploy
// above the Cloudflare Pages file limit (instead of a failed or partial deployment).
import {readdir,rm,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {readR2Config,offloadEnabled,isOffloaded,routesFor} from './r2-plan.mjs';
const root=path.resolve(import.meta.dirname,'..'),dist=path.join(root,'dist'),free=path.join(dist,'assets/free');
const config=await readR2Config(root),enabled=offloadEnabled(config);
async function walk(dir,base=''){const out=[];for(const e of await readdir(dir,{withFileTypes:true})){const rel=base?base+'/'+e.name:e.name;if(e.isDirectory())out.push(...await walk(path.join(dir,e.name),rel));else out.push(rel)}return out}
let removed=0;
if(enabled)for(const rel of await walk(free))if(isOffloaded(rel,config)){await rm(path.join(free,rel));removed++}
await writeFile(path.join(dist,'_routes.json'),JSON.stringify(routesFor(config,enabled),null,1)+'\n');
const total=(await walk(dist)).length;
console.log('R2 offload '+(enabled?'ON':'off')+': '+removed+' files served from R2 ('+config.bucket+'), '+total+' files on Pages (limit '+config.maxPagesFiles+').');
if(total>config.maxPagesFiles){console.error('Too many files for Cloudflare Pages ('+total+'). Enable the R2 offload (r2-offload.json "enabled" or WARLIKE_R2_OFFLOAD=1) or add a folder to "folders".');process.exit(1)}
