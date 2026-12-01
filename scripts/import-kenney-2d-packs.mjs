// Imports seven CC0 Kenney 2D packs into the Store catalog.
// Usage: node scripts/import-kenney-2d-packs.mjs <folder holding the extracted Kenney packs>
// Each pack keeps its own licence file. The script is idempotent: it replaces the
// entries of these seven packs in sprites.json and leaves every other entry untouched.
import {readFile,writeFile,mkdir,readdir,copyFile,access} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const kenney=path.join(root,'assets/free/kenney');
const LICENSE='CC0-1.0 · Kenney';

const COLORS={blue:'bleu',green:'vert',orange:'orange',red:'rouge',yellow:'jaune',black:'noir',brown:'brun',grey:'gris',beige:'beige',pink:'rose',darkbrown:'brun foncé',darkgrey:'gris foncé',desert:'désert',navy:'marine',gold:'or',silver:'argent',bronze:'bronze'};
const color=value=>COLORS[String(value).toLowerCase()]||String(value).toLowerCase();
const pad=n=>String(n).padStart(2,'0');
const byNumber=(a,b)=>a.localeCompare(b,'en',{numeric:true});

function spaceShooter(files){
 const entries=[];
 const add=(group,file,name,category,kind='prop',frames)=>entries.push({group,file,name,category,kind,frames});
 for(const file of files['']){
  let m;
  if((m=file.match(/^playerShip(\d)_(\w+)\.png$/)))add('',file,'Vaisseau joueur '+m[1]+' · '+color(m[2]),'Vehicles','actor');
  else if((m=file.match(/^ufo(\w+)\.png$/)))add('',file,'Soucoupe · '+color(m[1]),'Vehicles','actor');
 }
 for(const file of files.Enemies){const m=file.match(/^enemy([A-Za-z]+)(\d)\.png$/);if(m)add('Enemies',file,'Vaisseau ennemi '+m[2]+' · '+color(m[1]),'Monsters','actor')}
 for(const file of files.Lasers){const m=file.match(/^laser([A-Za-z]+)(\d+)\.png$/);if(m)add('Lasers',file,'Laser '+color(m[1])+' '+m[2],'Weapons','weapon')}
 const sizes={big:'grand',med:'moyen',small:'petit',tiny:'minuscule'};
 for(const file of files.Meteors){const m=file.match(/^meteor([A-Za-z]+)_([a-z]+)(\d)\.png$/);if(m)add('Meteors',file,'Météore '+sizes[m[2]]+' '+m[3]+' · '+color(m[1]),'Props')}
 const bonus={bolt:'éclair',bold:'éclair',pill:'pilule',shield:'bouclier',star:'étoile',things:'divers'};
 for(const file of files['Power-ups']){
  let m;
  if((m=file.match(/^powerup([A-Za-z]+)(?:_([a-z]+))?\.png$/)))add('Power-ups',file,'Bonus '+color(m[1])+(m[2]?' · '+bonus[m[2]]:''),'Props');
  else if((m=file.match(/^([a-z]+)_([a-z]+)\.png$/)))add('Power-ups',file,'Bonus '+bonus[m[1]]+' · '+color(m[2]),'Props');
 }
 const fx=files.Effects;
 const clip=(prefix)=>fx.filter(f=>f.startsWith(prefix)&&/\d+\.png$/.test(f)).sort(byNumber);
 add('Effects',clip('fire')[0],'Flamme de réacteur','Effects','prop',{burn:clip('fire')});
 add('Effects',clip('shield')[0],'Bouclier d’énergie','Effects','prop',{charge:clip('shield')});
 add('Effects',clip('star')[0],'Étoile de fond','Effects','prop',{twinkle:clip('star')});
 add('Effects','speed.png','Traînée de vitesse','Effects');
 for(const file of files.Damage){const m=file.match(/^playerShip(\d)_damage(\d)\.png$/);if(m)add('Damage',file,'Dégâts vaisseau '+m[1]+' · niveau '+m[2],'Effects')}
 for(const file of files.UI){
  let m;
  if((m=file.match(/^button([A-Za-z]+)\.png$/)))add('UI',file,'Bouton '+color(m[1]),'UI');
  else if(file==='cursor.png')add('UI',file,'Curseur','UI');
  else if((m=file.match(/^numeral(\w)\.png$/)))add('UI',file,m[1]==='X'?'Symbole ×':'Chiffre '+m[1],'UI');
  else if((m=file.match(/^playerLife(\d)_(\w+)\.png$/)))add('UI',file,'Icône de vie '+m[1]+' · '+color(m[2]),'UI');
 }
 return entries;
}

