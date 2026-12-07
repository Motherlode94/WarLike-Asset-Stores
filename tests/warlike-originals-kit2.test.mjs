import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {isSpriteAsset,safeSpritePath} from '../sprite-catalog.js';
import {toStoreAsset} from '../catalog-bundled.js';
import {recommendedGenres} from '../genre-relevance.js';
const read=path=>JSON.parse(readFileSync(new URL('../'+path,import.meta.url),'utf8'));
const models=read('assets/free/warlike-originals/models.json').filter(m=>m.id.startsWith('warlike-originals-kit2-'));
const sprites=read('assets/free/warlike-originals/sprites.json');
const file=path=>new URL('../'+path,import.meta.url);

test('Kit 2 ships at least 90 CC0 models across ten themes, each with a real-size GLB that keeps its recipe',()=>{
 assert.ok(models.length>=90,String(models.length));
 assert.deepEqual([...new Set(models.map(m=>m.theme))].sort(),['action','adventure','city','medieval','military','nature','rpg','rts','simulation','survival']);
 assert.equal(new Set(models.map(m=>m.id)).size,models.length);
 for(const m of models){
  assert.equal(m.license,'CC0-1.0');assert.ok(Array.isArray(m.placeSize)&&m.placeSize.length===3&&m.placeSize.every(v=>v>0),m.id);
  const raw=readFileSync(file(m.url));assert.equal(raw.toString('ascii',0,4),'glTF',m.id);assert.equal(raw.readUInt32LE(8),raw.length,m.id);
  const doc=JSON.parse(raw.toString('utf8',20,20+raw.readUInt32LE(12)).trim());
  assert.equal(doc.asset.extras?.warlikeProcedural?.recipe?.schema,'warlike.procedural.v1',m.id);
  assert.ok(doc.meshes[0].primitives.every(p=>Number.isInteger(p.material)&&Number.isInteger(p.attributes.POSITION)&&Number.isInteger(p.attributes.NORMAL)),m.id);
  assert.ok(existsSync(file(m.thumbnailUrl)),m.id);
  const store=toStoreAsset(m,'WarLike Originals');assert.ok(store?.url&&store.thumb,m.id);
  assert.ok(recommendedGenres(m).length>0,m.id+' has no Store genre');
 }
});
test('every Kit 2 model has a 2D side sprite and a 2.5D iso sprite listed in the 2D space',()=>{
 assert.equal(sprites.length,models.length*2);
 for(const view of ['iso','side'])assert.equal(sprites.filter(s=>s.pack==='warlike-originals-kit2-'+view).length,models.length);
 const ids=new Set(models.map(m=>m.id));
 for(const s of sprites){
  assert.ok(isSpriteAsset(s),s.id);assert.ok(safeSpritePath(s.spriteUrl),s.id);assert.ok(existsSync(file(s.spriteUrl)),s.id);
  assert.ok(ids.has(s.model3dId),s.id);assert.ok(s.width>0&&s.height>0,s.id);
  const png=readFileSync(file(s.spriteUrl));assert.equal(png.toString('ascii',1,4),'PNG',s.id);
 }
 assert.match(readFileSync(file('2d.html'),'utf8'),/warlike-originals\/sprites\.json/);
});
