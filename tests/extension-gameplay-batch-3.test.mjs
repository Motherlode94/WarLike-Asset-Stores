import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=join(dirname(fileURLToPath(import.meta.url)),'..');
const read=file=>JSON.parse(readFileSync(join(root,file),'utf8'));
const catalog=read('extensions/catalog.json');
const ids=['warlike-convoy-escort','warlike-fishing-market','warlike-mine-forge','warlike-puzzle-chambers','warlike-space-station','warlike-base-defense','warlike-treasure-hunt'];
const eventTypes=new Set(['start','interact','enter','exit','keyDown','interval','signal']);
const actions=new Set(['setVariable','addVariable','message','winGame','emitSignal','setCollision','setVisibility']);
const safeKey=/^[a-zA-Z][a-zA-Z0-9_:-]{0,59}$/;
const packs=Object.fromEntries(ids.map(id=>[id,read('extensions/'+id+'.json')]));
const stepsOf=s=>[s.instructions,...(s.branches||[]).map(b=>b.instructions),...(s.elseInstructions?[s.elseInstructions]:[])];

test('seven new Engine packs are in the catalog with real files and unique ids',()=>{
 assert.equal(new Set(catalog.items.map(x=>x.id)).size,catalog.items.length);
 assert.equal(catalog.version,5);
 for(const id of ids){
  const item=catalog.items.find(x=>x.id===id);assert.ok(item,id);
  assert.equal(item.app,'Engine');assert.equal(item.status,'blueprint');assert.equal(item.format,'Blueprint JSON');assert.equal(item.version,'1.0.0');
  assert.equal(item.file,'./extensions/'+id+'.json');assert.ok(existsSync(join(root,item.file)));
  assert.ok(item.description.length>=40&&item.description.length<=200,id);
  const pack=packs[id];assert.equal(pack.id,id);assert.equal(pack.name,item.name);assert.deepEqual(pack.modes,item.modes);assert.equal(pack.apiVersion,'1.0');
 }
 assert.equal(new Set(ids.map(id=>catalog.items.find(x=>x.id===id).category)).size,7,'seven new categories');
 const before=new Set(catalog.items.filter(x=>!ids.includes(x.id)).map(x=>x.category));
 for(const id of ids)assert.ok(!before.has(catalog.items.find(x=>x.id===id).category),'a genre the store did not cover yet: '+id);
});