function platformerCharacters(files){
 const heroes={Adventurer:['Aventurier','Characters'],Female:['Aventurière','Characters'],Player:['Héros','Characters'],Soldier:['Soldat','Characters'],Zombie:['Zombie','Monsters']};
 const order=['idle','walk','jump','fall','duck','climb','swim','action','hold','kick','slide','skid','hang','hurt','cheer','talk','stand','back'];
 return Object.entries(heroes).map(([group,[name,category]])=>{
  const prefix=group.toLowerCase()+'_',clips={};
  for(const file of [...files[group]].sort(byNumber)){const m=file.match(/^[a-z]+_([a-z]+)\d?\.png$/);if(m&&file.startsWith(prefix))(clips[m[1]]||=[]).push(file)}
  const frames=Object.fromEntries(order.filter(k=>clips[k]).map(k=>[k,clips[k]]));
  return {group,file:prefix+'idle.png',name,category,kind:'actor',frames};
 });
}

function jumper(files){
 const entries=[];
 const add=(group,file,name,category,kind='prop',frames)=>entries.push({group,file,name,category,kind,frames});
 for(const n of [1,2])add('Players','bunny'+n+'_stand.png','Lapin sauteur '+n,'Characters','actor',{idle:['bunny'+n+'_stand.png'],walk:['bunny'+n+'_walk1.png','bunny'+n+'_walk2.png'],jump:['bunny'+n+'_jump.png'],ready:['bunny'+n+'_ready.png'],hurt:['bunny'+n+'_hurt.png']});
 add('Enemies','flyMan_stand.png','Homme volant','Monsters','actor',{idle:['flyMan_stand.png'],fly:['flyMan_fly.png'],jump:['flyMan_jump.png']});
 add('Enemies','flyMan_still_stand.png','Homme volant · au repos','Monsters','actor',{idle:['flyMan_still_stand.png'],fly:['flyMan_still_fly.png'],jump:['flyMan_still_jump.png']});
 add('Enemies','spikeMan_stand.png','Homme à pointes','Monsters','actor',{idle:['spikeMan_stand.png'],walk:['spikeMan_walk1.png','spikeMan_walk2.png'],jump:['spikeMan_jump.png']});
 add('Enemies','springMan_stand.png','Homme ressort','Monsters','actor',{idle:['springMan_stand.png'],hurt:['springMan_hurt.png']});
 add('Enemies','wingMan1.png','Homme ailé','Monsters','actor',{fly:['wingMan1.png','wingMan2.png','wingMan3.png','wingMan4.png','wingMan5.png']});
 add('Enemies','sun1.png','Soleil','Monsters','actor',{shine:['sun1.png','sun2.png']});
 add('Enemies','spikeBall1.png','Boule à pointes','Monsters','actor',{spin:['spikeBall1.png','spikeBall_2.png']});
 add('Enemies','cloud.png','Nuage','Monsters','actor');
 const ground={cake:'gâteau',grass:'herbe',sand:'sable',snow:'neige',stone:'pierre',wood:'bois'};
 for(const file of files.Environment){
  let m;
  if((m=file.match(/^ground_([a-z]+)(_small)?(_broken)?\.png$/)))add('Environment',file,'Plateforme '+ground[m[1]]+(m[2]?' · petite':'')+(m[3]?' · cassée':''),'Terrain');
  else if(file==='cactus.png')add('Environment',file,'Cactus','Nature');
  else if((m=file.match(/^grass(_brown)?(\d)\.png$/)))add('Environment',file,'Touffe d’herbe '+(m[1]?'brune ':'')+m[2],'Nature');
  else if((m=file.match(/^mushroom_([a-z]+)\.png$/)))add('Environment',file,'Champignon '+color(m[1]),'Nature');
  else if((m=file.match(/^spike(s)?_(bottom|top)\.png$/)))add('Environment',file,(m[1]?'Pointes':'Pointe')+' · '+(m[2]==='top'?'haut':'bas'),'Props');
 }
 add('HUD','carrots.png','Compteur de carottes','UI');add('HUD','lifes.png','Icône de vies','UI');
 for(const c of ['bronze','silver','gold'])add('HUD','coin_'+c+'.png','Icône pièce · '+color(c),'UI');
 for(const c of ['bronze','silver','gold'])add('Items',c+'_1.png','Pièce tournante · '+color(c),'Props','prop',{spin:[1,2,3,4].map(i=>c+'_'+i+'.png')});
 add('Items','spring.png','Ressort','Props','prop',{bounce:['spring.png','spring_in.png','spring_out.png']});
 const items={bubble:'Bulle',carrot:'Carotte',carrot_gold:'Carotte dorée',jetpack:'Jetpack',jetpack_item:'Jetpack à ramasser',portal_orange:'Portail orange',portal_yellow:'Portail jaune',powerup_bubble:'Bonus bulle',powerup_bunny:'Bonus lapin',powerup_empty:'Bonus vide',powerup_jetpack:'Bonus jetpack',powerup_wings:'Bonus ailes',wing_left:'Aile gauche',wing_right:'Aile droite'};
 for(const [file,name] of Object.entries(items))add('Items',file+'.png',name,'Props');
 for(const file of files.Particles){
  let m;
  if(file==='flame.png')add('Particles',file,'Flamme','Effects');
  else if(file==='smoke.png')add('Particles',file,'Fumée','Effects');
  else if((m=file.match(/^lighting_([a-z]+)\.png$/)))add('Particles',file,'Éclair '+color(m[1]),'Effects');
  else if((m=file.match(/^particle_([A-Za-z]+)\.png$/)))add('Particles',file,'Particule · '+color(m[1]),'Effects');
  else if((m=file.match(/^portal_([a-z]+)Particle\.png$/)))add('Particles',file,'Particule de portail · '+color(m[1]),'Effects');
 }
 for(const n of [1,2,3,4])add('Background','bg_layer'+n+'.png','Arrière-plan · couche '+n,'Backgrounds');
 return entries;
}

