import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {toStoreAsset,utilityFor,matchesStoreDepartment,matchesModelSearch} from '../catalog-bundled.js';
import {filterSprites,categoryOf} from '../sprite-catalog.js';
const read=p=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url),'utf8'));
const models=read('assets/free/warlike-originals/models.json');
const expected={Characters:'characters',Monsters:'characters',Animals:'characters',Vehicles:'vehicles',Weapons:'weapons',Buildings:'buildings',Nature:'world',Props:'props',Food:'props'};
test('every Originals card follows its authoritative category; weapon attachments are weapons',()=>{
 for(const item of models){
  const card=toStoreAsset(item,'WarLike Originals');
  assert.ok(card,item.id);
  const use=item.category==='Props'&&item.taxonomy?.family==='weapon'?'weapons':expected[item.category];
  assert.ok(use,item.id);
  assert.equal(utilityFor(card),use,item.id);
  assert.equal(matchesStoreDepartment(card,'armes'),use==='weapons',item.id);
  assert.equal(matchesStoreDepartment(card,'maisons'),use==='buildings',item.id);
  assert.ok(card.genres.length,item.id+' has no recommended genre');
 }
});
test('explicit category takes precedence over misleading pack and name words',()=>{
 for(const [category,use] of [['Vehicles','vehicles'],['Buildings','buildings'],['Props','props'],['Nature','world']]){
  const item={category,name:'Soldier rifle tank castle',pack:'military-characters'};
  assert.equal(utilityFor(item),use);
 }
 const card=toStoreAsset(models.find(a=>a.id==='warlike-originals-farm-tractor'),'WarLike Originals');
 assert.ok(matchesModelSearch(card,'tracteur agricole'));
 assert.ok(card.genres.includes('farm'));
 const blade=toStoreAsset(models.find(a=>a.id==='warlike-originals-creature-prop-rusty-sword'),'WarLike Originals');
 assert.ok(matchesModelSearch(blade,'epee slime adventure'));
 assert.equal(utilityFor(blade),'weapons');
});
test('2D search respects explicit category and indexes game and perspective metadata',()=>{
 const rows=read('assets/free/warlike-originals-2d/infantry-iso/sprites.json');
 assert.ok(rows.length);
 assert.equal(filterSprites(rows,{cat:'Characters',q:'iron defiance iso'}).length,rows.length);
 assert.equal(filterSprites(rows,{cat:'Vehicles',q:'iron defiance'}).length,0);
 assert.ok(rows.every(a=>categoryOf(a)==='Characters'));
 const sprites=read('assets/free/warlike-originals/sprites.json');
 const iso=sprites.find(a=>a.pack.endsWith('-iso')&&a.genres.includes('survival'));
 assert.ok(filterSprites([iso],{cat:iso.category,q:'survival iso'}).length);
});
test('the real Store screens use the same classification helpers',()=>{
 const html=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
 assert.match(html('index.html'),/utilityFor\(x\)/);
 assert.match(html('index.html'),/matchesModelSearch\(x,q\)/);
 assert.doesNotMatch(html('index.html'),/function utilityFor\(/);
 assert.match(html('3d-departments.html'),/matchesStoreDepartment\(a,section\)/);
});

test('Engine military taxonomy provides a genre fallback without overriding category or explicit recommendations',()=>{
 for(const family of ['aircraft','drones','artillery','vehicles','structures','ships']){
  const item={id:'fixture-'+family,name:'Fixture',shape:'glb',url:'./assets/free/warlike-originals/fixture.glb',category:'Vehicles',theme:'military',taxonomy:{universe:'modern-military',family}};
  const card=toStoreAsset(item,'WarLike Originals');
  assert.deepEqual(card.genres,['tactical','strategy']);
  assert.equal(utilityFor(card),'vehicles');
  assert.deepEqual(toStoreAsset({...item,genres:['simulation']},'WarLike Originals').genres,['simulation']);
  assert.deepEqual(toStoreAsset({...item,taxonomy:{universe:'other'}},'WarLike Originals').genres,[]);
 }
});
