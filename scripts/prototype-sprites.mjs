// Sprite frames use the same local skeletal tracks as the exported GLB.
import {writeFile} from 'node:fs/promises';
import path from 'node:path';
const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]);
const mul=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
function rotate(q,v){return mul(mul(q,[...v,0]),[-q[0],-q[1],-q[2],q[3]]).slice(0,3)}
export function poseTriangles(rig,clip,i){
 const local=rig.bones.map(b=>({t:b.translation,q:[0,0,0,1]}));
 for(const track of clip.tracks)local[track.joint][track.path==='rotation'?'q':'t']=track.values[i];
 const world=[];
 rig.bones.forEach((b,j)=>{const a=local[j],p=world[b.parent];world.push(p?{q:mul(p.q,a.q),t:add(p.t,rotate(p.q,a.t))}:a)});
 return rig.triangles.map(t=>{const b=rig.bones[t.joint],w=world[t.joint];return {...t,n:rotate(w.q,t.n),v:t.v.map(v=>add(w.t,rotate(w.q,sub(v,b.position))))}});
}
export async function makeRigSprites({rig,slug,out,prefix,render,hash,author,sourceUrl}){
 const poses=rig.clips.map(clip=>({clip,poses:clip.times.map((_,i)=>poseTriangles(rig,clip,i))}));
 const assets=[];
 for(const [view,label,profile] of [['side','Profil',true],['top','Dessus',false],['iso','Isométrique',false]]){
  // Union of all clip poses: no per-frame resizing or drifting pivots.
  const all=poses.flatMap(c=>c.poses.flat());
  const frameBounds=render(all,view,profile,null,true).bounds;
  const frames={},clipDurations={},clipFps={};
  let cover;
  for(const {clip,poses:pp} of poses){
   const key=clip.name.toLowerCase(),loop=['idle','walk','run'].includes(key),count=pp.length-(loop?1:0);
   frames[key]=[];clipDurations[key]=clip.times.at(-1);clipFps[key]=(pp.length-1)/clip.times.at(-1);
   for(let i=0;i<count;i++){
    const img=render(pp[i],view,profile,frameBounds),file=slug+'-anim-'+view+'-'+key+'-'+i+'.png';
    await writeFile(path.join(out,file),img.bytes);frames[key].push(prefix+file);if(!cover)cover={img,file};
   }
  }
  const {img,file}=cover;
  assets.push({id:'free-warlike-prototype-'+slug+'-anim-'+view,name:slug.endsWith('-a')?'Mannequin A animé · '+label:'Mannequin B animé · '+label,category:'Characters',pack:'warlike-prototype-animated-'+view,packName:'Prototype · Animations · '+label,sourceType:'png',spriteUrl:prefix+file,width:img.width,height:img.height,pivot:img.pivot,pixelsPerMeter:64,projection:view,sha256:hash(img.bytes),license:'CC0-1.0',author,sourceUrl,frames,clipDurations,clipFps});
 }
 return assets;
}
const effects=[['pulse','Impulsion','charge',[77,187,255]],['impact','Impact stylisé','explode',[255,181,74]],['smoke','Fumée','burn',[170,184,199]],['heal','Soin','shine',[75,235,144]],['portal','Portail','spin',[178,104,255]],['spark','Étincelles','twinkle',[255,229,111]]];
export async function makeEffects({out,prefix,png,hash,author,sourceUrl}){
 const assets=[];
 for(const [id,name,clip,color] of effects){
  const frames=[];let cover;
  for(let f=0;f<8;f++){
   const w=96,h=96,t=f/7,pixels=Buffer.alloc(w*h*4);
   function dot(x,y,r,alpha){
    for(let j=Math.max(0,Math.floor(y-r));j<Math.min(h,Math.ceil(y+r));j++)for(let i=Math.max(0,Math.floor(x-r));i<Math.min(w,Math.ceil(x+r));i++){
     const d=Math.hypot(i+.5-x,j+.5-y)/r;if(d>=1)continue;
     const at=(j*w+i)*4,a=Math.round(255*Math.max(0,Math.min(1,alpha*(1-d))));
     if(a>pixels[at+3])pixels.set([...color,a],at);
    }
   }
   if(id==='smoke')for(let k=0;k<6;k++)dot(48+Math.sin(k*2.4+t*2)*9,67-k*7-t*14,10+t*7+k*.7,.8-.5*t);
   else if(id==='heal')for(let k=0;k<8;k++){const a=k*Math.PI/4+t*2;dot(48+Math.cos(a)*17,64-t*25+Math.sin(a)*8,5,.9-.4*t)}
   else if(id==='spark'||id==='impact')for(let k=0;k<12;k++){const a=k*Math.PI/6;const r=4+t*(id==='impact'?32:24);dot(48+Math.cos(a)*r,48+Math.sin(a)*r,5-(t*2),1-.7*t)}
   else {const r=id==='portal'?22+3*Math.sin(t*2*Math.PI):7+30*t;for(let k=0;k<48;k++){const a=k*Math.PI/24+t*2;dot(48+Math.cos(a)*r,48+Math.sin(a)*r,4+(id==='portal'?2*Math.sin(a*3+t*6):0),id==='portal'?.8:.95-.65*t)}}
   const bytes=png(w,h,pixels),file='vfx-'+id+'-'+f+'.png';await writeFile(path.join(out,file),bytes);frames.push(prefix+file);if(f===3)cover={bytes,file};
  }
  assets.push({id:'free-warlike-prototype-vfx-'+id,name:'Prototype VFX · '+name,category:'Effects',pack:'warlike-prototype-vfx',packName:'Prototype · VFX 2D',sourceType:'png',spriteUrl:prefix+cover.file,width:96,height:96,pivot:{x:48,y:48},pixelsPerMeter:64,sha256:hash(cover.bytes),license:'CC0-1.0',author,sourceUrl,frames:{[clip]:frames},clipFps:{[clip]:8}});
 }
 return assets;
}