function tanks(files){
 const entries=[],list=files[''];
 const add=(file,name,category,kind='prop',frames)=>entries.push({group:'',file,name,category,kind,frames});
 for(const file of list){
  let m;
  if((m=file.match(/^tanks_tank([A-Z][a-z]+)(\d)\.png$/)))add(file,'Char '+color(m[1])+' '+m[2],'Vehicles','actor');
  else if((m=file.match(/^tanks_tank([A-Z][a-z]+)_body(\d)\.png$/)))add(file,'Châssis de char '+color(m[1])+' '+m[2],'Vehicles');
  else if((m=file.match(/^tanks_tankTracks(\d)\.png$/)))add(file,'Chenilles '+m[1],'Vehicles');
  else if((m=file.match(/^tanks_turret(\d)\.png$/)))add(file,'Tourelle '+m[1],'Weapons','weapon');
  else if((m=file.match(/^tank_bullet(\d)\.png$/)))add(file,'Obus '+m[1],'Weapons','weapon');
  else if((m=file.match(/^tank_bulletFly(\d)?\.png$/)))add(file,'Obus en vol'+(m[1]?' '+m[1]:''),'Weapons','weapon');
  else if((m=file.match(/^tanks_barrel([A-Z][a-z]+)\.png$/)))add(file,'Baril '+color(m[1]),'Props');
  else if((m=file.match(/^tanks_crate([A-Z][a-z]+)\.png$/)))add(file,'Caisse · '+({Ammo:'munitions',Armor:'blindage',Repair:'réparation',Wood:'bois'})[m[1]],'Props');
  else if((m=file.match(/^tank_arrow(Empty|Full)\.png$/)))add(file,'Flèche de visée · '+(m[1]==='Full'?'pleine':'vide'),'UI');
 }
 add('tank_explosion1.png','Explosion','Effects','prop',{explode:list.filter(f=>/^tank_explosion\d+\.png$/.test(f)).sort(byNumber)});
 add('tanks_mineOff.png','Mine','Props','prop',{arm:['tanks_mineOff.png','tanks_mineOn.png','tanks_minePressed.png']});
 return entries;
}

