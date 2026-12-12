import {test} from 'node:test';
import assert from 'node:assert/strict';
import {validatePlan} from './bake-frames-pilot.mjs';

const plan=()=>({models:[{id:'pilot',variants:[{url:'assets/pilot.glb',jobs:[{name:'static.iso.ne.Idle.0',width:8192,height:4096,ppm:64}]}]}]});
test('accepts explicit 8192px master capture',()=>assert.doesNotThrow(()=>validatePlan(plan())));
test('rejects oversized or invalid dimensions and scale',()=>{
  for(const [field,value] of [['width',8193],['height',0],['width',1.5],['ppm',0],['ppm',NaN]]){
    const p=plan();p.models[0].variants[0].jobs[0][field]=value;
    assert.throws(()=>validatePlan(p));
  }
});
test('rejects empty or colliding jobs and unsafe file names',()=>{
  assert.throws(()=>validatePlan({models:[]}));
  const p=plan();p.models[0].variants[0].jobs.push({...p.models[0].variants[0].jobs[0]});
  assert.throws(()=>validatePlan(p));
  for(const name of ['../escape','x/y','frame.key']){
    const q=plan();q.models[0].variants[0].jobs[0].name=name;assert.throws(()=>validatePlan(q));
  }
});
test('rejects external GLB URL',()=>{
  const p=plan();p.models[0].variants[0].url='https://example.com/model.glb';assert.throws(()=>validatePlan(p));
});
