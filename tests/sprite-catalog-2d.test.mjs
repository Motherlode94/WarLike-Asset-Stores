import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {PACKS} from '../scripts/import-kenney-2d-packs.mjs';
import {normalize,isSpriteAsset,safeSpritePath,isAnimated,frameCount,filterSprites,sortSprites,categoryCounts,categoryLabel,CATEGORY_LABELS,CLIP_LABELS,packSummaries,readState,writeState,activeFilterCount,PAGE_SIZE} from '../sprite-catalog.js';

const root=new URL('../',import.meta.url);
const sprites=JSON.parse(await readFile(new URL('assets/free/kenney/sprites.json',root),'utf8'));
const ui=JSON.parse(await readFile(new URL('assets/free/kenney/ui.json',root),'utf8'));

test('the 2D catalogue keeps the earlier sprites and adds the seven Kenney packs',()=>{
 assert.equal(sprites.filter(a=>a.pack==='tiny-dungeon').length,63);
 assert.equal(sprites.filter(a=>a.pack==='platformer-art-deluxe').length,37);
 assert.equal(PACKS.length,7);
 for(const pack of PACKS)assert.ok(sprites.some(a=>a.pack===pack.id),pack.id);
 assert.equal(sprites.length,725);
 assert.equal(new Set([...sprites,...ui].map(a=>a.id)).size,sprites.length+ui.length);
});

test('every catalogue entry is a valid, safe sprite record with a known category',()=>{
 for(const asset of [...sprites,...ui]){
  assert.ok(isSpriteAsset(asset),asset.id);
  assert.ok(Object.hasOwn(CATEGORY_LABELS,asset.category),asset.id+' → '+asset.category);
  assert.match(asset.license,/^CC0-1\.0/,asset.id);
  assert.ok(asset.name.trim().length>1&&asset.name.length<=60,asset.id);
  for(const [clip,paths] of Object.entries(asset.frames||{})){
   assert.ok(Object.hasOwn(CLIP_LABELS,clip),asset.id+' → '+clip);
   for(const path of paths)assert.ok(safeSpritePath(path),path);
  }
 }
});