test('43 recipes stay inside the data-only format Engine accepts',()=>{
 let total=0;const variablePrefixes=new Set();
 for(const id of ids){
  const pack=packs[id];assert.ok(pack.recipes.length>=5&&pack.recipes.length<=20,id);
  assert.equal(new Set(pack.recipes.map(x=>x.id)).size,pack.recipes.length);
  assert.ok(Buffer.byteLength(JSON.stringify(pack))<131072);
  assert.equal(pack.recipes.filter(r=>r.sequence.event==='start').length,1,id+' has one start recipe');
  total+=pack.recipes.length;const keys=new Set();
  for(const recipe of pack.recipes){
   assert.match(recipe.id,/^[a-z][a-z0-9-]{2,63}$/);assert.ok(recipe.name&&recipe.description);
   const s=recipe.sequence;
   assert.ok(eventTypes.has(s.event),id+'/'+recipe.id+' '+s.event);
   assert.ok(Number.isFinite(s.radius)&&s.radius>0&&s.radius<=500);assert.equal(typeof s.once,'boolean');
   if(s.event==='interval')assert.ok(Number.isFinite(s.interval)&&s.interval>=1&&s.interval<=60);
   if(s.event==='signal')assert.match(s.signal,/^[a-z][a-z0-9:-]{2,59}$/);
   assert.ok((s.branches||[]).length<=4);
   for(const steps of stepsOf(s)){
    assert.ok(Array.isArray(steps)&&steps.length<=24);
    for(const a of steps){
     assert.ok(actions.has(a.type),id+'/'+recipe.id+' '+a.type);
     if(a.key!==undefined){assert.match(a.key,safeKey);keys.add(a.key)}
     assert.ok(['string','number','boolean'].includes(typeof a.value),id+'/'+recipe.id);
     if(typeof a.value==='string')assert.ok(a.value.length>0&&a.value.length<=160,id+'/'+recipe.id+' text length');
     if(['setVariable','addVariable'].includes(a.type))assert.equal(typeof a.value,'number');
    }
   }
   for(const branch of s.branches||[]){
    assert.ok(branch.conditions.length>=1&&branch.conditions.length<=8);
    for(const c of branch.conditions){assert.equal(c.type,'variable');assert.match(c.key,safeKey);assert.ok(['==','!=','>','<','>=','<='].includes(c.operator));assert.equal(typeof c.value,'number');keys.add(c.key)}
   }
  }
  // Every variable a pack reads or changes is initialised by its start recipe, under one prefix of its own.
  const start=pack.recipes.find(r=>r.sequence.event==='start'),initialised=new Set(start.sequence.instructions.filter(a=>a.type==='setVariable').map(a=>a.key));
  for(const key of keys)assert.ok(initialised.has(key),id+' initialises '+key);
  const prefix=[...keys][0].match(/^[a-z]+/)[0];for(const key of keys)assert.ok(key.startsWith(prefix),id+' '+key);
  assert.ok(!variablePrefixes.has(prefix),'prefix shared by two packs: '+prefix);variablePrefixes.add(prefix);
  // Signals that a recipe listens to are emitted by the same pack.
  const emitted=new Set(pack.recipes.flatMap(r=>stepsOf(r.sequence).flat()).filter(a=>a.type==='emitSignal').map(a=>a.value));
  for(const r of pack.recipes)if(r.sequence.event==='signal')assert.ok(emitted.has(r.sequence.signal),id+' emits '+r.sequence.signal);
 }
 assert.equal(total,43);
});

// A tiny interpreter of the recipe format: enough to prove each pack can be finished.
function play(pack){
 const vars={},log=[];let won=null;
 const pass=c=>{const a=Number(vars[c.key]??0),b=c.value;return c.operator==='=='?a===b:c.operator==='!='?a!==b:c.operator==='>'?a>b:c.operator==='<'?a<b:c.operator==='>='?a>=b:a<=b};
 const fired=new Set();
 function run(id){
  const recipe=pack.recipes.find(r=>r.id===id);assert.ok(recipe,pack.id+' recipe '+id);const s=recipe.sequence;
  if(s.once&&fired.has(id))return;fired.add(id);
  let steps=s.instructions;
  if(s.branches?.length){const branch=s.branches.find(b=>b.conditions.every(pass));steps=[...s.instructions,...(branch?branch.instructions:s.elseInstructions||[])]}
  for(const a of steps){
   if(a.type==='setVariable')vars[a.key]=a.value;else if(a.type==='addVariable')vars[a.key]=Number(vars[a.key]??0)+a.value;
   else if(a.type==='message')log.push(a.value);else if(a.type==='winGame')won=a.value;
   else if(a.type==='emitSignal')for(const r of pack.recipes)if(r.sequence.event==='signal'&&r.sequence.signal===a.value)run(r.id);
  }
 }
 run(pack.recipes.find(r=>r.sequence.event==='start').id);
 return {vars,log,run,times:(id,n)=>{for(let i=0;i<n;i++)run(id)},get won(){return won}};
}
const noNegative=(g,id)=>{for(const [k,v] of Object.entries(g.vars))assert.ok(v>=0,id+' '+k+' went negative')};

