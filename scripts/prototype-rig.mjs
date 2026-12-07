// Original segmented mannequins with a real glTF skin and in-place animation clips.
// No third-party meshes or animation files. Rigid single-joint weighting is intentional.
const q=(axis,a)=>{const s=Math.sin(a/2);return axis==='x'?[s,0,0,Math.cos(a/2)]:axis==='y'?[0,s,0,Math.cos(a/2)]:[0,0,s,Math.cos(a/2)]};
const mul=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const plus=(a,b)=>a.map((v,i)=>v+b[i]);
const sub=(a,b)=>a.map((v,i)=>v-b[i]);
export const prototypeClipNames=['Idle','Walk','Run','Jump','Crouch','Interact'];
export function buildMannequin(shape,height,width,color){
 const k=height/1.8,bones=[],triangles=[];
 function bone(name,parent,p){
  const pos=p.map(v=>v*k),i=bones.length;
  bones.push({name:'mixamorig:'+name,parent,position:pos,translation:parent<0?pos:sub(pos,bones[parent].position)});
  return i;
 }
 function part(j,make){const s=shape();make(s);for(const t of s.triangles)triangles.push({...t,joint:j,v:t.v.map(v=>v.map(x=>x*k))})}
 const hip=bone('Hips',-1,[0,.94,0]),spine=bone('Spine',hip,[0,1.08,0]),spine1=bone('Spine1',spine,[0,1.22,0]),chest=bone('Spine2',spine1,[0,1.38,0]),neck=bone('Neck',chest,[0,1.53,0]),head=bone('Head',neck,[0,1.6,0]);
 part(hip,s=>s.box(0,.96,0,width*.86,.18,.23,color));
 part(spine,s=>s.box(0,1.12,0,width*.82,.16,.21,color));
 part(spine1,s=>s.box(0,1.25,0,width*.92,.17,.23,color));
 part(chest,s=>s.box(0,1.4,0,width,.19,.24,color));
 part(neck,s=>s.lathe(0,1.48,0,[[0,.07],[.13,.07]],'dark'));
 part(head,s=>{s.sphere(0,1.665,0,.135,'light');s.box(0,1.68,.112,.17,.065,.045,'dark')});
 const limbs={};
 for(const [side,sign] of [['Left',1],['Right',-1]]){
  const sh=bone(side+'Shoulder',chest,[sign*width*.36,1.43,0]),arm=bone(side+'Arm',sh,[sign*(width/2+.03),1.43,0]),elbow=bone(side+'ForeArm',arm,[sign*(width/2+.30),1.43,0]),hand=bone(side+'Hand',elbow,[sign*(width/2+.54),1.43,0]);
  part(sh,s=>s.sphere(sign*(width/2+.015),1.43,0,.075,'dark'));
  part(arm,s=>s.box(sign*(width/2+.16),1.43,0,.245,.135,.135,color));
  part(elbow,s=>s.box(sign*(width/2+.41),1.43,0,.21,.115,.115,'light'));
  part(hand,s=>s.box(sign*(width/2+.60),1.43,0,.13,.115,.09,'dark'));
  const thigh=bone(side+'UpLeg',hip,[sign*width*.23,.87,0]),knee=bone(side+'Leg',thigh,[sign*width*.23,.48,0]),foot=bone(side+'Foot',knee,[sign*width*.23,.09,0]),toe=bone(side+'ToeBase',foot,[sign*width*.23,.06,.12]);
  part(thigh,s=>s.box(sign*width*.23,.67,0,.15,.365,.18,color));
  part(knee,s=>s.box(sign*width*.23,.29,0,.135,.35,.15,'light'));
  part(foot,s=>s.box(sign*width*.23,.055,.025,.17,.11,.20,'dark'));
  part(toe,s=>s.box(sign*width*.23,.045,.147,.17,.09,.08,'dark'));
  limbs[side]={arm,elbow,thigh,knee,foot,sign};
 }
 // In-place clips; rotations are local to the skeleton. Hips translations are absolute local values.
 const configs=[['Idle',2,0],['Walk',1,.42],['Run',.64,.77],['Jump',.9,0],['Crouch',1,0],['Interact',1.2,0]];
 const clips=configs.map(([name,duration,stride])=>{
  const times=Array.from({length:9},(_,i)=>duration*i/8),tracks=new Map();
  function write(j,path,i,value){const key=j+':'+path;if(!tracks.has(key))tracks.set(key,{joint:j,path,values:[]});tracks.get(key).values[i]=value}
  for(let i=0;i<times.length;i++){
   const t=i/8,wave=Math.sin(2*Math.PI*t),hop=Math.sin(Math.PI*t),stance=name==='Crouch'?Math.sin(Math.PI*t):0,jump=name==='Jump'?hop:0,reach=name==='Interact'?hop:0;
   const lift=name==='Idle'?.008*Math.sin(2*Math.PI*t):stride?.035*(1-Math.cos(4*Math.PI*t)):0;
   write(hip,'translation',i,plus(bones[hip].translation,[0,(lift+.38*jump-.23*stance)*k,0]));
   write(chest,'rotation',i,q('y',stride*.12*wave+.045*Math.sin(2*Math.PI*t)));
   for(const side of ['Left','Right']){
    const {arm,elbow,thigh,knee,foot,sign}=limbs[side];
    const swing=wave*sign*stride,down=-sign*(Math.PI/2-.16);
    write(arm,'rotation',i,mul(q('x',-swing-.55*jump-(side==='Right'?1.0*reach:0)),q('z',down)));
    write(elbow,'rotation',i,q('y',sign*(.09+.35*jump+(side==='Right'?.45*reach:0))));
    write(thigh,'rotation',i,q('x',swing-.42*jump-.80*stance));
    write(knee,'rotation',i,q('x',Math.max(0,-swing)*.85+.80*jump+1.35*stance));
    write(foot,'rotation',i,q('x',-.30*jump-.55*stance));
   }
  }
  return {name,times,tracks:[...tracks.values()]};
 });
 return {bones,triangles,clips};
}
export function encodeRiggedGlb(rig,colors,id){
 const {bones,triangles,clips}=rig,parts=[],views=[],accessors=[],meshes=[],materials=[];
 const nodes=bones.map(b=>({name:b.name,translation:b.translation,children:[]}));
 bones.forEach((b,i)=>{if(b.parent>=0)nodes[b.parent].children.push(i)});
 for(const n of nodes)if(!n.children.length)delete n.children;
 let offset=0;
 function store(values,type,componentType=5126,target,bounds=false){
  const countPer={SCALAR:1,VEC3:3,VEC4:4,MAT4:16}[type],size=componentType===5123?2:4;
  const raw=Buffer.alloc(values.length*size);values.forEach((v,i)=>componentType===5123?raw.writeUInt16LE(v,i*size):raw.writeFloatLE(v,i*size));
  const pad=(4-offset%4)%4;if(pad){parts.push(Buffer.alloc(pad));offset+=pad}
  const index=views.length;views.push({buffer:0,byteOffset:offset,byteLength:raw.length,...(target?{target}:{})});parts.push(raw);offset+=raw.length;
  const a={bufferView:index,componentType,count:values.length/countPer,type};
  if(bounds){a.min=Array(countPer).fill(Infinity);a.max=Array(countPer).fill(-Infinity);values.forEach((v,i)=>{const j=i%countPer;a.min[j]=Math.min(a.min[j],v);a.max[j]=Math.max(a.max[j],v)})}
  accessors.push(a);return accessors.length-1;
 }
 const keys=[...new Set(triangles.map(t=>t.color))],meshNodes=[];
 for(const color of keys){
  const ts=triangles.filter(t=>t.color===color),positions=ts.flatMap(t=>t.v.flat()),normals=ts.flatMap(t=>[...t.n,...t.n,...t.n]),joint=ts.flatMap(t=>Array.from({length:3},()=>[t.joint,0,0,0]).flat()),weights=ts.flatMap(()=>[1,0,0,0,1,0,0,0,1,0,0,0]);
  const attributes={POSITION:store(positions,'VEC3',5126,34962,true),NORMAL:store(normals,'VEC3',5126,34962),JOINTS_0:store(joint,'VEC4',5123,34962),WEIGHTS_0:store(weights,'VEC4',5126,34962)};
  const material=materials.length;materials.push({name:color,pbrMetallicRoughness:{baseColorFactor:[...colors[color],1],metallicFactor:0,roughnessFactor:.85}});
  meshNodes.push(nodes.length);nodes.push({mesh:meshes.length,skin:0,name:'Proxy_'+color});meshes.push({primitives:[{attributes,material,mode:4}]});
 }
 const inverse=store(bones.flatMap(b=>[1,0,0,0,0,1,0,0,0,0,1,0,-b.position[0],-b.position[1],-b.position[2],1]),'MAT4');
 const animations=clips.map(clip=>{
  const input=store(clip.times,'SCALAR',5126,undefined,true),samplers=[],channels=[];
  for(const t of clip.tracks){const output=store(t.values.flat(),t.path==='rotation'?'VEC4':'VEC3');channels.push({sampler:samplers.length,target:{node:t.joint,path:t.path}});samplers.push({input,output,interpolation:'LINEAR'})}
  return {name:clip.name,samplers,channels};
 });
 const doc={asset:{version:'2.0',generator:'WarLike Prototyping Kit'},scene:0,scenes:[{nodes:[0,...meshNodes]}],nodes,meshes,materials,skins:[{name:'Prototype segmented humanoid',skeleton:0,joints:bones.map((_,i)=>i),inverseBindMatrices:inverse}],animations,buffers:[{byteLength:offset}],bufferViews:views,accessors,extras:{prototypeId:id,unit:'m',upAxis:'Y',pivot:'ground-center',static:false,rigType:'segmented-single-influence'}};
 const json=Buffer.from(JSON.stringify(doc)),padded=Buffer.concat([json,Buffer.alloc((4-json.length%4)%4,32)]),bin=Buffer.concat(parts),header=Buffer.alloc(20),binHead=Buffer.alloc(8);
 header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(28+padded.length+bin.length,8);header.writeUInt32LE(padded.length,12);header.write('JSON',16);binHead.writeUInt32LE(bin.length);binHead.write('BIN\0',4);
 return Buffer.concat([header,padded,binHead,bin]);
}
