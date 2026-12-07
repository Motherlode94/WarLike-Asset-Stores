import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,stat,readdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {isSpriteAsset,isAnimated,frameCount,clipsOf,filterSprites,searchText} from '../sprite-catalog.js';
import {isSheet,isAtlas,sheetClips,cellRect,cellBackground,storedZip,crc32,engineSheetZip,safeSheetJsonPath,recolorPixels,variantSheetJson} from '../sprite-sheet.js';

const root=new URL('../',import.meta.url);
const read=path=>readFile(new URL(path.replace(/^\.\//,''),root));
const json=async path=>JSON.parse(await read(path));
const pngSize=bytes=>{assert.deepEqual([...bytes.subarray(0,8)],[137,80,78,71,13,10,26,10],'PNG signature');return {width:bytes.readUInt32BE(16),height:bytes.readUInt32BE(20),colorType:bytes[25]}};

// Same limits as WarLike Engine's js/core/animated-sprites.js (animatedSpriteComponent / animatedSpriteCell).
function engineAccepts(doc){
 assert.equal(doc.schema,'warlike.animated.sprites.v1');
 assert.ok(doc.cell.width>=1&&doc.cell.width<=4096&&doc.cell.height>=1&&doc.cell.height<=4096);
 const clips=doc.spriteAnimation2d.clips;assert.ok(clips.length>=1&&clips.length<=64);
 const names=new Set();
 for(const c of clips){
  const {columns,rows,sequence,durations}=c.grid;
  assert.ok(Number.isInteger(columns)&&Number.isInteger(rows)&&columns*rows<=4096,c.name);
  assert.ok(sequence.length>=1&&sequence.length<=256&&sequence.every(k=>Number.isInteger(k)&&k>=0&&k<columns*rows),c.name);
  assert.equal(durations.length,sequence.length);assert.ok(c.fps>=.1&&c.fps<=120);
  assert.ok(!names.has(c.name),'unique clip '+c.name);names.add(c.name);
 }
 assert.ok(names.has(doc.spriteAnimation2d.activeClip));
 return names;
}

// Engine's reader of uncompressed zips (copied from js/core/animated-sprites.js, storedZipFiles).
function storedZipFiles(bytes){
 const data=bytes,view=new DataView(data.buffer,data.byteOffset,data.byteLength),out=new Map(),decoder=new TextDecoder();
 let end=-1;for(let i=data.length-22;i>=Math.max(0,data.length-65557);i--)if(view.getUint32(i,true)===0x06054b50){end=i;break}
 if(end<0)throw Error('Archive zip illisible.');
 const count=view.getUint16(end+10,true);let p=view.getUint32(end+16,true);
 for(let n=0;n<count&&n<512;n++){
  if(view.getUint32(p,true)!==0x02014b50)throw Error('Archive zip illisible.');
  const method=view.getUint16(p+10,true),size=view.getUint32(p+20,true),nameLength=view.getUint16(p+28,true),extra=view.getUint16(p+30,true),comment=view.getUint16(p+32,true),local=view.getUint32(p+42,true);
  const name=decoder.decode(data.subarray(p+46,p+46+nameLength));p+=46+nameLength+extra+comment;
  if(method!==0){out.set(name,null);continue}
  const start=local+30+view.getUint16(local+26,true)+view.getUint16(local+28,true);
  out.set(name,data.subarray(start,start+size));
 }
 return out;
}

// Every collection folder present (each collection arrives in its own pull request; the build writes the index).
const base='./assets/free/warlike-originals-2d/';
const folders=(await readdir(new URL(base.slice(2),root),{withFileTypes:true})).filter(e=>e.isDirectory()).map(e=>e.name).sort();
const collections=await Promise.all(folders.map(async id=>({id,info:await json(base+id+'/collection.json'),assets:await json(base+id+'/sprites.json'),preview:base+id+'/preview.png'})));
const all=collections.flatMap(c=>c.assets);
const has=id=>collections.some(c=>c.id===id);

test('each collection folder has a real manifest, a description and its files',async()=>{
 assert.ok(collections.length>=1);
 for(const c of collections){
  assert.equal(c.info.schema,'warlike.originals.collection.v1');assert.equal(c.info.id,c.id);assert.equal(c.assets.length,c.info.assetCount,c.id);assert.ok(c.assets.length>0);
  for(const f of c.info.files)assert.ok((await stat(new URL((base+c.id+'/'+f).slice(2),root))).size>0,c.id+'/'+f);
 }
 assert.equal(new Set(all.map(a=>a.id)).size,all.length,'stable unique ids');
});

test('every asset is a valid Store sprite whose PNG exists with the declared size and checksum',async()=>{
 for(const a of all){
  assert.ok(isSpriteAsset(a),a.id);assert.match(a.id,/^free-wlo2d-[a-z0-9-]+$/);
  assert.equal(a.license,'CC0-1.0');assert.equal(a.author,'WarLike Originals');
  const bytes=await read(a.spriteUrl),size=pngSize(bytes);
  assert.equal(size.width,a.width,a.id);assert.equal(size.height,a.height,a.id);assert.ok([2,3,6].includes(size.colorType),'PNG colour type');if(a.sheet)assert.equal(size.colorType===2,false,a.id+' keeps transparency');
  assert.equal(createHash('sha256').update(bytes).digest('hex'),a.sha256,a.id);
  assert.ok(bytes.length<=1024*1024,a.id+' fits the 1 MB Engine import limit');
 }
});

test('animated sheets follow warlike.animated.sprites.v1 and match their PNG grid',async()=>{
 const sheets=all.filter(isSheet);assert.ok(sheets.length>=1);
 for(const a of sheets){
  assert.ok(safeSheetJsonPath(a.sheet.json),a.id);
  const doc=await json(a.sheet.json),names=engineAccepts(doc);
  assert.equal(doc.image,a.spriteUrl.split('/').at(-1));
  assert.equal(a.width,doc.cell.width*a.sheet.columns);assert.equal(a.height,doc.cell.height*a.sheet.rows);
  assert.deepEqual([...names].sort(),Object.keys(a.sheet.clips).sort());
  assert.ok(isAnimated(a)&&frameCount(a)>=5,a.id);
  assert.ok(a.sheet.pivot.x>=0&&a.sheet.pivot.x<=1&&a.sheet.pivot.y>=0&&a.sheet.pivot.y<=1,a.id);
  assert.equal(doc.warlikeOriginals.id,a.id);
 }
});

test('humanoids carry the full animation set; soldiers can stow, climb, interact and drop the weapon',async()=>{
 const base=['idle','walk','run','sprint','jump','fall','land','crouch','interact','climb','hit','death','emote_happy','emote_angry','emote_sad','emote_afraid','talk'];
 for(const a of all.filter(a=>a.kind==='actor'&&a.perspective==='side'&&a.category==='Characters')){
  for(const clip of base)assert.ok(a.sheet.clips[clip],a.id+' '+clip);
 }
 if(!has('military'))return;
 const soldiers=all.filter(a=>a.category==='Characters'&&a.tags?.includes('militaire')&&a.id.startsWith('free-wlo2d-military-'));assert.equal(soldiers.length,7*15+7*4);
 for(const s of soldiers){
  for(const clip of ['stow','unstow','idle_unarmed','walk_unarmed'].filter(()=>!s.id.includes('logisticien')))assert.ok(s.sheet.clips[clip],s.id+' '+clip);
  if(!/logisticien|sapeur/.test(s.id))for(const clip of ['aim','attack'])assert.ok(s.sheet.clips[clip],s.id+' '+clip);
 }
 assert.equal(new Set(soldiers.map(s=>s.faction)).size,7);
 assert.deepEqual(new Set(soldiers.map(s=>s.variant)),new Set(['signature','foret','desert','urbain','hiver']));
});

test('civil population is diverse: heights, professions and no duplicate sheets',{skip:!has('population')},()=>{
 const people=collections.find(c=>c.id==='population').assets;
 assert.ok(people.length>=29);
 assert.equal(new Set(people.map(p=>p.sha256)).size,people.length);
 const heights=people.map(p=>p.realSizeMeters);assert.ok(Math.min(...heights)<1.3&&Math.max(...heights)>1.8);
 assert.ok(new Set(people.map(p=>p.family)).size>=10);
});

test('catalogue rules understand sheets: clips, search and cell geometry',{skip:!has('population')},()=>{
 const s=all.find(a=>a.id==='free-wlo2d-population-pompier');assert.ok(s);
 assert.ok(clipsOf(s).some(([name,cells])=>name==='walk'&&cells.length===8));
 assert.ok(searchText(s).includes('secours'));
 assert.ok(filterSprites(all,{q:'pompier'}).some(a=>a.id.endsWith('pompier')));
 assert.deepEqual(cellRect(s,9),{x:144,y:144,width:144,height:144});
 assert.equal(cellBackground(s,0).position,'0% 0%');
 assert.equal(sheetClips({sheet:{columns:2,rows:1,cell:{width:4,height:4},clips:{a:{sequence:[0,5]}}}}).length,0,'out-of-grid cells rejected');
});

test('the Engine zip is read back by Engine\'s own stored-zip reader, byte for byte',{skip:!has('population')},async()=>{
 assert.equal(crc32(new TextEncoder().encode('123456789')),0xcbf43926);
 const s=all.find(a=>a.id==='free-wlo2d-population-pompier');
 const fetcher=async path=>{const bytes=await read(path);return {ok:true,arrayBuffer:async()=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.length)}};
 const {filename,bytes}=await engineSheetZip(s,{fetcher});
 assert.equal(filename,'pompier.zip');
 const files=storedZipFiles(bytes);
 assert.deepEqual([...files.keys()],['pompier.png','pompier.sprites.json']);
 assert.deepEqual(Buffer.from(files.get('pompier.png')),await read(s.spriteUrl));
 engineAccepts(JSON.parse(new TextDecoder().decode(files.get('pompier.sprites.json'))));
 assert.throws(()=>storedZipFiles(storedZip([]).subarray(0,10)));
});

test('material masks match their sheet and recolouring keeps the shading',async()=>{
 const withMat=all.filter(a=>a.materials);
 for(const a of withMat){
  const m=pngSize(await read(a.materials.mask));assert.equal(m.width,a.width,a.id);assert.equal(m.height,a.height,a.id);
  assert.ok(a.materials.slots.length>=1&&a.materials.slots.length<=3,a.id+' 1 to 3 material slots');assert.ok(a.materials.slots.every(s=>/^#[0-9a-f]{6}$/i.test(s.default)),a.id);
 }
 const base=new Uint8ClampedArray([100,100,100,255, 60,60,60,255, 10,200,10,255]),mask=new Uint8ClampedArray([255,0,0,255, 255,0,0,255, 0,0,0,0]);
 const out=recolorPixels(base,mask,[{default:'#646464'},{default:'#000000'},{default:'#000000'}],['#ff0000',null,null]);
 assert.deepEqual([...out.subarray(0,3)],[255,0,0],'reference grey becomes the chosen colour');
 assert.ok(out[4]<out[0]&&out[5]===0,'a darker pixel stays darker');assert.deepEqual([...out.subarray(8,11)],[10,200,10],'pixels outside the mask are untouched');
 const v=variantSheetJson({schema:'warlike.animated.sprites.v1',image:'a.png',warlikeOriginals:{id:'x'}},{suffix:'rouge',colors:['#ff0000']});
 assert.equal(v.json.image,'a-rouge.png');assert.equal(v.json.warlikeOriginals.variantOf,'x');
});

test('the 2D page loads the collections index and offers the Engine zip and the materials panel',async()=>{
 const html=String(await read('./2d.html'));assert.match(html,/id="spriteMaterials"/);assert.match(html,/id="spriteVariantZip"/);
 assert.match(html,/warlike-originals-2d\/index\.json/);assert.match(html,/id="spriteEngineZip"/);
 const preview=String(await read('./sprite-preview.js'));assert.match(preview,/engineSheetZip/);
 for(const c of collections)assert.ok((await stat(new URL(c.preview.replace(/^\.\//,''),root))).size>0);
 const build=String(await read('./scripts/build-store.mjs'));assert.match(build,/warlike\.originals\.2d\.index\.v1/);
});

test('sprite sockets (hand, head, body, light) follow every frame, lights are separate assets with Light 2D presets',async()=>{
 const withSockets=all.filter(a=>a.sockets);
 for(const a of withSockets){
  const doc=await json(a.sheet.json);
  for(const name of Object.keys(a.sockets)){
   for(const [clip,cells] of Object.entries(a.sheet.clips)){
    const frames=doc.sockets[name].clips[clip];assert.equal(frames?.length,cells.sequence.length,a.id+' '+name+' '+clip+': one entry per frame');
    for(const f of frames.filter(Boolean))assert.ok(Number.isFinite(f.x)&&Number.isFinite(f.y)&&Number.isFinite(f.angle)&&f.x>=-48&&f.x<=doc.cell.width+48&&f.y>=-48&&f.y<=doc.cell.height+48,a.id+' '+name+' near its cell (a swimming arm may reach past the edge)');
   }
  }
 }
 for(const a of all.filter(a=>a.light2dPreset)){const l=a.light2dPreset.light2d;assert.equal(l.lightType,'spot');assert.ok(l.outerRadius>0&&l.outerAngle>=l.innerAngle&&l.outerAngle<=360&&/^#[0-9a-f]{6}$/.test(l.color))}
 // STORE: civilians and soldiers carry hands, head, chest (body), back, hip and equipment points; IDs unchanged.
 for(const cid of ['population','military'])if(collections.some(c=>c.id===cid)){
  const people=all.filter(a=>a.id.startsWith('free-wlo2d-'+cid+'-')&&a.sheet?.clips);
  assert.ok(people.length&&people.every(a=>a.sockets),cid+': every animated character has sockets');
  for(const a of people)for(const n of ['hand','hand_far','head','body','back','hip'])assert.ok(a.sockets[n],a.id+' '+n);
 }
 if(collections.some(c=>c.id==='military')){
  const rifle=all.filter(a=>a.id.startsWith('free-wlo2d-military-')&&a.sockets?.muzzle);assert.ok(rifle.length>50,'armed soldiers have a muzzle point');
  // The muzzle follows the weapon where it is: on the back while climbing (pointing up), on the ground after death.
  for(const a of rifle.filter(a=>a.sheet.clips.climb&&a.sheet.clips.death).slice(0,12)){const d=await json(a.sheet.json),m=d.sockets.muzzle.clips;
   assert.ok(m.climb.filter(Boolean).every(f=>f.angle<-60),a.id+' climb: stowed muzzle points up');
   const last=m.death.at(-1);assert.ok(last&&last.y>d.cell.height*.6,a.id+' death: the dropped weapon lies low');}
 }
 if(collections.some(c=>c.id==='the-unseen')){
  const hero=all.find(a=>a.id.endsWith('the-unseen-enqueteuse'));assert.deepEqual(Object.keys(hero.sockets).sort(),['body','hand','head','light']);
  assert.equal(hero.light2dPreset.socket2d.rotationOffset,90,'a Light 2D shines along its up axis');
  assert.ok(all.some(a=>a.kind==='light'&&a.id.endsWith('faisceau-torche')&&a.sheet.clips.on&&a.sheet.clips.off),'the beam is its own asset with on / off');
  const ghost=all.find(a=>a.id.endsWith('the-unseen-spectre'));assert.ok(new Set(ghost.sheet.clips.idle.durations).size>2,'irregular rhythm');
 }
});

test('WAR MILITARY COLLECTION — infantry roles: 7 roles × 7 factions, their clips, crew weapons and the parachute',{skip:!has('infantry')},async()=>{
 const roles=['recrue','grenadier','mitrailleur-lourd','mortier','ingenieur','operateur-drone','parachutiste'];
 const people=all.filter(a=>a.id.startsWith('free-wlo2d-infantry-')&&a.kind==='actor');
 assert.equal(people.length,49);assert.equal(new Set(people.map(a=>a.faction)).size,7);
 for(const r of roles)assert.equal(people.filter(a=>a.id.endsWith('-'+r)).length,7,r);
 const clip=(r,c)=>people.filter(a=>a.id.endsWith('-'+r)).every(a=>a.sheet.clips[c]);
 for(const c of ['idle','walk','run','climb','interact','stow','death'])for(const r of roles)assert.ok(clip(r,c),r+' '+c);
 assert.ok(clip('grenadier','attack_gl'));
 for(const c of ['deploy','pack','idle_deployed','attack_deployed'])assert.ok(clip('mitrailleur-lourd',c)&&clip('mortier',c),c);
 assert.ok(!clip('mortier','aim'),'the mortar is only fired set up on the ground');
 assert.ok(clip('ingenieur','repair'));assert.ok(clip('operateur-drone','drone_control')&&clip('operateur-drone','drone_launch'));
 for(const c of ['freefall','parachute','parachute_land'])assert.ok(clip('parachutiste',c),c);
 for(const a of people){
  const d=await json(a.sheet.json);engineAccepts(d);
  assert.ok(a.materials&&a.sockets.hand&&a.sockets.head&&a.sockets.back,a.id+' materials and sockets');
  if(a.id.endsWith('-grenadier'))assert.ok(d.sockets.muzzle_gl.clips.attack_gl.every(Boolean),'grenade launcher muzzle on every frame');
  if(/-(mitrailleur-lourd|mortier)$/.test(a.id))assert.ok(d.sockets.muzzle.clips.attack_deployed.every(Boolean),a.id+' muzzle of the deployed weapon');
  if(a.id.endsWith('-parachutiste'))assert.ok(d.sockets.risers.clips.parachute.every(Boolean),'risers socket while under canopy');
  if(a.id.endsWith('-mitrailleur-lourd'))for(const [clip,frames] of Object.entries(d.sockets.muzzle.clips))for(const f of frames.filter(Boolean))
   assert.ok(f.x>=0&&f.x<=d.cell.width-2&&f.y>=0&&f.y<=d.cell.height,a.id+' '+clip+': the machine gun stays inside its cell ('+f.x+', '+f.y+')');
 }
 const canopy=all.find(a=>a.id==='free-wlo2d-infantry-parachute');assert.ok(canopy?.sheet.clips.deploy&&canopy.sheet.clips.open&&canopy.sheet.clips.collapse);
 assert.equal(canopy.materials.slots[0].id,'fabric');
});

test('WAR MILITARY COLLECTION — armour and land vehicles from above: the 17 missing vehicles, states, turrets, faction paints',{skip:!has('armor-topdown')},async()=>{
 const list=all.filter(a=>a.id.startsWith('free-wlo2d-armor-topdown-'));const vehicles=list.filter(a=>a.kind==='vehicle'),parts=list.filter(a=>a.kind==='part');
 assert.equal(vehicles.length,17);
 for(const slug of ['char-combat-principal','chasseur-de-chars','vci-roues','vtt-chenille','blinde-amphibie','blinde-commandement','blinde-genie','jeep-militaire','jeep-blindee','pickup-militaire','vehicule-tactique-leger','mrap','moto-militaire','quad-militaire','camion-ravitaillement','ambulance-militaire','camion-atelier'])
  assert.ok(vehicles.some(v=>v.id.endsWith('-'+slug)),slug);
 for(const v of vehicles){
  const d=await json(v.sheet.json);engineAccepts(d);
  for(const c of ['idle','move','idle_damaged','move_damaged','destroyed'])assert.ok(v.sheet.clips[c],v.id+' '+c);
  assert.equal(v.perspective,'topdown');assert.equal(v.materials.slots.length,3);assert.equal(Object.keys(v.factionPaints).length,7);
  for(const p of v.parts||[]){const part=parts.find(x=>x.id===p.id);assert.ok(part?.sheet.clips.attack&&Number.isFinite(p.mount.x),p.id)}
 }
 assert.equal(parts.length,vehicles.filter(v=>v.parts).length,'one turret sheet per turreted vehicle');
 assert.equal(vehicles.find(v=>v.id.endsWith('chasseur-de-chars')).parts[0].mount.traverseDegrees,24,'the casemate gun has a narrow traverse');
});

test('WAR MILITARY COLLECTION — artillery, air defence and surveillance from above: the 13 missing systems',{skip:!has('artillery-topdown')},async()=>{
 const list=all.filter(a=>a.id.startsWith('free-wlo2d-artillery-topdown-'));const vehicles=list.filter(a=>a.kind==='vehicle'),parts=list.filter(a=>a.kind==='part');
 const slugs=['mortier-leger','mortier-lourd','mortier-automoteur','canon-tracte','obusier-tracte','artillerie-camion','canon-aa-fixe','canon-aa-mobile','sol-air-courte-portee','sol-air-moyenne-portee','sol-air-longue-portee','radar-mobile','guerre-electronique'];
 assert.equal(vehicles.length,slugs.length);for(const s of slugs)assert.ok(vehicles.some(v=>v.id.endsWith('-'+s)),s);
 for(const v of vehicles){const d=await json(v.sheet.json);engineAccepts(d);for(const c of ['idle','move','idle_damaged','move_damaged','destroyed'])assert.ok(v.sheet.clips[c],v.id+' '+c);assert.equal(Object.keys(v.factionPaints).length,7)}
 for(const p of parts){const d=await json(p.sheet.json);engineAccepts(d);assert.ok(p.sheet.clips.attack,p.id)}
 for(const s of ['radar-mobile','sol-air-courte-portee'])assert.ok(parts.find(p=>p.id.includes(s)).sheet.clips.radar,s+': the radar turns');
 for(const s of ['canon-tracte','obusier-tracte'])assert.equal(vehicles.find(v=>v.id.endsWith(s)).parts[0].mount.travelRotation,180,s);
});

test('WAR MILITARY COLLECTION — helicopters, aircraft and drones from above: the 24 missing types, rotors and radome as parts',{skip:!has('aircraft-topdown')},async()=>{
 const list=all.filter(a=>a.id.startsWith('free-wlo2d-aircraft-topdown-'));const vehicles=list.filter(a=>a.kind==='vehicle'),parts=list.filter(a=>a.kind==='part');
 assert.equal(vehicles.length,24);
 for(const v of vehicles){const d=await json(v.sheet.json);engineAccepts(d);for(const c of ['idle','move','idle_damaged','move_damaged','destroyed'])assert.ok(v.sheet.clips[c],v.id+' '+c);
  assert.ok((await read(v.spriteUrl)).length<=1048576,v.id+' fits the 1 MB Engine import limit');assert.ok(d.cell.width<=2048&&d.cell.height<=2048,v.id+' cell size');
  const ppm=d.warlikeOriginals.pixelsPerMeter;assert.ok(ppm===32||ppm===16,v.id);if(Math.max(v.realSizeMeters,...[])>32)assert.equal(ppm,16)}
 const heavy=vehicles.find(v=>v.id.endsWith('helico-transport-lourd'));assert.equal(heavy.parts.length,2,'tandem rotors');assert.ok(heavy.parts[0].mount.x>0&&heavy.parts[1].mount.x<0);
 const tilt=vehicles.find(v=>v.id.endsWith('convertible'));assert.ok(tilt.parts[0].mount.y<0&&tilt.parts[1].mount.y>0,'proprotors at the wing tips');
 for(const p of parts.filter(p=>p.id.includes('rotor')))assert.ok(p.sheet.clips.spin,p.id);
 assert.ok(parts.find(p=>p.id.endsWith('radome')).sheet.clips.radar,'the AWACS radome turns');
});

test('WAR MILITARY COLLECTION — naval forces and ground robots from above: the 17 missing units',{skip:!has('naval-topdown')||!has('robots-topdown')},async()=>{
 const pick=cid=>all.filter(a=>a.id.startsWith('free-wlo2d-'+cid+'-'));const ships=pick('naval-topdown').filter(a=>a.kind==='vehicle'),robots=pick('robots-topdown').filter(a=>a.kind==='vehicle');
 assert.equal(ships.length,9);assert.equal(robots.length,8);
 for(const v of [...ships,...robots]){const d=await json(v.sheet.json);engineAccepts(d);for(const c of ['idle','move','idle_damaged','move_damaged','destroyed'])assert.ok(v.sheet.clips[c],v.id+' '+c);
  assert.ok(d.cell.width<=2048&&d.cell.height<=2048,v.id);const ppm=d.warlikeOriginals.pixelsPerMeter;assert.ok([32,16,8,4].includes(ppm),v.id);
  assert.ok(Math.abs(ppm*v.realSizeMeters-v.collider.width)<1,v.id+': collider = real length at the sheet scale')}
 const carrier=ships.find(v=>v.id.endsWith('porte-avions'));assert.equal((await json(carrier.sheet.json)).warlikeOriginals.pixelsPerMeter,4,'a 330 m carrier at 4 px = 1 m');
 assert.equal(ships.find(v=>v.id.endsWith('croiseur')).parts.length,2,'cruiser: fore and aft guns');
 const eod=pick('robots-topdown').find(a=>a.id.endsWith('robot-deminage-bras'));assert.ok(eod.sheet.clips.attack,'the EOD arm reaches and grips');
 assert.ok(robots.find(v=>v.id.endsWith('robot-combat')).parts[0].id.endsWith('tourelle'));
});

test('WAR MILITARY COLLECTION — MIL.07 isometric land vehicles: 50 machines × 5 states × 8 directions, turrets placed by socket',{skip:!has('vehicles-iso')},async()=>{
 const list=all.filter(a=>a.id.startsWith('free-wlo2d-vehicles-iso-'));const vehicles=list.filter(a=>a.kind==='vehicle'),parts=list.filter(a=>a.kind==='part');
 const dirs=['e','se','s','sw','w','nw','n','ne'];
 assert.equal(vehicles.length,50);assert.equal(parts.length,34);
 const ids=new Set(all.map(a=>a.id));
 for(const v of vehicles){
  assert.ok(ids.has(v.topdown),v.id+': same machine as '+v.topdown);
  const d=await json(v.sheet.json),names=engineAccepts(d);assert.equal(names.size,40,v.id+': 5 states × 8 directions');
  for(const c of ['idle','move','idle_damaged','move_damaged','destroyed'])for(const dir of dirs)assert.ok(names.has(c+'_'+dir),v.id+' '+c+'_'+dir);
  assert.deepEqual(v.directions,dirs);assert.equal(v.perspective,'iso');assert.equal(Object.keys(v.factionPaints).length,7);assert.ok(v.materials,v.id+' materials');
  assert.ok((await read(v.spriteUrl)).length<=1048576,v.id+' under 1 MB');assert.equal(d.warlikeOriginals.pixelsPerMeter,32);
  assert.ok(d.sockets.exhaust.clips.move_se.every(Boolean),v.id+' exhaust socket');
  for(const p of v.parts||[]){
   const part=parts.find(x=>x.id===p.id);assert.ok(part,p.id);assert.equal(part.mount.relativeTo,v.id);
   const sock=d.sockets[p.mount.socket];assert.ok(sock,v.id+' has the socket '+p.mount.socket);
   for(const dir of dirs){assert.ok(sock.clips['move_'+dir].every(f=>f&&f.x>=0&&f.x<=d.cell.width&&f.y>=0&&f.y<=d.cell.height),v.id+' mount inside the cell '+dir);assert.ok(p.mount.byDirection[dir],dir)}
  }
 }
 for(const p of parts){const d=await json(p.sheet.json),names=engineAccepts(d);assert.deepEqual(p.sheet.pivot,{x:0.5,y:0.5},p.id+': turret ring at the cell centre (Engine attaches by the centre)');
  for(const c of ['idle','attack','idle_damaged','destroyed'])for(const dir of dirs)assert.ok(names.has(c+'_'+dir),p.id+' '+c+'_'+dir);
  if(d.sockets?.muzzle)for(const [clip,frames] of Object.entries(d.sockets.muzzle.clips))for(const f of frames)assert.ok(f.x>=0&&f.x<=d.cell.width&&f.y>=0&&f.y<=d.cell.height,p.id+' '+clip+' muzzle inside the cell')}
 const mbt=parts.find(p=>p.id.endsWith('char-combat-principal-tourelle'));assert.ok((await json(mbt.sheet.json)).sockets.muzzle.clips.attack_ne.length===4);
 assert.ok(parts.find(p=>p.id.endsWith('radar-mobile-antenne')).sheet.clips.radar_s,'the radar turns in 2.5D too');
 for(const s of ['canon-tracte','obusier-tracte'])assert.equal(vehicles.find(v=>v.id.endsWith(s)).parts[0].mount.travelRotation,180,s);
});
