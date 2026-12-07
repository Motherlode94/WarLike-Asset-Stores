#!/usr/bin/env node
// Copies the WarLike Originals characters (rigged, skinned, animated GLB) from a WarLike Engine checkout.
// Usage: node scripts/import-warlike-characters.mjs ../WarLike-Engine
// Thumbnails are cut from the Engine's thumbnail atlas (python3 with Pillow).
import {copyFileSync,mkdirSync,readFileSync,writeFileSync,existsSync,rmSync,statSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';

const engine=resolve(process.argv[2]||'../WarLike-Engine');
const store=resolve(new URL('..',import.meta.url).pathname);
const src=join(engine,'assets/free/warlike/characters'),dest=join(store,'assets/free/warlike-originals/characters');
const {warlikeCharacterModels3d:chars}=await import(pathToFileURL(join(engine,'js/assets/warlike-characters.js')).href);
if(!chars?.length)throw Error('Personnages introuvables dans '+engine);
const GENRES={military:['tactical','battlefield','rts'],city:['simulation','openworld'],simulation:['simulation'],adventure:['adventure','rpg'],rpg:['rpg','adventure'],survival:['survival','horror'],action:['arcade','battlefield'],medieval:['rpg','rts']};
const SOURCE='https://github.com/Motherlode94/WarLike-Asset-Stores';

rmSync(dest,{recursive:true,force:true});mkdirSync(join(dest,'previews'),{recursive:true});
const atlas=JSON.parse(readFileSync(join(src,'previews/atlas.json'),'utf8'));
const crops=chars.map(c=>{const slug=c.id.replace(/^warlike-character-/,''),item=atlas.items[slug+'.webp'];if(!item)throw Error('Vignette absente : '+slug);
 return [join(src,'previews',atlas.sheets[item[0]]),...item.slice(1),join(dest,'previews',slug+'.png')]});
execFileSync('python3',['-c',`import json,sys
from PIL import Image
for sheet,x,y,w,h,out in json.loads(sys.argv[1]):Image.open(sheet).crop((x,y,x+w,y+h)).save(out)`,JSON.stringify(crops)]);

const models=chars.map(c=>{const slug=c.id.replace(/^warlike-character-/,'');copyFileSync(join(src,slug+'.glb'),join(dest,slug+'.glb'));
 const rig=c.rig;
 return {id:'warlike-originals-character-'+slug,name:c.name,category:'Characters',pack:'warlike-originals-characters',packName:'WarLike Originals · Personnages',theme:c.theme,genres:GENRES[c.theme]||[],
  shape:'glb',url:'./assets/free/warlike-originals/characters/'+slug+'.glb',thumbnailUrl:'./assets/free/warlike-originals/characters/previews/'+slug+'.png',
  license:'CC0-1.0',author:'WarLike Originals',sourceUrl:SOURCE,original:true,
  bytes:statSync(join(dest,slug+'.glb')).size,triangles:c.triangles,placeSize:c.placeSize,animationClips:c.animationClips,
  rig:{humanoid:true,skinned:true,boneNaming:'mixamo',restPose:'t-pose',bones:rig.bones,height:rig.height,base:rig.base,sockets:rig.sockets,garments:rig.garments,materials:rig.materials},
  notes:'Création originale WarLike. Personnage low-poly riggé et skinné ('+rig.bones+' os, noms Mixamo, T-Pose), '+c.triangles+' triangles, '+rig.materials.length+' matériaux. '+
   c.animationClips.length+' animations : '+c.animationClips.join(', ')+'. Sockets : '+rig.sockets.join(', ')+'. Pièces interchangeables : '+rig.garments.join(', ')+'.'};
});
const manifest=join(store,'assets/free/warlike-originals/models.json');
const kept=JSON.parse(readFileSync(manifest,'utf8')).filter(a=>!String(a.id).startsWith('warlike-originals-character-'));
writeFileSync(manifest,JSON.stringify([...kept,...models],null,2)+'\n');
console.log(models.length+' personnages importés dans le Store.');
