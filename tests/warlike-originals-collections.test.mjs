import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync,readdirSync,statSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {toStoreAsset} from '../catalog-bundled.js';
import {recommendedGenres} from '../genre-relevance.js';
const file=path=>new URL('../'+path.replace(/^\.\//,''),import.meta.url);
const all=JSON.parse(readFileSync(file('assets/free/warlike-originals/models.json'),'utf8'));
const of=prefix=>all.filter(m=>m.id.startsWith(prefix)),soldiers=of('warlike-originals-military-').filter(m=>m.category==='Characters'),weapons=of('warlike-originals-military-weapon-');
const creatures=of('warlike-originals-creature-').filter(m=>m.category==='Monsters'),props=of('warlike-originals-creature-prop-'),vehicles=of('warlike-originals-vehicle-').filter(m=>!m.variantOf),wrecks=of('warlike-originals-vehicle-').filter(m=>m.variantOf);
const mine=[...soldiers,...weapons,...creatures,...props,...vehicles,...wrecks];
const glb=url=>{const raw=readFileSync(file(url));assert.equal(raw.toString('ascii',0,4),'glTF',url);assert.equal(raw.readUInt32LE(8),raw.length,url);return JSON.parse(raw.toString('utf8',20,20+raw.readUInt32LE(12)).trim())};

test('the Engine-only WarLike Originals collections are in the Store: soldiers, creatures, armoured vehicles',()=>{
 assert.ok(soldiers.length>=112,'soldiers '+soldiers.length);assert.ok(weapons.length>=7);assert.ok(creatures.length>=36,'creatures '+creatures.length);assert.equal(vehicles.length,14);
 // Only what a Store card can use: no level-of-detail file, wreck, creature gear or camouflage duplicate (they stay in Engine).
 assert.equal(wrecks.length,0);assert.ok(props.every(m=>m.taxonomy.family==='weapon'));assert.ok(mine.every(m=>!m.lods));assert.ok(soldiers.every(m=>!/-(forest|desert|urban|winter)$/.test(m.id)));
 assert.equal(new Set(all.map(m=>m.id)).size,all.length,'unique ids in models.json');
 for(const m of mine){assert.equal(m.license,'CC0-1.0',m.id);assert.equal(m.original,true);assert.equal(m.author,'WarLike Originals');assert.ok(m.engineId?.startsWith('warlike-'),m.id+' names its Engine id');
  assert.ok(existsSync(file(m.url)),m.id+' file');assert.equal(statSync(file(m.url)).size,m.bytes,m.id+' size');assert.ok(m.bytes<25*1024*1024,m.id+' fits a Pages file');
  const png=readFileSync(file(m.thumbnailUrl));assert.equal(png.readUInt32BE(0),0x89504e47,m.id+' thumbnail');
  const card=toStoreAsset(m,'WarLike Originals');assert.ok(card?.url&&card.thumb,m.id+' makes a Store card');assert.equal(card.animationClips,m.animationClips.length);assert.ok(recommendedGenres(m).length>0,m.id+' is recommended for a genre');
  for(const lod of m.lods||[])assert.ok(existsSync(file(lod.url)),m.id+' LOD '+lod.level)}
});

test('the imported files are the real models: rigs, clips, independent parts, levels of detail',()=>{
 for(const m of soldiers.filter((_,i)=>i%11===0)){const doc=glb(m.url);assert.equal(doc.skins?.length,1,m.id);assert.ok(doc.nodes.some(n=>n.name==='mixamorig:Hips'),m.id);assert.deepEqual(doc.animations.map(a=>a.name),m.animationClips,m.id);
  for(const s of m.rig.sockets)assert.ok(doc.nodes.some(n=>n.name===s),m.id+' '+s);assert.ok(Object.keys(m.materialPalettes).length>=4,m.id+' camouflage palettes')}
 const armies=new Set(soldiers.map(m=>m.taxonomy.faction));assert.equal(armies.size,7);
 for(const m of creatures.filter((_,i)=>i%5===0)){const doc=glb(m.url);assert.equal(doc.skins?.length,1,m.id);assert.deepEqual(doc.animations.map(a=>a.name),m.animationClips,m.id)}
 for(const family of ['slime','goblin','skeleton'])assert.ok(creatures.some(m=>m.taxonomy.family===family),family);
 for(const m of vehicles){const doc=glb(m.url);assert.ok(!doc.skins,m.id+' is made of rigid nodes');for(const part of m.parts)assert.ok(doc.nodes.some(n=>n.name===part&&n.mesh!==undefined),m.id+' '+part);
  assert.deepEqual(doc.animations.map(a=>a.name),m.animationClips,m.id);
  assert.equal(Object.keys(m.materialPalettes).filter(k=>k.startsWith('faction · ')).length,7,m.id)}
});

test('the Store still fits Cloudflare Pages: the built site stays under the limit of r2-offload.json',()=>{
 // The build adds about a thousand generated and root files (the generated warlike-genre-packs folder among them):
 // count the committed assets and add them.
 const limit=JSON.parse(readFileSync(file('r2-offload.json'),'utf8')).maxPagesFiles,count=d=>{let n=0;for(const e of readdirSync(d,{withFileTypes:true}))n+=e.isDirectory()?(e.name==='warlike-genre-packs'?0:count(join(d,e.name))):1;return n};
 const assets=count(fileURLToPath(file('assets'))),BUILD_EXTRA=1001;assert.ok(assets+BUILD_EXTRA<=limit,assets+' files in assets + '+BUILD_EXTRA+' added by the build (measured with npm run build)', for a limit of '+limit);
});
