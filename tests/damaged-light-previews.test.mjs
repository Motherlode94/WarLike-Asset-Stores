import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {toStoreAsset} from '../catalog-bundled.js';
const models=JSON.parse(readFileSync(new URL('../assets/free/warlike-originals/models.json',import.meta.url),'utf8'));
const damaged=models.filter(m=>m.assetState==='damagedLight');
test('every « Endommagé » model has its own 256 px preview, never the intact model\'s picture',()=>{
 assert.ok(damaged.length>=258,String(damaged.length));
 const byId=new Map(models.map(m=>[m.id,m]));
 for(const m of damaged){
  assert.match(m.thumbnailUrl||'',/^\.\/assets\/free\/warlike-originals\/[a-z0-9\/-]+\/previews\/[a-z0-9-]+-damaged-light\.png$/,m.id);
  const file=new URL('../'+m.thumbnailUrl.slice(2),import.meta.url);assert.ok(existsSync(file),m.id);
  const png=readFileSync(file);assert.equal(png.toString('ascii',1,4),'PNG',m.id);assert.equal(png.readUInt32BE(16),256,m.id+' width');assert.equal(png.readUInt32BE(20),256,m.id+' height');
  assert.notEqual(m.thumbnailUrl,byId.get(m.stateOf)?.thumbnailUrl,m.id+' must not reuse the intact preview');
  assert.ok(toStoreAsset(m,'WarLike Originals').thumb,m.id+' Store card');
 }
});
