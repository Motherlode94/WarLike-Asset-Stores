import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {inventory,prepare,applyPlan} from '../scripts/sync-warlike-collections.mjs';
import {toStoreAsset} from '../catalog-bundled.js';

const root='./assets/free/warlike/civilian-vehicles/';
const mpath='assets/free/warlike-originals/models.json';
const model=(id='warlike-car-a',url=root+'a.glb')=>({id,name:'Car',url,shape:'glb',license:'CC0-1.0',category:'Vehicles',pack:'warlike-civilian-vehicles',animationClips:['stale']});
function glb(names=[]){
 const j=Buffer.from(JSON.stringify({asset:{version:'2.0'},meshes:[{primitives:[]}],animations:names.map(name=>({name}))}));
 const n=Math.ceil(j.length/4)*4,b=Buffer.alloc(20+n,32);b.write('glTF');b.writeUInt32LE(2,4);b.writeUInt32LE(b.length,8);b.writeUInt32LE(n,12);b.writeUInt32LE(0x4e4f534a,16);j.copy(b,20);return b;
}
const digest=b=>createHash('sha256').update(b).digest('hex');
function fixture(t){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'warlike-sync-')),engine=path.join(dir,'engine'),store=path.join(dir,'store');
 t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
 const put=(base,p,b)=>{const f=path.join(base,p);fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,b)};
 put(store,mpath,'[]\n');
 return {engine,store,put};
}
test('legacy IDs and engineId aliases are preserved, selection is explicit',()=>{
 const a=model(),c=model('warlike-character-soldier','./assets/free/warlike/characters/soldier.glb');
 const old=[{id:'old-car',engineId:a.id},{id:'warlike-originals-character-soldier'}];
 assert.equal(inventory([a,c],old).missing.length,0);
 assert.equal(inventory([a,c],old,['characters']).existing.length,1);
 assert.throws(()=>inventory([a,c],old,['typo']),/Unknown family/);
 assert.throws(()=>inventory([a],[...old,{id:a.id}]),/Conflicting identity/);
 assert.throws(()=>inventory([a,a],[]),/duplicate/);
 assert.throws(()=>inventory([model('a',root+'../a.glb')],[]),/Unsupported/);
});
test('dry plan, verified states, actual animations, LODs, adapter, idempotent apply',t=>{
 const {engine,store,put}=fixture(t),a=model(),raw=glb(['Drive']),wreck=glb(),lod=glb(['Drive']);
 const state=root+'damaged/a.glb',light=root+'damaged-light/a.glb',l=root+'lod1/a.glb';
 for(const [p,b] of [[a.url,raw],[state,wreck],[light,lod],[l,lod]])put(engine,p,b);
 Object.assign(a,{bytes:raw.length,sha256:digest(raw),collider:{shape:'box'},materialPalettes:{white:{}},states:{master:{url:a.url,sha256:digest(raw)},damaged:{id:a.id+'-damaged',url:state},damagedLight:{url:light}},lods:[{level:1,url:l,bytes:lod.length,sha256:digest(lod),triangles:10}]});
 const d={...model(a.id+'-damaged',state),variantOf:a.id},dl={...model(a.id+'-damaged-light',light),stateOf:a.id,assetState:'damagedLight'};
 const records=[a,d,dl],plan=prepare(engine,store,records,[],['civilian-vehicles']);
 assert.equal(fs.readFileSync(path.join(store,mpath),'utf8'),'[]\n');
 assert.equal(plan.entries.length,3);assert.equal(plan.files.length,4);
 const [first,dead]=plan.entries;
 assert.deepEqual(first.animationClips,['Drive']);assert.deepEqual(dead.animationClips,[]);
 assert.equal(first.collider.shape,'box');assert.deepEqual(first.variants.map(v=>v.level),['lod0','lod1']);assert.equal(first.variants[0].sha256,digest(raw));assert.equal(first.variants[1].sha256,digest(lod));assert.ok(first.variants.every(v=>v.contentType==='model/gltf-binary'));assert.equal(dead.variants[0].level,'lod0');
 assert.equal(first.states.damaged.url,'./assets/free/warlike-originals/civilian-vehicles/damaged/a.glb');
 assert.equal(dead.stateOf,a.id);assert.equal(toStoreAsset(first,'WarLike Originals').variants.length,2);
 applyPlan(engine,store,plan,[],'[]\n');
 const manifest=JSON.parse(fs.readFileSync(path.join(store,mpath),'utf8'));
 assert.equal(prepare(engine,store,records,manifest).entries.length,0);
 assert.deepEqual(fs.readFileSync(path.join(store,first.url)),raw);
});
test('bad SHA and external or invalid GLB fail before publication',t=>{
 const {engine,store,put}=fixture(t),a=model();
 put(engine,a.url,glb());assert.throws(()=>prepare(engine,store,[{...a,sha256:'bad'}],[]),/SHA-256/);
 put(engine,a.url,Buffer.from('bad'));assert.throws(()=>prepare(engine,store,[a],[]),/Invalid GLB/);
});
test('conflicting destination refuses overwrite and rolls back newly copied files',t=>{
 const {engine,store,put}=fixture(t),a=model(),b=model('warlike-car-b',root+'b.glb');
 put(engine,a.url,glb());put(engine,b.url,glb());
 const plan=prepare(engine,store,[a,b],[]),target=plan.entries[1].url;
 put(store,target,'existing');
 assert.throws(()=>applyPlan(engine,store,plan,[],'[]\n'),/Refusing to overwrite/);
 assert.equal(fs.readFileSync(path.join(store,target),'utf8'),'existing');
 assert.equal(fs.existsSync(path.join(store,plan.entries[0].url)),false);
 assert.equal(fs.readFileSync(path.join(store,mpath),'utf8'),'[]\n');
});
test('atlas metadata is planned, not replaced with a fake thumbnail',t=>{
 const {engine,store,put}=fixture(t),a={...model(),thumbnailUrl:root+'previews/a.webp'};
 put(engine,a.url,glb());put(engine,root+'previews/atlas-0.webp','fixture atlas');
 put(engine,root+'previews/atlas.json',JSON.stringify({sheets:['atlas-0.webp'],items:{'a.webp':[0,0,0,16,16]}}));
 const plan=prepare(engine,store,[a],[]);
 assert.equal(plan.entries[0].thumbnailUrl,'./assets/free/warlike-originals/civilian-vehicles/previews/a.png');
 assert.deepEqual(plan.files.find(f=>f.crop).crop,[0,0,16,16]);
 assert.equal(plan.missingPreviews.length,0);
 assert.throws(()=>prepare(engine,store,[{...a,thumbnailUrl:root+'previews/missing.webp'}],[]),/atlas thumbnail/);
});