test('each listed PNG exists, matches its checksum and its recorded size',async()=>{
 const imported=new Set(PACKS.map(p=>p.id));
 for(const asset of sprites){
  const raw=await readFile(new URL(asset.spriteUrl.replace(/^\.\//,''),root));
  assert.equal(raw.toString('hex',0,8),'89504e470d0a1a0a',asset.id);
  // The two earlier packs record a display size; the imported packs record the real pixel size.
  if(imported.has(asset.pack)){assert.equal(raw.readUInt32BE(16),asset.width,asset.id);assert.equal(raw.readUInt32BE(20),asset.height,asset.id)}
  assert.equal(createHash('sha256').update(raw).digest('hex'),asset.sha256,asset.id);
  for(const path of Object.values(asset.frames||{}).flat()){
   const frame=await readFile(new URL(path.replace(/^\.\//,''),root));
   assert.equal(frame.toString('hex',0,8),'89504e470d0a1a0a',path);
  }
 }
});

test('each imported pack ships its CC0 licence and no file outside the catalogue',async()=>{
 for(const pack of PACKS){
  const dir=new URL('assets/free/kenney/'+pack.id+'/',root);
  assert.match(await readFile(new URL('LICENSE.txt',dir),'utf8'),/creativecommons\.org\/publicdomain\/zero\/1\.0/,pack.id);
  const listed=new Set(sprites.filter(a=>a.pack===pack.id).flatMap(a=>[a.spriteUrl,...Object.values(a.frames||{}).flat()]));
  const onDisk=(await readdir(dir,{recursive:true})).filter(f=>f.endsWith('.png')).map(f=>'./assets/free/kenney/'+pack.id+'/'+f.replaceAll('\\','/'));
  assert.deepEqual(onDisk.filter(f=>!listed.has(f)),[],pack.id);
  assert.equal(onDisk.length,listed.size,pack.id);
 }
});

test('search ignores accents and case and requires every word',()=>{
 assert.equal(normalize('  Épée  DORÉE! '),'epee doree');
 const ships=filterSprites(sprites,{q:'VAISSEAU joueur bleu'});
 assert.equal(ships.length,3);
 assert.ok(ships.every(a=>/Vaisseau joueur \d · bleu/.test(a.name)));
 assert.ok(filterSprites(sprites,{q:'meteore'}).length>=20);
 assert.ok(filterSprites(sprites,{q:'interface'}).every(a=>a.category==='UI'));
 assert.equal(filterSprites(sprites,{q:'zzzz'}).length,0);
});

test('filters combine category, pack, animation and Library status',()=>{
 const tanks=filterSprites(sprites,{pack:'tanks'});
 assert.equal(tanks.length,75);
 assert.ok(filterSprites(sprites,{pack:'tanks',cat:'Vehicles'}).every(a=>a.pack==='tanks'&&a.category==='Vehicles'));
 const animated=filterSprites(sprites,{animated:true});
 assert.equal(animated.length,27);
 assert.ok(animated.every(isAnimated));
 const hero=sprites.find(a=>a.id==='free-platformer-characters-player-player-idle');
 assert.equal(frameCount(hero),24);
 const sent=new Set([hero.id]);
 assert.deepEqual(filterSprites(sprites,{installedOnly:true,installed:sent}),[hero]);
 assert.equal(filterSprites(sprites,{installedOnly:true}).length,0);
});

test('sorting, category chips and pack tiles are stable',()=>{
 const small=sortSprites(sprites,'small'),large=sortSprites(sprites,'large');
 assert.ok(small[0].width*small[0].height<=small.at(-1).width*small.at(-1).height);
 assert.equal(large[0].width,2048);
 assert.equal(sprites.length,725,'sorting must not mutate the catalogue');
 const byName=sortSprites(filterSprites(sprites,{pack:'space-shooter-redux',cat:'Weapons'}),'name').map(a=>a.name);
 assert.deepEqual(byName.slice(0,3),['Laser bleu 01','Laser bleu 02','Laser bleu 03']);
 const chips=categoryCounts([...sprites,...ui]);
 assert.equal(chips[0].id,'Characters');
 assert.equal(chips.at(-1).id,'UI');
 assert.equal(chips.reduce((sum,c)=>sum+c.count,0),sprites.length+ui.length);
 assert.equal(categoryLabel('Monsters'),'Ennemis & créatures');
 assert.equal(categoryLabel('Inconnue'),'Inconnue');
 const packs=packSummaries([...sprites,...ui]);
 assert.equal(packs[0].id,'space-shooter-redux');
 assert.equal(packs.length,10);
 assert.ok(packs.every(p=>p.count>0&&isSpriteAsset(p.cover)));
});

test('filter state survives a round trip through the page address',()=>{
 const state=readState('?q=lapin&cat=Characters&pack=jumper-pack&sort=large&anim=1&sent=1&view=compact');
 assert.deepEqual(state,{q:'lapin',cat:'Characters',pack:'jumper-pack',sort:'large',animated:true,installedOnly:true,view:'compact'});
 assert.deepEqual(readState(writeState(state)),state);
 assert.equal(activeFilterCount(state),5);
 assert.equal(writeState(readState('')),'');
 assert.equal(readState('?sort=__proto__&view=other').sort,'name');
 assert.equal(readState('?q='+'a'.repeat(500)).q.length,80);
 assert.ok(PAGE_SIZE>=24);
});

test('the 2D page wires the practical catalogue controls',async()=>{
 const html=await readFile(new URL('2d.html',root),'utf8'),css=await readFile(new URL('store-2d.css',root),'utf8');
 assert.match(html,/href="\.\/store-2d\.css\?v=\d+"/);
 assert.match(html,/from '\.\/sprite-catalog\.js'/);
 for(const id of ['search','pack','sort','animatedOnly','onlyInstalled','viewGrid','viewCompact','reset','categoryChips','packRail','grid','empty','more','status','spritePreview','spritePrev','spriteNext','spriteDownload','spriteFrames','spriteStage'])assert.match(html,new RegExp('id="'+id+'"'),id);
 assert.match(html,/history\.replaceState/);
 assert.doesNotMatch(html,/innerHTML|insertAdjacentHTML|document\.write/);
 assert.match(css,/\.s2d-toolbar\{position:sticky/);
 assert.match(css,/var\(--wl-accent\)/);
 // A 2048 px background once spilled over the card title: the image box must be sized by its frame.
 assert.match(css,/\.s2d-thumb\{[^}]*overflow:hidden/);
 assert.match(css,/\.s2d-thumb img\{position:absolute;[^}]*object-fit:scale-down/);
 assert.match(css,/\.s2d-stage img\{position:absolute;[^}]*object-fit:contain/);
 assert.doesNotMatch(css,/\.s2d-(thumb|stage) img\{[^}]*max-height:\d+%/);
 const preview=await readFile(new URL('sprite-preview.js',root),'utf8');
 assert.match(preview,/ArrowRight/);
 assert.doesNotMatch(preview,/innerHTML/);
});
