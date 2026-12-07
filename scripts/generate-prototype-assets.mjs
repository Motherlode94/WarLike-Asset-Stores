// Original greybox meshes and true orthographic sprites. No external assets or runtime dependency.
import {mkdir,writeFile} from 'node:fs/promises';
import {deflateSync} from 'node:zlib';
import {makeRigSprites,makeEffects} from './prototype-sprites.mjs';
import {buildMannequin,encodeRiggedGlb,prototypeClipNames} from './prototype-rig.mjs';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const output=path.join(root,'assets/free/warlike-genre-packs/prototype');
const prefix='./assets/free/warlike-genre-packs/prototype/';
const author='WarLike Prototyping Kit', sourceUrl='https://github.com/Motherlode94/WarLike-Asset-Stores';
const colors={grey:[.63,.69,.74],dark:[.24,.30,.38],light:[.86,.89,.92],blue:[.27,.55,.82],green:[.35,.72,.54],orange:[.96,.55,.25],yellow:[.95,.79,.27],purple:[.65,.45,.82],red:[.88,.32,.32]};
const sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=a=>{const n=Math.hypot(...a);return n>1e-10?a.map(v=>v/n):[0,0,0]};
const avg=vs=>[0,1,2].map(i=>vs.reduce((s,v)=>s+v[i],0)/vs.length);
function shape(){
 const triangles=[];
 function poly(vs,faces,color){
  const center=avg(vs);
  for(const f of faces){
   let a=vs[f[0]];
   for(let j=1;j<f.length-1;j++){
    let b=vs[f[j]],c=vs[f[j+1]],n=unit(cross(sub(b,a),sub(c,a)));
    if(!Math.hypot(...n))continue;
    if(dot(n,sub(avg([a,b,c]),center))<0){[b,c]=[c,b];n=n.map(v=>-v)}
    triangles.push({v:[a,b,c],n,color});
   }
  }
 }
 function box(x,y,z,w,h,d,c='grey'){
  const v=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]].map(([a,b,e])=>[x+a*w/2,y+b*h/2,z+e*d/2]);
  poly(v,[[0,1,2,3],[4,5,6,7],[0,1,5,4],[3,2,6,7],[0,3,7,4],[1,2,6,5]],c);
 }
 function lathe(x,y,z,rings,c='grey',axis='y',sides=20){
  // Rings are [height,radius]. End caps are added only for nonzero radii.
  const vs=[],faces=[];
  for(const [h,r] of rings)for(let k=0;k<sides;k++){
   const a=k*2*Math.PI/sides,u=r*Math.cos(a),v=r*Math.sin(a);
   vs.push(axis==='x'?[x+h,y+u,z+v]:axis==='z'?[x+u,y+v,z+h]:[x+u,y+h,z+v]);
  }
  for(let i=0;i<rings.length-1;i++)for(let j=0;j<sides;j++){
   const a=i*sides+j,b=i*sides+(j+1)%sides;faces.push([a,b,b+sides,a+sides]);
  }
  if(rings[0][1]>0)faces.push(Array.from({length:sides},(_,i)=>i));
  if(rings.at(-1)[1]>0)faces.push(Array.from({length:sides},(_,i)=>(rings.length-1)*sides+i));
  poly(vs,faces,c);
 }
 function sphere(x,y,z,r,c='grey'){lathe(x,y,z,Array.from({length:13},(_,i)=>[-r*Math.cos(i*Math.PI/12),i===0||i===12?0:r*Math.sin(i*Math.PI/12)]),c)}
 function capsule(x,y,z,r,h,c='grey'){
  const half=Math.max(0,h/2-r),rings=[];
  for(let i=0;i<=6;i++){const a=i*Math.PI/12;rings.push([-half-r*Math.cos(a),i===0?0:r*Math.sin(a)])}
  for(let i=0;i<=6;i++){const a=i*Math.PI/12;rings.push([half+r*Math.sin(a),i===6?0:r*Math.cos(a)])}
  lathe(x,y,z,rings,c);
 }
 function ramp(w,h,d,c='grey'){poly([[-w/2,0,-d/2],[w/2,0,-d/2],[-w/2,0,d/2],[w/2,0,d/2],[-w/2,h,d/2],[w/2,h,d/2]],[[0,1,3,2],[0,2,4],[1,3,5],[2,3,5,4],[0,1,5,4]],c)}
 return {triangles,box,lathe,sphere,capsule,ramp,poly};
}
const packs={
 primitives:'Primitives',level:'Level Design',characters:'Mannequins statiques',vehicles:'Véhicules prototypes',nature:'Environnement',props:'Objets de gameplay',materials:'Surfaces de mesure',markers:'Repères',roads:'Routes et infrastructures'
};
const definitions=[];
function add(id,name,pack,category,make){definitions.push({id,name,pack,category,make})}
add('cube','Cube · 1 m','primitives','Props',s=>s.box(0,.5,0,1,1,1));
add('block','Bloc · 2 × 1 × 1 m','primitives','Props',s=>s.box(0,.5,0,2,1,1));
add('sphere','Sphère · diamètre 1 m','primitives','Props',s=>s.sphere(0,.5,0,.5,'blue'));
add('capsule','Capsule · 1,8 m','primitives','Props',s=>s.capsule(0,.9,0,.3,1.8,'blue'));
add('cylinder','Cylindre · 1 m','primitives','Props',s=>s.lathe(0,.5,0,[[-.5,.5],[.5,.5]],'green'));
add('cone','Cône · 1 m','primitives','Props',s=>s.lathe(0,0,0,[[0,.5],[1,0]],'orange'));
add('pyramid','Pyramide · 1 m','primitives','Props',s=>s.poly([[-.5,0,-.5],[.5,0,-.5],[.5,0,.5],[-.5,0,.5],[0,1,0]],[[0,1,2,3],[0,1,4],[1,2,4],[2,3,4],[3,0,4]],'yellow'));
add('plane','Dalle · 2 × 2 m','primitives','Terrain',s=>s.box(0,.025,0,2,.05,2,'light'));
add('wall','Mur · 4 × 3 m','level','Buildings',s=>s.box(0,1.5,0,4,3,.2));
add('floor','Sol · 4 × 4 m','level','Terrain',s=>s.box(0,.1,0,4,.2,4,'grey'));
add('platform','Plateforme surélevée','level','Terrain',s=>{s.box(0,1,0,2,.2,2,'blue');for(const x of [-.85,.85])for(const z of [-.85,.85])s.box(x,.45,z,.2,.9,.2,'dark')});
add('stairs','Escalier · 8 marches','level','Buildings',s=>{for(let i=0;i<8;i++)s.box(0,(i+1)*.09,-1.05+i*.3,1.5,(i+1)*.18,.3,i%2?'grey':'light')});
add('ramp','Rampe · 2 × 3 m','level','Terrain',s=>s.ramp(2,1,3,'green'));
add('pillar','Pilier · 3 m','level','Buildings',s=>s.box(0,1.5,0,.45,3,.45));
add('doorframe','Encadrement de porte','level','Buildings',s=>{for(const x of [-.65,.65])s.box(x,1.2,0,.2,2.4,.25,'blue');s.box(0,2.3,0,1.5,.2,.25,'blue')});
add('windowframe','Encadrement de fenêtre','level','Buildings',s=>{for(const x of [-.65,.65])s.box(x,1.5,0,.15,1.5,.2,'green');for(const y of [.8,2.2])s.box(0,y,0,1.45,.15,.2,'green')});
add('corridor','Module de couloir','level','Buildings',s=>{s.box(0,.1,0,2.4,.2,3);for(const x of [-1.1,1.1])s.box(x,1.5,0,.2,3,3,'light')});
add('arch','Portique cintré','level','Buildings',s=>{for(const x of [-.85,.85])s.box(x,.85,0,.25,1.7,.3);for(let i=0;i<=12;i++){const a=i*Math.PI/12;s.box(.85*Math.cos(a),1.7+.85*Math.sin(a),0,.28,.28,.3,'light')}});
add('cover','Bloc de couverture','level','Props',s=>s.box(0,.55,0,2,1.1,.45,'orange'));
add('mannequin-a','Mannequin A · statique','characters','Characters',s=>mannequin(s,1.8,.43,'blue'));
add('mannequin-b','Mannequin B · statique','characters','Characters',s=>mannequin(s,1.65,.36,'purple'));
function mannequin(s,h,w,c){
 const k=h/1.8;s.sphere(0,1.65*k,0,.13*k,'light');s.box(0,1.23*k,0,w,.46*k,.22*k,c);s.box(0,.91*k,0,w*.85,.18*k,.25*k,c);
 for(const side of [-1,1]){s.capsule(side*(w/2+.065),1.15*k,0,.075*k,.63*k,'light');s.capsule(side*w*.25,.45*k,0,.085*k,.83*k,c);s.box(side*w*.25,.055*k,.055,.17*k,.11*k,.27*k,'dark')}
}
function car(s,w,d,h,c){s.box(0,.47,0,w,.42,d,c);s.box(0,.47+h/2,-d*.1,w*.8,h,d*.47,'light');for(const x of [-w/2,w/2])for(const z of [-d*.31,d*.31])s.lathe(x,.29,z,[[-.12,.29],[.12,.29]],'dark','x',16)}
add('car','Voiture prototype','vehicles','Vehicles',s=>car(s,1.6,3.8,.8,'blue'));
add('truck','Camion prototype','vehicles','Vehicles',s=>{car(s,2.1,5,1.1,'orange');s.box(0,1.15,-1.25,2,1.3,2.2,'grey')});
add('chassis','Châssis à roues','vehicles','Vehicles',s=>{s.box(0,.42,0,1.5,.25,3,'dark');for(const x of [-.85,.85])for(const z of [-1,1])s.lathe(x,.32,z,[[-.16,.32],[.16,.32]],'light','x',16)});
add('wheel','Roue · diamètre 0,7 m','vehicles','Vehicles',s=>s.lathe(0,.35,0,[[-.15,.35],[.15,.35]],'dark','z',24));
add('tree','Arbre proxy','nature','Nature',s=>{s.lathe(0,0,0,[[0,.16],[2,.10]],'dark');s.sphere(0,2.25,0,.85,'green')});
add('rock','Rocher proxy','nature','Nature',s=>s.lathe(0,0,0,[[0,.55],[.35,.75],[.78,.44],[.98,.12]],'grey','y',7));
add('bush','Buisson proxy','nature','Nature',s=>{for(const x of [-.38,0,.38])s.sphere(x,.38,0,.38,'green')});
add('crate','Caisse prototype','props','Props',s=>{s.box(0,.5,0,1,1,1,'orange');for(const x of [-.42,.42])s.box(x,.5,0,.12,1.03,1.03,'dark')});
add('door','Porte prototype · 2 m','props','Props',s=>{s.box(0,1,0,.9,2,.12,'blue');s.sphere(.33,1,.10,.06,'yellow')});
add('switch','Interrupteur proxy','props','Props',s=>{s.box(0,.12,0,.6,.24,.6,'dark');s.box(0,.3,0,.25,.16,.25,'red')});
add('coin','Jeton de collecte','props','Props',s=>s.lathe(0,.36,0,[[-.045,.35],[.045,.35]],'yellow','z',24));
add('key','Clé de collecte','props','Props',s=>{s.lathe(-.3,.25,0,[[-.07,.23],[.07,.23]],'yellow','z',16);s.box(.12,.25,0,.65,.14,.12,'yellow');s.box(.34,.15,0,.13,.25,.12,'yellow')});
add('chest','Coffre prototype','props','Props',s=>{s.box(0,.35,0,1,.7,.7,'orange');s.box(0,.76,0,1.05,.14,.75,'dark');s.box(0,.51,.38,.16,.23,.06,'yellow')});
add('grid','Grille métrique · 4 × 4 m','materials','Terrain',s=>{s.box(0,.045,0,4,.09,4,'dark');for(let i=0;i<4;i++)for(let j=0;j<4;j++)s.box(i-1.5,.095,j-1.5,.96,.01,.96,'light')});
add('checker','Damier · 4 × 4 m','materials','Terrain',s=>{for(let i=0;i<4;i++)for(let j=0;j<4;j++)s.box(i-1.5,.05,j-1.5,1,.1,1,(i+j)%2?'grey':'dark')});
for(const c of ['blue','green','orange','red'])add('surface-'+c,'Dalle couleur · '+({blue:'bleu',green:'vert',orange:'orange',red:'rouge'}[c]),'materials','Terrain',s=>s.box(0,.05,0,2,.1,2,c));
for(const [id,name,c] of [['spawn','Point de départ','green'],['checkpoint','Checkpoint','blue'],['objective','Objectif','yellow'],['interaction','Interaction','purple'],['hazard','Zone de danger','red']]){
 add(id,name+' · repère visuel','markers','Props',s=>{s.lathe(0,0,0,[[0,.55],[.12,.55]],'dark');s.lathe(0,.12,0,[[0,.12],[.7,.12]],c);s.lathe(0,.82,0,[[0,.30],[.45,0]],c,'y',4)});
}
add('road','Route droite · 4 m','roads','Terrain',s=>{s.box(0,.05,0,4,.1,4,'dark');for(const z of [-1.5,-.5,.5,1.5])s.box(0,.105,z,.08,.01,.5,'light')});
add('crossroad','Carrefour · 4 m','roads','Terrain',s=>{s.box(0,.05,0,4,.1,4,'dark');for(const v of [-1.6,1.6]){s.box(v,.105,0,.5,.01,.08,'light');s.box(0,.105,v,.08,.01,.5,'light')}});
add('bridge','Pont prototype','roads','Buildings',s=>{s.box(0,.5,0,2,.2,4,'grey');for(const x of [-.95,.95])s.box(x,.85,0,.1,.5,4,'light')});
add('terrain','Bloc de terrain · 4 m','roads','Terrain',s=>{s.box(0,.45,0,4,.9,4,'grey');s.box(0,.95,0,4,.1,4,'green')});


