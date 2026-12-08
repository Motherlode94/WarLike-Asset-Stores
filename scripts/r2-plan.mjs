// Which Store files live on Pages and which are served from R2 (same URLs). Pure rules, unit-tested.
import {readFile} from 'node:fs/promises';
export async function readR2Config(root){return JSON.parse(await readFile(new URL('r2-offload.json',root.endsWith('/')?'file://'+root:'file://'+root+'/'),'utf8'))}
export const offloadEnabled=(config,env=process.env)=>env.WARLIKE_R2_OFFLOAD==='1'||(env.WARLIKE_R2_OFFLOAD!=='0'&&config.enabled===true);
/** Path relative to assets/free (posix). True when the file should be served from R2 instead of Pages. */
export function isOffloaded(rel,config){
 const parts=String(rel).split('/');if(parts.length<2||parts.includes('..'))return false;
 if(!config.folders.includes(parts[0]))return false;
 if(parts.at(-1)===config.receipt)return false;
 return !config.keepOnPages.includes(parts.at(-1));
}
/** _routes.json: the Function runs on offloaded folders when enabled. The receipts are always routed, so that the
 * first enabled build can read them from the live site. */
export function routesFor(config,enabled){
 const receipts=config.folders.map(f=>'/assets/free/'+f+'/'+config.receipt);
 return {version:1,include:enabled?config.folders.map(f=>'/assets/free/'+f+'/*'):receipts,exclude:[]};
}
/** Files that may leave Pages: offloaded AND attested by the R2 receipt with the same SHA-256. */
export function prunable(files,config,receipts){
 return files.filter(({rel,sha256})=>{
  if(!isOffloaded(rel,config)||rel.split('/').at(-1)===config.receipt)return false;
  const folder=rel.split('/')[0],receipt=receipts[folder];
  return !!receipt&&receipt.schema==='warlike.store.r2-receipt.v1'&&receipt.bucket===config.bucket&&receipt.files?.[rel.slice(folder.length+1)]===sha256;
 });
}
/** Builds a receipt for a folder (used by the sync workflow after rclone check). */
export function receiptFor(config,folder,entries,now=new Date().toISOString()){
 return {schema:'warlike.store.r2-receipt.v1',bucket:config.bucket,folder,copiedAt:now,files:Object.fromEntries(entries.map(e=>[e.rel,e.sha256]))};
}

/** The final, real dist count is authoritative, after receipt-verified pruning. */
export function assertPagesFileBudget(total,config){
 if(!Number.isSafeInteger(total)||total<0||!Number.isSafeInteger(config.maxPagesFiles)||config.maxPagesFiles<1||config.maxPagesFiles>19960)throw new Error('Invalid Pages file budget');
 if(total>config.maxPagesFiles)throw new Error('Too many files for Cloudflare Pages ('+total+' / '+config.maxPagesFiles+'). Enable the R2 offload, run the R2 sync, or add a folder to "folders".');
 return total;
}
