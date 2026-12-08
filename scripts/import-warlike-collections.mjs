#!/usr/bin/env node
// Copies the WarLike Originals collections that only existed in WarLike Engine into the Store:
// soldiers and their weapons, creatures, military vehicles. Same GLB files, byte for byte; thumbnails are cut from
// the Engine's atlases.
// Usage: node scripts/import-warlike-collections.mjs ../WarLike-Engine      (python3 with Pillow for the thumbnails)
import {copyFileSync,mkdirSync,readFileSync,writeFileSync,rmSync,statSync,existsSync} from 'node:fs';
import {join,resolve,dirname} from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';

const engine=resolve(process.argv[2]||'../WarLike-Engine'),store=resolve(new URL('..',import.meta.url).pathname),SOURCE='https://github.com/Motherlode94/WarLike-Asset-Stores';
const load=async file=>import(pathToFileURL(join(engine,'js/assets',file)).href);
const {warlikeMilitaryModels3d:military}=await load('warlike-military.js'),{warlikeCreatureModels3d:creatures}=await load('warlike-creatures.js'),{warlikeVehicleModels3d:vehicles}=await load('warlike-vehicles.js');
const COLLECTIONS=[
 {key:'military',prefix:'warlike-military-',idPrefix:'warlike-originals-military-',entries:military,genres:['tactical','battlefield','rts']},
 {key:'creatures',prefix:'warlike-creature-',idPrefix:'warlike-originals-creature-',entries:creatures,genres:['rpg','adventure']},
 {key:'military-vehicles',prefix:'warlike-vehicle-',idPrefix:'warlike-originals-vehicle-',entries:vehicles,genres:['tactical','battlefield','rts','simulation']}];
// The Store is close to the Cloudflare Pages limit of files, so it only takes what a Store card can use: the main
// file of each model. Left in Engine only: levels of detail, wrecks, creature props, and the riflemen in another
// camouflage (the palettes of the home rifleman already give those colours).
const skipped=e=>!!e.variantOf&&e.taxonomy?.variant==='damaged'||(e.category==='Props'&&e.taxonomy?.family!=='weapon')||(e.taxonomy?.family==='infantry'&&e.taxonomy.role==='rifleman'&&/-(forest|desert|urban|winter)$/.test(e.id));
const rel=url=>url.replace(/^\.\//,''),crops=[],models=[];
for(const col of COLLECTIONS){if(!col.entries?.length)throw Error('Collection introuvable dans '+engine+' : '+col.key);
 const src=join(engine,'assets/free/warlike',col.key),base='assets/free/warlike-originals/'+col.key,dest=join(store,base);rmSync(dest,{recursive:true,force:true});mkdirSync(join(dest,'previews'),{recursive:true});
 const atlas=JSON.parse(readFileSync(join(src,'previews/atlas.json'),'utf8'));
 // An Engine URL below the collection folder keeps its sub-folder here (weapons/, props/, lod1/, damaged/…).
 const copy=url=>{const sub=rel(url).slice(('assets/free/warlike/'+col.key+'/').length),to=join(dest,sub);mkdirSync(dirname(to),{recursive:true});copyFileSync(join(engine,rel(url)),to);return './'+base+'/'+sub};
 for(const e of col.entries.filter(e=>!skipped(e))){const slug=e.id.slice(col.prefix.length),url=copy(e.url),thumbName=e.thumbnailUrl?.split('/').pop(),item=thumbName&&atlas.items[thumbName];if(!item)throw Error('Vignette absente : '+e.id);
  crops.push([join(src,'previews',atlas.sheets[item[0]]),...item.slice(1),join(dest,'previews',slug+'.png')]);
  const lods=[],rig=e.rig,clips=e.animationClips||[];
  const what=col.key==='military-vehicles'?(e.variantOf?'Épave statique du véhicule, peinture brûlée, sans animation.':'Véhicule en pièces indépendantes ('+e.parts.length+' nœuds avec leurs pivots : '+e.parts.slice(0,8).join(', ')+'…), '+(e.sockets||[]).length+' sockets.')
   :rig?.humanoid?'Personnage riggé et skinné ('+rig.bones+' os, noms Mixamo, T-Pose), '+(rig.materials||[]).length+' matériaux nommés.':rig?'Créature riggée et skinnée ('+rig.bones+' os), '+(rig.materials||[]).length+' matériaux nommés.':'Objet statique, origine sur son point d\'attache'+(e.attach?.socket?' ('+e.attach.socket+')':'')+'.';
  models.push({id:col.idPrefix+slug,name:e.name,category:e.category,pack:'warlike-originals-'+e.pack.replace(/^warlike-/,''),packName:e.packName,theme:e.theme,genres:col.genres,
   shape:'glb',url,thumbnailUrl:'./'+base+'/previews/'+slug+'.png',license:'CC0-1.0',author:'WarLike Originals',sourceUrl:SOURCE,original:true,engineId:e.id,
   bytes:statSync(join(store,rel(url))).size,triangles:e.triangles,placeSize:e.placeSize,animationClips:clips,
   ...(rig?{rig:{humanoid:!!rig.humanoid,skinned:true,...(rig.boneNaming?{boneNaming:rig.boneNaming,restPose:rig.restPose}:{}),bones:rig.bones,...(rig.height?{height:rig.height}:{}),...(rig.sockets?{sockets:rig.sockets}:{}),...(rig.garments?{garments:rig.garments}:{}),...(rig.equipment?{equipment:rig.equipment}:{}),materials:rig.materials}}:{}),
   ...(e.parts?{parts:e.parts,sockets:e.sockets}:{}),...(e.faceExpressions?{faceExpressions:e.faceExpressions}:{}),...(e.faceClips?{faceClips:e.faceClips}:{}),...(e.collider?{collider:e.collider}:{}),...(lods.length?{lods}:{}),
   ...(e.variantOf?{variantOf:col.idPrefix+e.variantOf.slice(col.prefix.length)}:{}),...(e.attach?{attach:e.attach}:{}),...(e.materialPalettes?{materialPalettes:e.materialPalettes}:{}),taxonomy:e.taxonomy,
   notes:'Création originale WarLike. '+what+' '+e.triangles+' triangles'+(lods.length?' (LOD : '+lods.map(l=>l.triangles).join(', ')+')':'')+'.'+(clips.length?' '+clips.length+' animations : '+clips.slice(0,14).join(', ')+(clips.length>14?'…':'')+'.':'')})}}
execFileSync('python3',['-c',`import json,sys
from PIL import Image
for sheet,x,y,w,h,out in json.load(open(sys.argv[1])):Image.open(sheet).crop((x,y,x+w,y+h)).convert('RGB').save(out,optimize=True)`,(()=>{const f=join(store,'.import-crops.json');writeFileSync(f,JSON.stringify(crops));return f})()]);rmSync(join(store,'.import-crops.json'));
// Same look as the Kit 2 thumbnails on a Store card: no grey square, the model on the card itself.
execFileSync('python3',[join(store,'scripts/matte-previews.py')],{stdio:'inherit'});
const manifest=join(store,'assets/free/warlike-originals/models.json'),mine=COLLECTIONS.map(c=>c.idPrefix);
const kept=JSON.parse(readFileSync(manifest,'utf8')).filter(a=>!mine.some(p=>String(a.id).startsWith(p)));
writeFileSync(manifest,JSON.stringify([...kept,...models],null,2)+'\n');
for(const c of COLLECTIONS)console.log(models.filter(m=>m.id.startsWith(c.idPrefix)).length+' entrées · '+c.key);
void existsSync;
