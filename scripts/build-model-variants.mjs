#!/usr/bin/env node
// R2.06 — metadata of the downloadable variants of each WarLike Originals model.
// Every entry of assets/free/warlike-originals/models.json receives `variants`: one line per file a loader may choose
// (LOD0, and LOD1/LOD2 or compressed encodings when the store carries them), with its exact size, SHA-256 and
// Content-Type. A loader can then pick a variant without a request, check what it received, and ask for
// `<url>?v=<sha256>`, which the store serves as immutable. The store only describes files it really holds.
//   node scripts/build-model-variants.mjs          rewrite models.json
//   node scripts/build-model-variants.mjs --check  fail if models.json is out of date
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
import {contentTypeFor} from '../functions/_r2-assets.js';

export const VARIANT_LEVELS=['lod0','lod1','lod2'],VARIANT_COMPRESSIONS=['none','draco','meshopt','ktx2','draco+ktx2','meshopt+ktx2'];
const root=fileURLToPath(new URL('..',import.meta.url));
const describe=(url,level,compression,triangles)=>{const data=readFileSync(join(root,url));
 return {level,compression,url,bytes:data.length,sha256:createHash('sha256').update(data).digest('hex'),contentType:contentTypeFor(url),...(triangles?{triangles}:{})}};
/** Variants of one catalogue entry, from the files present in the store: the model itself, then `lods` and `encodings`. */
export function variantsFor(model){
 const out=[describe(model.url,'lod0','none',model.triangles)];
 (model.lods||[]).forEach((l,i)=>{if(l?.url&&existsSync(join(root,l.url)))out.push(describe(l.url,'lod'+(i+1),'none',l.triangles))});
 for(const e of model.encodings||[])if(e?.url&&existsSync(join(root,e.url))&&VARIANT_COMPRESSIONS.includes(e.compression))out.push(describe(e.url,VARIANT_LEVELS.includes(e.level)?e.level:'lod0',e.compression,e.triangles));
 return out}

if(process.argv[1]===fileURLToPath(import.meta.url)){
 const file=join(root,'assets/free/warlike-originals/models.json'),before=readFileSync(file,'utf8'),models=JSON.parse(before);
 for(const m of models)if(typeof m.url==='string'&&/\.glb$/i.test(m.url)&&existsSync(join(root,m.url)))m.variants=variantsFor(m);
 const after=JSON.stringify(models,null,2)+'\n';
 if(process.argv.includes('--check')){if(after!==before){console.error('models.json : variantes périmées — relancer node scripts/build-model-variants.mjs');process.exit(1)}console.log('Variantes à jour : '+models.filter(m=>m.variants).length+' modèles.')}
 else{writeFileSync(file,after);console.log(models.filter(m=>m.variants).length+' modèles décrits, '+models.reduce((n,m)=>n+(m.variants?.length||0),0)+' variantes.')}
}
