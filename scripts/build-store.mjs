import {generateGenreAssets} from './generate-genre-models.mjs';
import {generatePrototypeAssets} from './generate-prototype-assets.mjs';
await generateGenreAssets(); // Legacy URLs retained for existing projects.
await generatePrototypeAssets();
import {mkdir,readdir,copyFile,link,rm,access} from 'node:fs/promises';
import path from 'node:path';
const root=path.resolve(import.meta.dirname,'..'),out=path.join(root,'dist');
const assets=process.argv[2]?path.resolve(process.argv[2]):path.join(root,'assets/free');
await access(path.join(assets,'kenney/models.json'));await rm(out,{recursive:true,force:true});await mkdir(out,{recursive:true});
for(const e of await readdir(root,{withFileTypes:true}))if(e.isFile()&&(/\.(html|js|css)$/.test(e.name)||e.name==='_headers'))await copyFile(path.join(root,e.name),path.join(out,e.name));
async function copy(source,target){await mkdir(target,{recursive:true});for(const e of await readdir(source,{withFileTypes:true})){const a=path.join(source,e.name),b=path.join(target,e.name);if(e.isDirectory())await copy(a,b);else if(e.isFile()){try{await link(a,b)}catch{await copyFile(a,b)}}}}
await copy(path.join(root,'design-system'),path.join(out,'design-system'));
await copy(path.join(root,'css'),path.join(out,'css'));
await copy(assets,path.join(out,'assets/free'));
await copy(path.join(root,'extensions'),path.join(out,'extensions'));
await copy(path.join(root,'vendor'),path.join(out,'vendor'));
// WarLike Originals 2D: the index of the collection folders present (each folder brings its collection.json).
{const {readFile,writeFile}=await import('node:fs/promises'),dir=path.join(assets,'warlike-originals-2d'),collections=[];
 try{for(const e of (await readdir(dir,{withFileTypes:true})).filter(e=>e.isDirectory()).sort((a,b)=>a.name.localeCompare(b.name))){
  let info;try{info=JSON.parse(await readFile(path.join(dir,e.name,'collection.json'),'utf8'))}catch{continue}
  const base='./assets/free/warlike-originals-2d/'+e.name;
  collections.push({id:info.id,name:info.name,game:info.game,assetCount:info.assetCount,animatedCount:info.animatedCount,manifest:base+'/sprites.json',preview:info.preview,collection:base+'/collection.json'});
 }}catch{}
 await mkdir(path.join(out,'assets/free/warlike-originals-2d'),{recursive:true});
 await writeFile(path.join(out,'assets/free/warlike-originals-2d/index.json'),JSON.stringify({schema:'warlike.originals.2d.index.v1',license:'CC0-1.0',collections},null,1)+'\n');}console.log('Independent Store built: own catalog and files, no Engine runtime imports.');
