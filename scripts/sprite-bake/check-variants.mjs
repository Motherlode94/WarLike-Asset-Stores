// Every Engine page of the given glb-<collection> folders, recoloured in Chrome exactly as the Store does it
// (recolorPixels + canvas PNG, « hiver » preset): the variant must stay under the 1 MB Engine import limit.
// Usage: WARLIKE_ENGINE=<Engine checkout> WARLIKE_STORE=<Store checkout> node check-variants.mjs glb-<collection>…
import {createServer} from 'node:http';import {readFile} from 'node:fs/promises';import path from 'node:path';
const {chromium}=await import(path.join(process.env.WARLIKE_ENGINE||'../WarLike-Engine','node_modules','playwright','index.mjs'));
const store=path.resolve(process.env.WARLIKE_STORE||'.');
const s=createServer(async(q,r)=>{try{const f=path.join(store,decodeURIComponent(new URL(q.url,'http://x').pathname));r.setHeader('Content-Type',f.endsWith('.js')?'text/javascript':f.endsWith('.json')?'application/json':f.endsWith('.png')?'image/png':'text/html');r.end(await readFile(f))}catch{r.writeHead(404).end()}});
await new Promise(r=>s.listen(0,'127.0.0.1',r));const o='http://127.0.0.1:'+s.address().port;
const b=await chromium.launch({executablePath:process.env.WARLIKE_CHROMIUM||undefined,args:['--no-sandbox']});const p=await b.newPage();await p.goto(o+'/2d.html').catch(()=>{});
const res=await p.evaluate(async(colls)=>{const S=await import('/sprite-sheet.js');const out=[];
 for(const c of colls){const list=await (await fetch('/assets/free/warlike-originals-2d/'+c+'/sprites.json')).json();
  for(const a of list){const r=p=>p.replace(/^\./,'');const load=src=>new Promise((ok,ko)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=ko;i.src=src});
   const [img,mask]=await Promise.all([load(r(a.spriteUrl)),load(r(a.materials.mask))]);const px=im=>{const c=document.createElement('canvas');c.width=im.naturalWidth;c.height=im.naturalHeight;const g=c.getContext('2d');g.drawImage(im,0,0);return {c,g,d:g.getImageData(0,0,c.width,c.height)}};
   const x=px(img),m=px(mask);x.d.data.set(S.recolorPixels(x.d.data,m.d.data,a.materials.slots,S.MATERIAL_PRESETS.find(p=>p.id==='hiver').colors));x.g.putImageData(x.d,0,0);
   const blob=await new Promise(r=>x.c.toBlob(r,'image/png'));out.push([a.id,a.bytes,blob.size])}}return out},process.argv.slice(2));
let over=0,ratio=[];for(const [id,b0,b1] of res){ratio.push(b1/b0);if(b1>1048576){over++;console.log('OVER',id,b0,b1)}}
ratio.sort((a,b)=>a-b);console.log('entries',res.length,'over 1MB',over,'ratio min/median/max',ratio[0].toFixed(2),ratio[ratio.length>>1].toFixed(2),ratio.at(-1).toFixed(2));
const big=res.filter(r=>r[1]>400000).map(r=>(r[2]/r[1]).toFixed(2));console.log('ratio for pages >400KB',big.join(' '));
await b.close();s.close();process.exit(over?1:0);