test('each pack can be finished, and not before its conditions are met',()=>{
 let g=play(packs['warlike-convoy-escort']);
 g.run('delivery');g.run('relay');assert.equal(g.won,null);assert.equal(g.vars.convoyStage,0);
 g.times('loading',4);assert.equal(g.vars.convoyStage,1);g.run('ambush');assert.equal(g.vars.convoyAlert,1);g.run('relay');g.run('delivery');assert.equal(g.won,null,'blocked by the roadblock');
 g.run('barricade');g.run('delivery');assert.ok(g.won);noNegative(g,'convoy');

 g=play(packs['warlike-fishing-market']);
 g.run('buoy');g.run('boat');assert.equal(g.won,null);
 for(let round=0;round<12&&g.vars.fishBoat!==1;round++){g.times('spot',5);g.times('stall',5);g.run('boat');if(g.vars.fishBoat!==1)g.run('bait-shop')}
 assert.equal(g.vars.fishBoat,1,'the boat can be afforded');
 while(g.vars.fishBait<3)g.run('bait-shop');g.times('spot',3);
 if(g.vars.fishCatch<3){g.times('stall',g.vars.fishCatch);assert.fail('not enough bait to finish')}
 g.run('buoy');assert.ok(g.won);noNegative(g,'fishing');

 g=play(packs['warlike-mine-forge']);
 g.run('merchant');assert.equal(g.won,null);
 for(let tool=0;tool<2;tool++){g.times('ore',4);g.times('coal',2);g.times('furnace',2);g.run('anvil');g.run('anvil')}
 assert.equal(g.vars.mineTool,2);g.run('merchant');assert.ok(g.won);noNegative(g,'mine');
 g=play(packs['warlike-mine-forge']);g.times('ore',9);assert.equal(g.vars.mineOre,6,'a worn pickaxe mines nothing');assert.equal(g.vars.minePick,0);g.run('anvil');assert.equal(g.vars.minePick,6,'and can always be repaired');

 g=play(packs['warlike-puzzle-chambers']);
 g.run('sealed-door');g.run('plate');assert.equal(g.won,null);assert.equal(g.vars.puzzlePlate,0);
 g.run('rune-moon');g.run('rune-star');assert.equal(g.vars.puzzleRune,0,'a wrong order resets the sequence');
 g.run('rune-moon');g.run('rune-sun');g.run('rune-star');assert.equal(g.vars.puzzleRune,3);g.run('rune-moon');assert.equal(g.vars.puzzleRune,3,'solved runes stay lit');
 g.run('sealed-door');assert.equal(g.won,null);g.run('plate');g.run('sealed-door');assert.ok(g.won);

 g=play(packs['warlike-space-station']);
 g.run('console');assert.equal(g.won,null);g.times('leak',14);assert.equal(g.vars.stationO2,0,'oxygen never goes below zero');
 g.times('locker',5);assert.equal(g.vars.stationParts,3);g.times('module',4);assert.equal(g.vars.stationRepaired,3);
 g.run('console');assert.equal(g.won,null,'no oxygen left');g.run('tank');g.times('leak',3);assert.equal(g.vars.stationO2,10,'the leak stops once repaired');g.run('console');assert.ok(g.won);noNegative(g,'station');

 g=play(packs['warlike-base-defense']);
 g.run('radio');g.times('waves',5);assert.equal(g.vars.baseWaves,0,'no wave before the alert');assert.equal(g.won,null);
 g.run('watchtower');assert.ok(g.log.includes('La sirène retentit dans toute la base.'),'the siren answers the alert signal');g.times('waves',3);assert.equal(g.vars.baseWaves,0,'waves are not repelled without barricades');
 g.run('barricade');g.times('supplies',4);g.times('barricade',3);assert.equal(g.vars.baseWalls,3);g.times('waves',5);assert.equal(g.vars.baseWaves,3);g.run('radio');assert.ok(g.won);noNegative(g,'base');

 g=play(packs['warlike-treasure-hunt']);
 g.run('chest');g.run('dig-site');g.run('sailor');assert.equal(g.won,null);assert.equal(g.vars.treasureChest,0);
 g.times('map-fragment',3);assert.equal(g.vars.treasureMap,1,'one fragment per object: place three objects');
 g.vars.treasureMap=3;g.run('sailor');g.run('dig-site');g.run('chest');assert.equal(g.won,null,'two keys needed');
 g.vars.treasureKeys=2;g.run('chest');assert.ok(g.won);
});
