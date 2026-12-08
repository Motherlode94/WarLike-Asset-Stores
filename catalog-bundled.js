import {recommendedGenres} from './genre-relevance.js';
// WarLike bundled CC0 catalog adapter, no invented product records.
const categories={Characters:'Personnages',Character:'Personnages',Monsters:'Personnages',Animals:'Personnages',Vehicles:'Véhicules',Weapons:'Armes',Buildings:'Bâtiments',Nature:'Nature',Props:'Objets',Food:'Objets',Terrain:'Nature'};
export function categoryFor(asset){
 // An explicitly tagged weapon attachment is a weapon in the Store, even if Engine stores it as a prop.
 if(asset.category==='Props'&&asset.taxonomy?.family==='weapon')return 'Armes';
 if(Object.hasOwn(categories,asset.category))return categories[asset.category];
 if(Object.values(categories).includes(asset.category))return asset.category;
 const p=(asset.pack+' '+asset.category+' '+asset.name).toLowerCase();
 if(/character|person|human|monster|animal|creature|zombie/.test(p))return 'Personnages';
 if(/vehicle|car|truck|ship|tank|motorcycle|train/.test(p))return 'Véhicules';
 if(/gun|weapon|blaster|rifle|sword|turret/.test(p))return 'Armes';
 if(/building|house|town|city|castle|factory|dungeon/.test(p))return 'Bâtiments';
 if(/nature|tree|forest|plant|crop|rock/.test(p))return 'Nature';
 return 'Objets';
}
const utilities=Object.freeze({'Personnages':'characters','Véhicules':'vehicles','Armes':'weapons','Bâtiments':'buildings','Nature':'world','Objets':'props'});
export function utilityFor(asset){return utilities[categoryFor(asset)]||'props'}
export function matchesStoreDepartment(asset,section){
 if(section==='armes')return utilityFor(asset)==='weapons';
 if(section==='maisons')return utilityFor(asset)==='buildings';
 if(section==='animations')return asset.animationClips>0;
 return false;
}
const normalizeSearch=value=>String(value??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
export function matchesModelSearch(asset,query){
 const tax=asset.taxonomy||{};
 const words=normalizeSearch(query).split(' ').filter(Boolean);
 const text=normalizeSearch([asset.name,asset.pack,asset.packName,asset.category,asset.author,asset.refModel,asset.theme,asset.family,asset.game,tax.family,tax.role,tax.faction,tax.universe,...(Array.isArray(tax.games)?tax.games:[]),...(Array.isArray(asset.genres)?asset.genres:[]),...(Array.isArray(asset.tags)?asset.tags:[])].join(' '));
 return words.every(word=>text.includes(word));
}
function assetUrl(path,extension){
 if(typeof path!=='string')return null;
 const clean=path.replace(/^\.\//,'');
 if(clean.includes('..')||!new RegExp('^assets/free/(kenney|quaternius|kaykit|warlike-originals|warlike-genre-packs|warlike)/[a-z0-9_./-]+\\.'+extension+'$','i').test(clean))return null;
 return new URL('./'+clean,import.meta.url).href;
}
// Downloadable variants of a model (LOD levels, compressed encodings), as written by scripts/build-model-variants.mjs.
// Only well-formed lines pointing at a local model file are kept, so a loader can trust size, hash and type.
export function storeVariants(list){
 if(!Array.isArray(list))return [];
 return list.filter(v=>v&&/^lod[0-2]$/.test(v.level)&&/^(none|draco|meshopt|ktx2|draco\+ktx2|meshopt\+ktx2)$/.test(v.compression)&&assetUrl(v.url,'glb')&&Number.isInteger(v.bytes)&&v.bytes>0&&/^[0-9a-f]{64}$/.test(v.sha256||''))
  .slice(0,12).map(v=>({level:v.level,compression:v.compression,url:assetUrl(v.url,'glb'),bytes:v.bytes,sha256:v.sha256,contentType:'model/gltf-binary',...(Number(v.triangles)>0?{triangles:Number(v.triangles)}:{})}));
}
export function toStoreAsset(a,author){
 if(!a||typeof a.id!=='string'||typeof a.name!=='string')return null;
 const url=assetUrl(a.url,'glb');if(!url)return null;
 const pack=String(a.pack||'sans-pack');
 return {id:a.id,name:a.name,author,pack,packName:String(a.packName||pack),
  genres:recommendedGenres(a),category:categoryFor(a),taxonomy:a.taxonomy,theme:a.theme,family:a.family,game:a.game,tags:a.tags,url,thumb:assetUrl(a.thumbnailUrl,'(?:png|webp|jpg|jpeg|svg)'),
  stateOf:a.stateOf,assetState:a.assetState,damageIds:{damagedLight:a.states?.damagedLight?.id||a.damagedLight?.id||a.id+'-damaged-light',damaged:a.states?.damaged?.id||a.damaged?.id||a.id+'-damaged'},
  size:Number(a.bytes)||0,triangles:Number(a.triangles)||0,
  animationClips:Array.isArray(a.animationClips)?a.animationClips.length:0,
  animationNames:Array.isArray(a.animationClips)?a.animationClips.map(c=>typeof c==='string'?c:String(c?.name||'')).filter(Boolean):[],
  textureFiles:Array.isArray(a.textureFiles)?a.textureFiles.filter(path=>typeof path==='string'&&/^\.\/assets\/free\/textures\/[a-z0-9_.-]+\.(png|jpg|jpeg|webp)$/i.test(path)).slice(0,64):[],
  source:typeof a.sourceUrl==='string'&&a.sourceUrl.startsWith('https://')?a.sourceUrl:author==='KayKit'?'https://kaylousberg.com/game-assets':author==='Kenney'?'https://kenney.nl/assets':'https://quaternius.com/',
  license:String(a.license||'CC0-1.0'),...(Array.isArray(a.materialSlots)?{materialSlots:a.materialSlots}:{}),...(storeVariants(a.variants).length?{variants:storeVariants(a.variants)}:{}),bundled:true};
}
// Expand explicit damage resources before adaptation; never overwrite a historical record.
export function expandStoreStates(list,author){
 if(author!=='WarLike Originals'&&author!=='WarLike')return list;
 const ids=new Set(list.map(a=>a?.id)),out=[...list];
 for(const a of list){
  if(!a||typeof a.id!=='string'||/-damaged(?:-light)?$/.test(a.id))continue;
  for(const [key,suffix,label] of [['damagedLight','-damaged-light','Endommagé'],['damaged','-damaged','Détruit']]){
   const state=a.states?.[key],legacy=a[key],id=state?.id||legacy?.id||a.id+suffix,url=state?.url||legacy?.url;
   if(!state||typeof id!=='string'||ids.has(id)||!assetUrl(url,'glb')||url===a.url)continue;
   const variant={...a,id,name:a.name+' · '+label,url,stateOf:a.id,assetState:key,thumbnailUrl:state.thumbnailUrl,bytes:state.bytes,triangles:state.triangles};
   delete variant.states;delete variant.damaged;delete variant.damagedLight;delete variant.variants;delete variant.lods;
   ids.add(id);out.push(variant);
  }
 }
 return out;
}
export async function loadBundledCatalog(){
 const entries=[['KayKit','./assets/free/kaykit/models.json'],['Kenney','./assets/free/kenney/models.json'],['Quaternius','./assets/free/quaternius/models.json'],['WarLike Originals','./assets/free/warlike-originals/models.json'],['WarLike Prototyping Kit','./assets/free/warlike-genre-packs/prototype/models.json']];
 const settled=await Promise.allSettled(entries.map(async ([author,path])=>{
  const r=await fetch(new URL(path,import.meta.url),{credentials:'same-origin'});
  if(!r.ok)throw Error(author+' : HTTP '+r.status);
  const list=await r.json();if(!Array.isArray(list))throw Error(author+' : manifeste invalide');
  return expandStoreStates(list,author).map(a=>toStoreAsset(a,author)).filter(Boolean);
 }));
 const assets=[],errors=[];
 settled.forEach((r,i)=>{if(r.status==='fulfilled')assets.push(...r.value);else errors.push(entries[i][0]+': '+r.reason.message)});
 return {assets:[...new Map(assets.map(a=>[a.id,a])).values()],errors};
}
