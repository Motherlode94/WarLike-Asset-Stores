// Pure helpers for the 2D space: labels, validation, search, filters and URL state.
// No DOM access here, so the same rules are unit-tested with node --test.
import {sheetClips} from './sprite-sheet.js';
export const CATEGORY_LABELS={Characters:'Personnages',Monsters:'Ennemis & créatures',Animals:'Animaux',Vehicles:'Véhicules',Weapons:'Armes & projectiles',Props:'Objets',Terrain:'Sols & plateformes',Nature:'Nature',Buildings:'Bâtiments',Backgrounds:'Arrière-plans',Effects:'Effets',UI:'Interface & HUD'};
const CATEGORY_ORDER=Object.keys(CATEGORY_LABELS);
export const CLIP_LABELS={idle:'Repos',stand:'Debout',walk:'Marche',run:'Course',crouch:'Accroupi',interact:'Interaction',jump:'Saut',fall:'Chute',duck:'Accroupi',climb:'Grimpe',swim:'Nage',action:'Action',hold:'Porte',kick:'Coup de pied',slide:'Glissade',skid:'Dérapage',hang:'Suspendu',hurt:'Blessé',cheer:'Victoire',talk:'Parle',back:'De dos',ready:'Prêt',fly:'Vol',spin:'Rotation',burn:'Combustion',charge:'Charge',twinkle:'Scintillement',shine:'Rayonnement',bounce:'Rebond',explode:'Explosion',arm:'Armement',emote_happy:'Émotion · joie',emote_angry:'Émotion · colère',emote_sad:'Émotion · tristesse',emote_afraid:'Émotion · peur',sprint:'Sprint',land:'Réception',carry:'Porter',gather:'Ramasser',attack:'Attaque',hit:'Touché',death:'Mort',aim:'Viser',crouch_aim:'Viser accroupi',reload:'Recharger',stow:'Ranger l’arme',unstow:'Sortir l’arme',idle_unarmed:'Repos (arme rangée)',walk_unarmed:'Marche (arme rangée)',transform:'Transformation',move:'Déplacement',evolve:'Évolution',idle_damaged:'Repos (endommagé)'};
export const clipLabel=name=>CLIP_LABELS[name]||name;
export const SORTS={name:'Nom (A → Z)',pack:'Pack, puis nom',large:'Plus grands d’abord',small:'Plus petits d’abord'};
export const PAGE_SIZE=48;
export const SPRITE_ROOTS=['./assets/free/kenney/','./assets/free/warlike-genre-packs/','./assets/free/warlike-originals/','./assets/free/warlike-originals-2d/'];

export const categoryOf=asset=>asset?.category||'Divers';
export const categoryLabel=category=>CATEGORY_LABELS[category]||category||'Divers';
export const packOf=asset=>asset?.pack||'pack';
export const packLabel=asset=>asset?.packName||asset?.pack||'Pack';

