import test from 'node:test';
import assert from 'node:assert/strict';
import {assetVariantInfo,relatedAssetVariants,preferTexturedVariants} from '../asset-variants.js';
const asset=(suffix)=>({id:'quaternius-ultimatetexturedbuildings-1story'+suffix,author:'Quaternius',pack:'ultimatetexturedbuildings'});
test('distinguishes roof geometry, base meshes and authored material variants',()=>{
 const cases=[
  ['', 'Bâtiment standard','Version standard'],
  ['-base','Bâtiment standard','Version de base'],
  ['-gableroof','Toit à pignon','Version standard'],
  ['-gableroof-base','Toit à pignon','Version de base'],
  ['-gableroof-mat','Toit à pignon','Version avec matériaux'],
  ['-roundroof','Toit arrondi','Version standard'],
  ['-roundroof-mat','Toit arrondi','Version avec matériaux'],
  ['-sign','Avec enseigne','Version standard']
 ];
 for(const [suffix,shape,finish] of cases){
  const info=assetVariantInfo(asset(suffix));
  assert.equal(info.shape,shape);assert.equal(info.finish,finish);
  assert.equal(info.key,assetVariantInfo(asset('')).key);
 }
});
test('related variants stay within one asset family, author and original pack',()=>{
 const base=asset(''),related=[asset('-base'),asset('-gableroof'),asset('-roundroof-mat')];
 const unrelated={...asset('-sign'),pack:'different-pack'};
 assert.deepEqual(relatedAssetVariants(base,[base,...related,unrelated]).map(x=>x.id),related.map(x=>x.id));
 assert.equal(assetVariantInfo({id:'kenney-house'}),null);
});

test('catalog prioritizes textured assets without hiding untextured shapes or originals from searches',()=>{
 const models=[asset('-roundroof-base'),asset('-roundroof-mat'),asset('-sign-base'),asset('-sign-mat'),asset('-gableroof-base'),{id:'kenney-tree',author:'Kenney',pack:'trees'}];
 const preferred=preferTexturedVariants(models,models);
 assert.deepEqual(preferred.map(x=>x.id),[models[1].id,models[3].id,models[4].id,models[5].id]);
 assert.equal(models.length,6,'Original GLB variants remain available');
});

import {damageFamily,preferMasterStates} from '../asset-variants.js';
import {expandStoreStates,toStoreAsset} from '../catalog-bundled.js';
test('damage variants retain their own GLB and historical identity',()=>{
 const master={id:'warlike-car',name:'Car',pack:'cars',category:'Vehicles',url:'./assets/free/warlike-originals/car.glb',states:{damagedLight:{url:'./assets/free/warlike-originals/light.glb'},damaged:{url:'./assets/free/warlike-originals/wreck.glb'}}};
 const wreck={...master,id:'warlike-car-damaged',url:master.states.damaged.url};
 const raw=expandStoreStates([master,wreck],'WarLike Originals');
 assert.equal(raw.length,3);assert.equal(raw[1],wreck);
 const rows=raw.map(a=>toStoreAsset(a,'WarLike Originals'));
 assert.deepEqual(damageFamily(rows[0],rows).map(v=>v.key),['master','damagedLight','damaged']);
 assert.deepEqual(preferMasterStates(rows),[rows[0]]);
 assert.deepEqual(preferMasterStates([rows[1]],rows),[rows[1]]);
 assert.ok(rows[2].url.endsWith('/light.glb'));
 assert.equal(rows[2].thumb,null);
 assert.equal(expandStoreStates([{...master,states:{damagedLight:{url:'https://example.com/light.glb'}}}],'WarLike Originals').length,1);
});

import {browseMasterStates} from '../asset-variants.js';
import {readFileSync} from 'node:fs';
test('historical pack aliases link to real variant IDs across packs',()=>{
 const master={id:'legacy-master',author:'WarLike Originals',pack:'old',damageIds:{damagedLight:'new-light',damaged:'new-wreck'}};
 const light={id:'new-light',author:master.author,pack:'new',stateOf:master.id,assetState:'damagedLight'};
 const wreck={id:'new-wreck',author:master.author,pack:'new',stateOf:master.id,assetState:'damaged'};
 const all=[master,light,wreck];
 for(const row of all)assert.deepEqual(damageFamily(row,all).map(v=>v.asset.id),all.map(a=>a.id));
 assert.deepEqual(browseMasterStates([light,wreck],all),[master]);
 assert.deepEqual(preferMasterStates([light],all),[light],'personal filter preserves installed variant');
 assert.equal(damageFamily({...light,author:'Kenney'},all).length,0);
});
test('real military catalog groups historical amphibious armor and both states',()=>{
 const raw=JSON.parse(readFileSync(new URL('../assets/free/warlike-originals/models.json',import.meta.url),'utf8'));
 const rows=expandStoreStates(raw,'WarLike Originals').map(a=>toStoreAsset(a,'WarLike Originals')).filter(Boolean);
 const base=rows.find(a=>a.id==='warlike-originals-vehicle-amphibious-armor');
 const family=damageFamily(base,rows);
 assert.equal(family.length,3);
 assert.equal(new Set(family.map(v=>v.asset.url)).size,3);
 assert.deepEqual(browseMasterStates(family.map(v=>v.asset),rows),[base]);
 const thumbs=family.map(v=>v.asset.thumb);
 assert.ok(thumbs.every(Boolean),'all three amphibious armor states now have thumbnails');
 assert.equal(new Set(thumbs).size,3,'each state must use its own thumbnail');
 assert.ok(thumbs[1].endsWith('/amphibious-armor-damaged-light.png'),'light damage uses its dedicated preview');
 const images=thumbs.map(url=>readFileSync(new URL(url)));
 for(const image of images)assert.equal(image.subarray(0,8).toString('hex'),'89504e470d0a1a0a','each referenced thumbnail is a real PNG');
 assert.equal(new Set(images.map(image=>image.toString('base64'))).size,3,'no duplicated intact or wreck image');
 const lightRecords=raw.filter(a=>/-damaged-light$/.test(a.id));
 assert.ok(lightRecords.length>0);
 assert.ok(lightRecords.every(a=>a.thumbnailUrl),'every published damaged-light record declares its preview');
});
