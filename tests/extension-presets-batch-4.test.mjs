import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=join(dirname(fileURLToPath(import.meta.url)),'..');
const read=file=>JSON.parse(readFileSync(join(root,file),'utf8'));
const catalog=read('extensions/catalog.json');
const added={
 'node-social-looks':['Node','warlike.node.presets.v1'],'node-retro-looks':['Node','warlike.node.presets.v1'],'node-game-trailer-looks':['Node','warlike.node.presets.v1'],
 'misc-vocal-course':['MISC','warlike.misc.practice-plan.v1'],'misc-beatmaking-course':['MISC','warlike.misc.practice-plan.v1'],'misc-keys-course':['MISC','warlike.misc.practice-plan.v1'],
 'monteur-social-motions':['Monteur','warlike.monteur.motion-pack.v1']};
// Node types and parameters of WarLike Node's editor (graph-core.js DEFINITIONS).
const nodeParams={source:[],brightness:['amount'],contrast:['amount'],saturation:['amount'],grayscale:[],blur:['radius'],tint:['color','strength'],gpu:['red','green','blue'],output:[]};
const motionRanges={scale:[20,400],x:[-100,100],y:[-100,100],rotation:[-360,360],opacity:[0,100]};

test('seven presets for Node, MISC and Monteur are in the catalog with real files',()=>{
 assert.ok(catalog.version>=6);assert.equal(new Set(catalog.items.map(x=>x.id)).size,catalog.items.length);
 for(const [id,[app,schema]] of Object.entries(added)){
  const item=catalog.items.find(x=>x.id===id);assert.ok(item,id);
  assert.equal(item.app,app);assert.equal(item.status,'preset');assert.equal(item.version,'1.0.0');assert.equal(item.file,'./extensions/'+id+'.json');
  assert.ok(existsSync(join(root,item.file)));assert.ok(item.description.length>=40&&item.description.length<=200,id);
  const raw=readFileSync(join(root,item.file),'utf8');assert.ok(raw.length<65536,'install limit of the apps');assert.equal(JSON.parse(raw).schema,schema);
 }
});

test('Node looks are linear graphs of known nodes, from one source to one output',()=>{
 for(const id of ['node-social-looks','node-retro-looks','node-game-trailer-looks']){
  const pack=read('extensions/'+id+'.json');assert.equal(pack.presets.length,4);assert.equal(new Set(pack.presets.map(p=>p.id)).size,4);
  for(const preset of pack.presets){
   assert.match(preset.id,/^[a-z0-9][a-z0-9-]{1,49}$/);assert.ok(preset.name.trim()&&preset.name.length<=80);
   const g=preset.graph;assert.equal(g.schema,'warlike-node-v2');assert.equal(g.nodes[0].type,'source');assert.equal(g.nodes.at(-1).type,'output');
   assert.ok(g.nodes.length>=4&&g.nodes.length<=7,id+'/'+preset.id);assert.equal(new Set(g.nodes.map(n=>n.id)).size,g.nodes.length);
   for(const n of g.nodes){
    assert.ok(Object.hasOwn(nodeParams,n.type),id+'/'+preset.id+' '+n.type);assert.deepEqual(Object.keys(n.params).sort(),[...nodeParams[n.type]].sort());
    assert.ok(n.x>=0&&n.x<=1700&&n.y>=0&&n.y<=1100);
    for(const [key,value] of Object.entries(n.params)){if(key==='color')assert.match(value,/^#[0-9a-f]{6}$/);else assert.ok(Number.isFinite(value)&&value>=0&&value<=200,id+'/'+preset.id+' '+key)}
   }
   assert.deepEqual(g.edges,g.nodes.slice(0,-1).map((n,i)=>({from:n.id,to:g.nodes[i+1].id,input:'image'})));
  }
 }
});

test('MISC courses hold three four-week plans with bounded sessions',()=>{
 for(const id of ['misc-vocal-course','misc-beatmaking-course','misc-keys-course']){
  const pack=read('extensions/'+id+'.json');assert.equal(pack.instruments.length,3);assert.equal(new Set(pack.instruments.map(i=>i.name)).size,3);
  for(const instrument of pack.instruments){
   assert.ok(instrument.name.trim()&&instrument.name.length<=80);assert.deepEqual(instrument.sessions.map(s=>s.week),[1,2,3,4]);
   for(const s of instrument.sessions){assert.ok(s.focus.trim()&&s.focus.length<=200);assert.ok(Number.isInteger(s.minutes)&&s.minutes>=10&&s.minutes<=60)}
   assert.deepEqual(instrument.sessions.map(s=>s.minutes),[...instrument.sessions.map(s=>s.minutes)].sort((a,b)=>a-b),'practice time never decreases');
  }
 }
});

test('Monteur motions stay inside the keyframe ranges of the editor',()=>{
 const pack=read('extensions/monteur-social-motions.json');assert.equal(pack.presets.length,6);assert.equal(new Set(pack.presets.map(p=>p.id)).size,6);
 for(const p of pack.presets){
  assert.match(p.id,/^[a-z0-9-]{2,50}$/);assert.ok(p.name.trim()&&p.name.length<=70);
  for(const frame of [p.start,p.end]){assert.deepEqual(Object.keys(frame).sort(),Object.keys(motionRanges).sort());for(const [key,[min,max]] of Object.entries(motionRanges))assert.ok(typeof frame[key]==='number'&&frame[key]>=min&&frame[key]<=max,p.id+' '+key)}
  assert.notDeepEqual(p.start,p.end,p.id+' moves');
 }
});
