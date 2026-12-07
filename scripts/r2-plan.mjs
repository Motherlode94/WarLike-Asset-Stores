// Which Store files live on Pages and which are served from R2 (same URLs). Pure rules, unit-tested.
import {readFile} from 'node:fs/promises';
export async function readR2Config(root){return JSON.parse(await readFile(new URL('r2-offload.json',root.endsWith('/')?'file://'+root:'file://'+root+'/'),'utf8'))}
export const offloadEnabled=(config,env=process.env)=>env.WARLIKE_R2_OFFLOAD==='1'||(env.WARLIKE_R2_OFFLOAD!=='0'&&config.enabled===true);
/** Path relative to assets/free (posix). True when the file should be served from R2 instead of Pages. */
export function isOffloaded(rel,config){
 const parts=String(rel).split('/');if(parts.length<2||parts.includes('..'))return false;
 if(!config.folders.includes(parts[0]))return false;
 return !config.keepOnPages.includes(parts.at(-1));
}
/** _routes.json for the build: the Function runs only on offloaded folders, and not at all when disabled. */
export function routesFor(config,enabled){
 return {version:1,include:enabled?config.folders.map(f=>'/assets/free/'+f+'/*'):['/__warlike-r2-disabled'],exclude:[]};
}