// P04: modular building blocks on a metric grid. All new identities; no historical asset is replaced.
// Every grid line is geometry, not a misleading placeholder or a shader.
function gridPanel(s,w,d,step,c='light'){
 s.box(0,.045,0,w,.09,d,'dark');
 const thickness=.018;
 for(let x=-w/2;x<=w/2+1e-8;x+=step)s.box(Math.min(w/2-thickness/2,Math.max(-w/2+thickness/2,x)),.095,0,thickness,.01,d,c);
 for(let z=-d/2;z<=d/2+1e-8;z+=step)s.box(0,.101,Math.min(d/2-thickness/2,Math.max(-d/2+thickness/2,z)),w,.002,thickness,c);
}
add('grid-1m','Grille métrique · 1 m / 10 cm','materials','Terrain',s=>gridPanel(s,1,1,.1,'green'));
add('grid-2m','Grille métrique · 2 m / 25 cm','materials','Terrain',s=>gridPanel(s,2,2,.25,'blue'));
add('grid-8m','Grille métrique · 8 m / 1 m','materials','Terrain',s=>gridPanel(s,8,8,1,'yellow'));
add('wall-2m','Mur modulaire · 2 × 3 m','level','Buildings',s=>s.box(0,1.5,0,2,3,.2));
add('wall-corner','Angle de mur · 2 × 2 m','level','Buildings',s=>{s.box(0,1.5,-.9,2,3,.2);s.box(-.9,1.5,.1,.2,3,1.8)});
add('wall-door','Mur avec passage · 4 × 3 m','level','Buildings',s=>{for(const x of [-1.25,1.25])s.box(x,1.5,0,1.5,3,.2);s.box(0,2.6,0,1,.8,.2,'blue')});
add('wall-window','Mur avec fenêtre · 4 × 3 m','level','Buildings',s=>{for(const x of [-1.35,1.35])s.box(x,1.5,0,1.3,3,.2);s.box(0,.5,0,1.4,1,.2);s.box(0,2.6,0,1.4,.8,.2,'green')});
add('half-wall','Muret · 4 × 1 m','level','Buildings',s=>{s.box(0,.45,0,4,.9,.2);s.box(0,.95,0,4,.1,.3,'light')});
add('stairs-landing','Escalier avec palier · 2 m','level','Buildings',s=>{for(let i=0;i<5;i++)s.box(0,(i+1)*.1,-.8+i*.4,2,(i+1)*.2,.4,'grey');s.box(0,.5,1.2,2,1,.8,'blue')});
add('roof-gable','Toiture à deux pans · 4 m','level','Buildings',s=>s.poly([[-2,0,-2],[2,0,-2],[0,1.2,-2],[-2,0,2],[2,0,2],[0,1.2,2]],[[0,1,2],[3,4,5],[0,1,4,3],[0,2,5,3],[1,2,5,4]],'orange'));
add('platform-bridge','Passerelle modulaire · 4 m','level','Terrain',s=>{s.box(0,.08,0,4,.16,1.5,'grey');for(const x of [-1.9,-.6,.6,1.9])for(const z of [-.7,.7])s.box(x,.55,z,.1,1.1,.1,'dark');for(const z of [-.7,.7])s.box(0,1.05,z,4,.12,.1,'yellow')});
add('road-corner','Route en angle · 4 × 4 m','roads','Terrain',s=>{s.box(-1,.05,0,2,.1,4,'dark');s.box(1,.05,1,2,.1,2,'dark');for(const z of [-1.5,-.5,.5])s.box(-1,.105,z,.08,.01,.5,'light');for(const x of [0,1,1.6])s.box(x,.105,1,.45,.01,.08,'light')});

