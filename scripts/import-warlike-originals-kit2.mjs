#!/usr/bin/env node
// Copies the WarLike Originals · Kit 2 from a WarLike Engine checkout into the Store.
// Usage: node scripts/import-warlike-originals-kit2.mjs ../WarLike-Engine
// The Engine is the source of truth (procedural recipes, GLBs, sprites); this script
// only copies files and writes the Store manifests. Re-run it after the Engine kit changes.
import {copyFileSync,mkdirSync,readFileSync,writeFileSync,existsSync,rmSync,statSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const engine=resolve(process.argv[2]||'../WarLike-Engine');
const store=resolve(new URL('..',import.meta.url).pathname);
const src=join(engine,'assets/free/warlike/originals-kit2');
const dest=join(store,'assets/free/warlike-originals/kit2');
if(!existsSync(join(src,'LICENSE.txt')))throw Error('Kit 2 introuvable dans '+src);

const {warlikeOriginalModels3d}=await import(pathToFileURL(join(engine,'js/assets/warlike-original-models.js')).href);
const {warlikeOriginalSprites2d}=await import(pathToFileURL(join(engine,'js/assets/warlike-originals-2d.js')).href);
const kit=warlikeOriginalModels3d.filter(a=>a.pack==='originals-kit2');
if(kit.length<90)throw Error('Kit 2 incomplet : '+kit.length+' modèles');

// Suggested uses in the Store genre filters (see genre-relevance.js).
const GENRES={nature:['survival','adventure'],survival:['survival'],rpg:['rpg','adventure'],adventure:['adventure','rpg'],action:['arcade','platformer','battlefield'],rts:['rts','tactical'],simulation:['simulation','openworld'],military:['tactical','battlefield'],city:['simulation','openworld'],medieval:['rpg']};
const THEMES={nature:'Nature',survival:'Survie',rpg:'RPG',adventure:'Aventure',action:'Action',rts:'Stratégie (RTS)',simulation:'Simulation',military:'Militaire',city:'Ville moderne',medieval:'Médiéval'};
const SOURCE='https://github.com/Motherlode94/WarLike-Asset-Stores';

rmSync(dest,{recursive:true,force:true});
for(const dir of ['','iso','side'])mkdirSync(join(dest,dir),{recursive:true});
copyFileSync(join(src,'LICENSE.txt'),join(dest,'LICENSE.txt'));

const models=[],sprites=[];
for(const a of kit){
 const slug=a.id.replace(/^warlike-kit2-/,'');
 if(!/^[a-z0-9-]+$/.test(slug))throw Error('Identifiant invalide : '+a.id);
 copyFileSync(join(src,slug+'.glb'),join(dest,slug+'.glb'));
 for(const view of ['iso','side'])copyFileSync(join(src,view,slug+'.png'),join(dest,view,slug+'.png'));
 models.push({id:'warlike-originals-kit2-'+slug,name:a.name,category:a.category,pack:'warlike-originals-kit2-'+a.theme,packName:'WarLike Originals · Kit 2 · '+THEMES[a.theme],
  theme:a.theme,genres:GENRES[a.theme]||[],shape:'glb',url:'./assets/free/warlike-originals/kit2/'+slug+'.glb',thumbnailUrl:'./assets/free/warlike-originals/kit2/iso/'+slug+'.png',
  license:'CC0-1.0',sourceUrl:SOURCE,animationClips:[],bytes:statSync(join(dest,slug+'.glb')).size,triangles:a.triangles||0,
  placeSize:a.placeSize,notes:'Modèle 3D original low-poly à taille réelle (64 px = 1 m). La recette procédurale est incluse dans le GLB : il se rouvre dans Modèle procédural 3D de WarLike Engine.'});
}
for(const s of warlikeOriginalSprites2d.filter(s=>s.pack?.startsWith('originals-kit2-'))){
 const slug=s.model3dId.replace(/^warlike-kit2-/,''),view=s.view==='iso'?'iso':'side';
 sprites.push({id:'free-warlike-originals-kit2-'+view+'-'+slug,name:s.name,category:s.category,kind:s.kind||'prop',pack:'warlike-originals-kit2-'+view,
  packName:view==='iso'?'WarLike Originals · Kit 2 · 2.5D isométrique':'WarLike Originals · Kit 2 · 2D',theme:s.theme,genres:GENRES[s.theme]||[],
  sourceType:'png',spriteUrl:'./assets/free/warlike-originals/kit2/'+view+'/'+slug+'.png',width:s.width,height:s.height,
  license:'CC0-1.0',author:'WarLike Originals',sourceUrl:SOURCE,model3dId:'warlike-originals-kit2-'+slug,frames:{}});
}

// models.json keeps the Modular Starter entries and replaces the Kit 2 ones.
const manifest=join(store,'assets/free/warlike-originals/models.json');
const kept=JSON.parse(readFileSync(manifest,'utf8')).filter(a=>!String(a.id).startsWith('warlike-originals-kit2-'));
writeFileSync(manifest,JSON.stringify([...kept,...models],null,2)+'\n');
writeFileSync(join(store,'assets/free/warlike-originals/sprites.json'),JSON.stringify(sprites,null,1)+'\n');
console.log(models.length+' modèles 3D et '+sprites.length+' sprites 2D/2.5D importés dans le Store.');