// Lower-case, accent-free text so that "epee" finds "Épée".
export function normalize(text){return String(text??'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLocaleLowerCase('fr').replace(/[^a-z0-9]+/g,' ').trim()}

export function safeSpritePath(path){return typeof path==='string'&&!path.includes('..')&&/^\.\/assets\/free\/(kenney|warlike-genre-packs|warlike-originals|warlike-originals-2d)\/[a-z0-9_./-]+\.png$/i.test(path)}

export function isSpriteAsset(asset){
 return !!asset&&typeof asset.id==='string'&&/^free-[\w.-]{1,140}$/.test(asset.id)&&typeof asset.name==='string'&&asset.sourceType==='png'&&safeSpritePath(asset.spriteUrl);
}

export function clipsOf(asset){if(asset?.sheet)return sheetClips(asset).map(([name,c])=>[name,c.sequence]);return Object.entries(asset?.frames||{}).filter(([,paths])=>Array.isArray(paths)&&paths.length&&paths.every(safeSpritePath))}
export function isAnimated(asset){return clipsOf(asset).some(([,paths])=>paths.length>1)}
export function frameCount(asset){if(asset?.sheet)return new Set(clipsOf(asset).flatMap(([,cells])=>cells)).size||1;return new Set(clipsOf(asset).flatMap(([,paths])=>paths)).size||1}

export function searchText(asset){
 return normalize([asset.name,packLabel(asset),asset.pack,categoryOf(asset),categoryLabel(categoryOf(asset)),asset.author,asset.family,asset.faction,asset.variant,asset.game,asset.theme,asset.perspective,asset.perspectiveLabel,...(Array.isArray(asset.genres)?asset.genres:[]),...(Array.isArray(asset.taxonomy?.games)?asset.taxonomy.games:[]),(asset.tags||[]).join(' '),clipsOf(asset).map(([name])=>name+' '+clipLabel(name)).join(' ')].join(' '));
}

export function filterSprites(data,{q='',cat='all',pack='all',animated=false,installedOnly=false,installed=new Set()}={}){
 const words=normalize(q).split(' ').filter(Boolean);
 return data.filter(asset=>{
  if(cat!=='all'&&categoryOf(asset)!==cat)return false;
  if(pack!=='all'&&packOf(asset)!==pack)return false;
  if(animated&&!isAnimated(asset))return false;
  if(installedOnly&&!installed.has(asset.id))return false;
  if(!words.length)return true;
  const text=asset._search??=searchText(asset);
  return words.every(word=>text.includes(word));
 });
}

const area=asset=>(asset.width||64)*(asset.height||64);
const byName=(a,b)=>a.name.localeCompare(b.name,'fr',{numeric:true});
export function sortSprites(rows,sort='name'){
 const out=[...rows];
 if(sort==='pack')out.sort((a,b)=>packLabel(a).localeCompare(packLabel(b),'fr')||byName(a,b));
 else if(sort==='large')out.sort((a,b)=>area(b)-area(a)||byName(a,b));
 else if(sort==='small')out.sort((a,b)=>area(a)-area(b)||byName(a,b));
 else out.sort(byName);
 return out;
}

// Counts for the category chips, in a stable, meaningful order.
export function categoryCounts(data){
 const counts=new Map();for(const asset of data)counts.set(categoryOf(asset),(counts.get(categoryOf(asset))||0)+1);
 const rank=c=>{const i=CATEGORY_ORDER.indexOf(c);return i<0?CATEGORY_ORDER.length:i};
 return [...counts].map(([id,count])=>({id,label:categoryLabel(id),count})).sort((a,b)=>rank(a.id)-rank(b.id)||a.label.localeCompare(b.label,'fr'));
}

// One tile per pack, with a representative sprite, largest packs first.
export function packSummaries(data){
 const packs=new Map();
 for(const asset of data){
  const id=packOf(asset);let pack=packs.get(id);
  if(!pack)packs.set(id,pack={id,label:packLabel(asset),author:asset.author||'',count:0,animated:0,cover:asset});
  pack.count++;if(isAnimated(asset))pack.animated++;
  if(categoryOf(pack.cover)==='Terrain'&&categoryOf(asset)!=='Terrain')pack.cover=asset;
 }
 return [...packs.values()].sort((a,b)=>b.count-a.count||a.label.localeCompare(b.label,'fr'));
}

const DEFAULTS={q:'',cat:'all',pack:'all',sort:'name',animated:false,installedOnly:false,view:'grid'};
export function readState(search){
 const p=new URLSearchParams(search||''),state={...DEFAULTS};
 state.q=(p.get('q')||'').slice(0,80);
 if(p.get('cat'))state.cat=p.get('cat').slice(0,40);
 if(p.get('pack'))state.pack=p.get('pack').slice(0,60);
 if(Object.hasOwn(SORTS,p.get('sort')||''))state.sort=p.get('sort');
 state.animated=p.get('anim')==='1';state.installedOnly=p.get('sent')==='1';
 if(p.get('view')==='compact')state.view='compact';
 return state;
}
export function writeState(state){
 const p=new URLSearchParams();
 if(state.q)p.set('q',state.q);
 if(state.cat&&state.cat!=='all')p.set('cat',state.cat);
 if(state.pack&&state.pack!=='all')p.set('pack',state.pack);
 if(state.sort&&state.sort!=='name')p.set('sort',state.sort);
 if(state.animated)p.set('anim','1');
 if(state.installedOnly)p.set('sent','1');
 if(state.view==='compact')p.set('view','compact');
 const text=p.toString();return text?'?'+text:'';
}
export function activeFilterCount(state){return (state.q?1:0)+(state.cat!=='all'?1:0)+(state.pack!=='all'?1:0)+(state.animated?1:0)+(state.installedOnly?1:0)}