function medieval(files){
 const groups={Unit:['Unité médiévale','Characters','actor'],Structure:['Bâtiment médiéval','Buildings','prop'],Environment:['Décor médiéval','Nature','prop'],Tile:['Tuile médiévale','Terrain','prop']};
 return Object.entries(groups).flatMap(([group,[label,category,kind]])=>[...files[group]].sort(byNumber).map(file=>({group,file,name:label+' '+file.match(/_(\d+)\.png$/)[1],category,kind})));
}

// Names follow what each numbered tile shows on the pack's own sheet.
const FISH=[[1,9,'Sable clair','Terrain'],[10,17,'Algue rose','Nature'],[18,18,'Sable clair · coquillage','Terrain'],[19,19,'Sable clair · étoile de mer','Terrain'],[20,27,'Sable clair','Terrain'],[28,35,'Algue verte','Nature'],[36,45,'Sable brun','Terrain'],[46,47,'Corail orange','Nature'],[48,49,'Herbe marine','Nature'],[50,51,'Corail orange','Nature'],[52,53,'Herbe marine','Nature'],[54,54,'Sable brun · coquillage','Terrain'],[55,55,'Sable brun · étoile de mer','Terrain'],[56,63,'Sable brun','Terrain'],[64,67,'Algue bleue','Nature'],[68,69,'Corail bleu','Nature'],[70,71,'Herbe marine bleue','Nature'],[72,73,'Poisson vert','Monsters'],[74,75,'Poisson rose','Monsters'],[76,77,'Poisson bleu','Monsters'],[78,79,'Poisson rouge','Monsters'],[80,81,'Poisson orange','Monsters'],[82,85,'Rocher','Props'],[86,87,'Bloc de glace','Props'],[88,89,'Eau','Terrain'],[90,99,'Squelette de poisson','Monsters'],[100,101,'Poisson-globe','Monsters'],[102,107,'Anguille · segment','Monsters'],[108,117,'Chiffre','UI'],[118,122,'Symbole','UI'],[123,125,'Bulle','Effects'],[126,126,'Sable clair','Terrain']];
function fish(files){
 const symbols=['%','$',':','+','.'],seen={};
 return [...files['']].sort(byNumber).map(file=>{
  const n=Number(file.match(/_(\d+)\.png$/)[1]),row=FISH.find(([a,b])=>n>=a&&n<=b);
  if(!row)throw Error('Tuile de poisson non classée : '+file);
  const [,, label,category]=row;let name;
  if(label==='Chiffre')name='Chiffre '+(n-108);
  else if(label==='Symbole')name='Symbole '+symbols[n-118];
  else if(label.includes(' · '))name=label;
  else{seen[label]=(seen[label]||0)+1;name=label+' '+pad(seen[label])}
  return {group:'',file,name,category,kind:category==='Monsters'?'actor':'prop'};
 });
}

const ANIMALS={bear:'Ours',buffalo:'Buffle',chick:'Poussin',chicken:'Poule',cow:'Vache',crocodile:'Crocodile',dog:'Chien',duck:'Canard',elephant:'Éléphant',frog:'Grenouille',giraffe:'Girafe',goat:'Chèvre',gorilla:'Gorille',hippo:'Hippopotame',horse:'Cheval',monkey:'Singe',moose:'Élan',narwhal:'Narval',owl:'Hibou',panda:'Panda',parrot:'Perroquet',penguin:'Manchot',pig:'Cochon',rabbit:'Lapin',rhino:'Rhinocéros',sloth:'Paresseux',snake:'Serpent',walrus:'Morse',whale:'Baleine',zebra:'Zèbre'};
function animals(files){return [...files['']].sort().map(file=>{const key=file.replace(/\.png$/,'');if(!ANIMALS[key])throw Error('Animal inconnu : '+file);return {group:'',file,name:ANIMALS[key],category:'Animals',kind:'actor'}})}

