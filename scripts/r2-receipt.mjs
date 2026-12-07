// Prints the R2 receipt of one folder: the SHA-256 of every file the sync copied (offloaded files only).
import {readdir,readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {readR2Config,isOffloaded,receiptFor} from './r2-plan.mjs';
const root=path.resolve(import.meta.dirname,'..'),config=await readR2Config(root),folder=process.argv[2];
if(!config.folders.includes(folder)){console.error('Unknown folder: '+folder);process.exit(1)}
const base=path.join(root,'assets/free',folder),entries=[];
async function walk(dir,rel=''){for(const e of await readdir(dir,{withFileTypes:true})){const r=rel?rel+'/'+e.name:e.name;if(e.isDirectory())await walk(path.join(dir,e.name),r);
 else if(isOffloaded(folder+'/'+r,config))entries.push({rel:r,sha256:createHash('sha256').update(await readFile(path.join(dir,e.name))).digest('hex')})}}
await walk(base);
process.stdout.write(JSON.stringify(receiptFor(config,folder,entries.sort((a,b)=>a.rel.localeCompare(b.rel))))+'\n');