function glb(triangles,id){
 const parts=[],views=[],accessors=[],meshes=[],nodes=[],materials=[],keys=[...new Set(triangles.map(t=>t.color))];let offset=0;
 function store(values,bounds){
  const raw=Buffer.alloc(values.length*4);values.forEach((v,i)=>raw.writeFloatLE(v,i*4));const view=views.length;views.push({buffer:0,byteOffset:offset,byteLength:raw.length,target:34962});parts.push(raw);offset+=raw.length;
  const accessor={bufferView:view,componentType:5126,count:values.length/3,type:'VEC3'};
  if(bounds){accessor.min=[Infinity,Infinity,Infinity];accessor.max=[-Infinity,-Infinity,-Infinity];for(let i=0;i<values.length;i++){const j=i%3;accessor.min[j]=Math.min(accessor.min[j],values[i]);accessor.max[j]=Math.max(accessor.max[j],values[i])}}
  accessors.push(accessor);return accessors.length-1;
 }
 for(const color of keys){
  const ts=triangles.filter(t=>t.color===color);
  const position=store(ts.flatMap(t=>t.v.flat()),true),normal=store(ts.flatMap(t=>[...t.n,...t.n,...t.n]),false);
  const material=materials.length;materials.push({name:color,pbrMetallicRoughness:{baseColorFactor:[...colors[color],1],metallicFactor:0,roughnessFactor:.85}});
  nodes.push({mesh:meshes.length,name:color});meshes.push({primitives:[{attributes:{POSITION:position,NORMAL:normal},material,mode:4}]});
 }
 const doc={asset:{version:'2.0',generator:author},scene:0,scenes:[{nodes:nodes.map((_,i)=>i)}],nodes,meshes,materials,buffers:[{byteLength:offset}],bufferViews:views,accessors,extras:{prototypeId:id,unit:'m',upAxis:'Y',pivot:'ground-center',static:true}};
 const json=Buffer.from(JSON.stringify(doc));const padded=Buffer.concat([json,Buffer.alloc((4-json.length%4)%4,32)]),bin=Buffer.concat(parts),header=Buffer.alloc(28);
 header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(28+padded.length+bin.length,8);header.writeUInt32LE(padded.length,12);header.write('JSON',16);
 const binHead=Buffer.alloc(8);binHead.writeUInt32LE(bin.length);binHead.write('BIN\0',4);
 return Buffer.concat([header.subarray(0,20),padded,binHead,bin]);
}
const crcTable=Uint32Array.from({length:256},(_,n)=>{let c=n;for(let j=0;j<8;j++)c=(c&1)?0xedb88320^(c>>>1):c>>>1;return c>>>0});
function png(w,h,pixels){
 function chunk(name,data){const type=Buffer.from(name),len=Buffer.alloc(4),end=Buffer.alloc(4);len.writeUInt32BE(data.length);let c=0xffffffff;for(const b of Buffer.concat([type,data]))c=crcTable[(c^b)&255]^(c>>>8);end.writeUInt32BE((c^0xffffffff)>>>0);return Buffer.concat([len,type,data,end])}
 const raw=Buffer.alloc(h*(w*4+1));for(let y=0;y<h;y++)pixels.copy(raw,y*(w*4+1)+1,y*w*4,(y+1)*w*4);
 const head=Buffer.alloc(13);head.writeUInt32BE(w);head.writeUInt32BE(h,4);head[8]=8;head[9]=6;
 return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',head),chunk('IDAT',deflateSync(raw)),chunk('IEND',Buffer.alloc(0))]);
}
function render(triangles,view,vehicle=false,bounds=null,boundsOnly=false){
 // Orthographic CPU rasterizer: exact source mesh, depth buffer, transparent background.
 const project=([x,y,z])=>view==='iso'?[(x-z)*Math.SQRT1_2,-y*Math.sqrt(2/3)+(x+z)/Math.sqrt(6),(x+y+z)/Math.sqrt(3)]:view==='top'?[x,z,y]:vehicle?[z,-y,x]:[x,-y,z];
 let min,max;
 if(bounds){({min,max}=bounds)}else{min=[Infinity,Infinity];max=[-Infinity,-Infinity];for(const t of triangles)for(const v of t.v){const p=project(v);for(let i=0;i<2;i++){min[i]=Math.min(min[i],p[i]);max[i]=Math.max(max[i],p[i])}}}
 if(boundsOnly)return {bounds:{min,max}};
 const scale=64,pad=6,w=Math.max(16,Math.ceil((max[0]-min[0])*scale)+pad*2),h=Math.max(16,Math.ceil((max[1]-min[1])*scale)+pad*2);
 const pixels=Buffer.alloc(w*h*4),depth=new Float64Array(w*h).fill(-Infinity);
 const p=v=>{const [x,y,z]=project(v);return [(x-min[0])*scale+pad,(y-min[1])*scale+pad,z]};
 for(const t of triangles){
  const [a,b,c]=t.v.map(p),den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);if(Math.abs(den)<1e-8)continue;
  const shade=.57+.43*Math.max(0,dot(t.n,unit([.4,.85,.7]))),rgb=colors[t.color].map(v=>Math.round(v*shade*255));
  for(let y=Math.max(0,Math.floor(Math.min(a[1],b[1],c[1])));y<Math.min(h,Math.ceil(Math.max(a[1],b[1],c[1])));y++)for(let x=Math.max(0,Math.floor(Math.min(a[0],b[0],c[0])));x<Math.min(w,Math.ceil(Math.max(a[0],b[0],c[0])));x++){
   const u=((b[1]-c[1])*(x+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/den,v=((c[1]-a[1])*(x+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/den,ww=1-u-v;
   if(Math.min(u,v,ww)<-1e-7)continue;const z=u*a[2]+v*b[2]+ww*c[2],i=y*w+x;if(z<depth[i])continue;depth[i]=z;pixels.set([...rgb,255],i*4);
  }
 }
 const origin=project([0,0,0]);return {bytes:png(w,h,pixels),width:w,height:h,pivot:{x:(origin[0]-min[0])*scale+pad,y:(origin[1]-min[1])*scale+pad}};
}
const hash=b=>createHash('sha256').update(b).digest('hex');
export async function generatePrototypeAssets(out=output){
 await mkdir(out,{recursive:true});const models=[],sprites=[];
 for(const d of definitions){
  const s=shape();d.make(s);const ts=s.triangles;const bottom=Math.min(...ts.flatMap(t=>t.v.map(v=>v[1])));for(const t of ts)t.v=t.v.map(([x,y,z])=>[x,y-bottom,z]);const bytes=glb(ts,d.id),id='warlike-prototype-'+d.id,file=d.id+'.glb',pack='warlike-prototype-'+d.pack,packName='Prototype · '+packs[d.pack];
  await writeFile(path.join(out,file),bytes);
  for(const [view,label] of [['side',d.category==='Vehicles'?'Profil':'Face'],['top','Dessus'],['iso','Isométrique']]){
   const img=render(ts,view,d.category==='Vehicles'),name=d.id+'-'+view+'.png';
   await writeFile(path.join(out,name),img.bytes);
   sprites.push({id:'free-'+id+'-'+view,name:d.name+' · '+label,category:d.category,pack:pack+'-'+view,packName:packName+' · '+label,sourceType:'png',spriteUrl:prefix+name,width:img.width,height:img.height,pivot:img.pivot,pixelsPerMeter:64,projection:view,sha256:hash(img.bytes),license:'CC0-1.0',author,sourceUrl,frames:{}});
  }
  models.push({id,name:d.name,category:d.category,pack,packName,shape:'glb',url:prefix+file,thumbnailUrl:prefix+d.id+'-iso.png',license:'CC0-1.0',author,sourceUrl,animationClips:[],bytes:bytes.length,sha256:hash(bytes),triangles:ts.length,notes:'Proxy statique original, mètres, pivot au sol. Sans logique de gameplay ni rig.',materialSlots:[...new Set(ts.map(t=>t.color))].map((name,index)=>({index,name,baseColorFactor:[...colors[name],1],roughnessFactor:.85,metallicFactor:0})),prototype:true});
 }
 // Append new identities; the two original static mannequins remain byte-for-byte unchanged.
 for(const [slug,name,h,w,color] of [['mannequin-rig-a','Mannequin A · riggé',1.8,.43,'blue'],['mannequin-rig-b','Mannequin B · riggé',1.65,.36,'purple']]){
  const rig=buildMannequin(shape,h,w,color),ts=rig.triangles,id='warlike-prototype-'+slug,bytes=encodeRiggedGlb(rig,colors,id),file=slug+'.glb',pack='warlike-prototype-rigged',packName='Prototype · Mannequins riggés';
  await writeFile(path.join(out,file),bytes);
  for(const [view,label] of [['side','Face'],['top','Dessus'],['iso','Isométrique']]){
   const img=render(ts,view),nameFile=slug+'-'+view+'.png';
   await writeFile(path.join(out,nameFile),img.bytes);
   sprites.push({id:'free-'+id+'-'+view,name:name+' · '+label,category:'Characters',pack:pack+'-'+view,packName:packName+' · '+label,sourceType:'png',spriteUrl:prefix+nameFile,width:img.width,height:img.height,pivot:img.pivot,pixelsPerMeter:64,projection:view,sha256:hash(img.bytes),license:'CC0-1.0',author,sourceUrl,frames:{}});
  }
  sprites.push(...await makeRigSprites({rig,slug,out,prefix,render,hash,author,sourceUrl}));
  models.push({id,name,category:'Characters',pack,packName,shape:'glb',url:prefix+file,thumbnailUrl:prefix+slug+'-iso.png',license:'CC0-1.0',author,sourceUrl,animationClips:prototypeClipNames,bytes:bytes.length,sha256:hash(bytes),triangles:ts.length,notes:'Mannequin segmenté, skin rigide à une influence, T-pose, six clips originaux sur place. PNG statiques. Retargeting et lecture Engine à certifier.',prototype:true});
 }
 sprites.push(...await makeEffects({out,prefix,png,hash,author,sourceUrl}));
 await writeFile(path.join(out,'models.json'),JSON.stringify(models,null,2)+'\n');
 await writeFile(path.join(out,'sprites.json'),JSON.stringify(sprites,null,2)+'\n');
 await writeFile(path.join(out,'LICENSE.txt'),'WarLike Prototyping Kit — original assets dedicated to CC0 1.0 Universal. https://creativecommons.org/publicdomain/zero/1.0/\n');
 return {models,sprites};
}