export const PACKS=[
 {id:'space-shooter-redux',name:'Space Shooter Redux',source:'spaceshooter',png:'PNG',groups:['','Enemies','Lasers','Meteors','Power-ups','Effects','Damage','UI'],build:spaceShooter},
 {id:'platformer-characters',name:'Platformer Characters',source:'kenney_platformercharacters',png:'PNG',groups:['Adventurer','Female','Player','Soldier','Zombie'],sub:'Poses',build:platformerCharacters},
 {id:'jumper-pack',name:'Jumper Pack',source:'jumperpack_kenney',png:'PNG',groups:['Players','Enemies','Environment','HUD','Items','Particles','Background'],build:jumper},
 {id:'tanks',name:'Tanks',source:'kenney_tankspack',png:'PNG/Default size',groups:[''],build:tanks},
 {id:'medieval-rts',name:'Medieval RTS',source:'kenney_medievalrtspack',png:'PNG/Default size',groups:['Unit','Structure','Environment','Tile'],build:medieval},
 {id:'fish-pack',name:'Fish Pack',source:'kenney_fishpack',png:'PNG/Default size',groups:[''],build:fish},
 {id:'animal-pack-redux',name:'Animal Pack Redux',source:'kenney_animalpackredux',png:'PNG/Round',groups:[''],build:animals}
];

const slug=value=>value.replace(/\.png$/,'').replace(/([a-z])([A-Z])/g,'$1-$2').replace(/[^A-Za-z0-9]+/g,'-').replace(/^-|-$/g,'').toLowerCase();

export async function importPacks(sourceRoot){
 const manifestPath=path.join(kenney,'sprites.json'),ids=new Set(PACKS.map(p=>p.id));
 const kept=JSON.parse(await readFile(manifestPath,'utf8')).filter(a=>!ids.has(a.pack)),added=[];let copied=0;
 for(const pack of PACKS){
  const from=path.join(sourceRoot,pack.source),to=path.join(kenney,pack.id),files={};
  const licence=(await readdir(from)).find(f=>/^licen[cs]e\.txt$/i.test(f));
  if(!licence)throw Error('Licence absente : '+pack.source);
  const text=await readFile(path.join(from,licence),'utf8');
  if(!/creativecommons\.org\/publicdomain\/zero\/1\.0/.test(text))throw Error('Licence CC0 non confirmée : '+pack.source);
  await mkdir(to,{recursive:true});await copyFile(path.join(from,licence),path.join(to,'LICENSE.txt'));
  const dirOf=group=>path.join(from,pack.png,group,pack.sub||'');
  for(const group of pack.groups)files[group]=(await readdir(dirOf(group),{withFileTypes:true})).filter(e=>e.isFile()&&/^[A-Za-z0-9_]+\.png$/.test(e.name)).map(e=>e.name);
  const used=new Set();
  for(const entry of pack.build(files)){
   const frames=entry.frames||null,needed=[entry.file,...Object.values(frames||{}).flat()];
   const rel=file=>'./assets/free/kenney/'+pack.id+'/'+(entry.group?entry.group+'/':'')+file;
   for(const file of needed){
    const key=entry.group+'/'+file;if(used.has(key))continue;
    await access(path.join(dirOf(entry.group),file));
    await mkdir(path.join(to,entry.group),{recursive:true});await copyFile(path.join(dirOf(entry.group),file),path.join(to,entry.group,file));used.add(key);copied++;
   }
   const raw=await readFile(path.join(to,entry.group,entry.file));
   if(raw.toString('hex',0,8)!=='89504e470d0a1a0a')throw Error('PNG invalide : '+entry.file);
   const record={id:'free-'+pack.id+'-'+slug((entry.group?entry.group+'-':'')+entry.file),name:entry.name,category:entry.category,kind:entry.kind,width:raw.readUInt32BE(16),height:raw.readUInt32BE(20),hp:entry.kind==='actor'?100:1,animation:'idle',sourceType:'png',spriteUrl:rel(entry.file),pixelArt:false,license:LICENSE,author:'Kenney',pack:pack.id,packName:pack.name,sourceUrl:'https://kenney.nl/assets/'+pack.id,sha256:createHash('sha256').update(raw).digest('hex')};
   if(frames)record.frames=Object.fromEntries(Object.entries(frames).map(([clip,list])=>[clip,list.map(rel)]));
   added.push(record);
  }
 }
 const all=[...kept,...added];
 if(new Set(all.map(a=>a.id)).size!==all.length)throw Error('Identifiants en double dans le catalogue.');
 await writeFile(manifestPath,JSON.stringify(all,null,2)+'\n');
 return {kept:kept.length,added:added.length,copied};
}

if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 if(!process.argv[2])throw Error('Indique le dossier des packs Kenney extraits.');
 console.log(await importPacks(path.resolve(process.argv[2])));
}
