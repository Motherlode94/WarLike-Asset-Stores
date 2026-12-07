// Sprite sheets of the WarLike Originals 2D collections (one PNG grid + a warlike.animated.sprites.v1 JSON).
// Pure helpers (no DOM): clips, cell geometry, and the uncompressed zip that WarLike Engine imports
// with « Importer mes sprites PNG (ou une feuille WarLike ANIMATED) » (js/core/animated-sprites.js).

const SHEET_JSON=/^\.\/assets\/free\/warlike-originals-2d\/[a-z0-9_./-]+\.sprites\.json$/i;
const ATLAS_JSON=/^\.\/assets\/free\/warlike-originals-2d\/[a-z0-9_./-]+\.atlas\.json$/i;
export const safeSheetJsonPath=path=>typeof path==='string'&&!path.includes('..')&&SHEET_JSON.test(path);
export const safeAtlasJsonPath=path=>typeof path==='string'&&!path.includes('..')&&ATLAS_JSON.test(path);

/** Grid of a sheet or atlas asset: {columns, rows, width, height} or null. */
export function gridOf(asset){
 const g=asset?.sheet||asset?.atlas;if(!g)return null;
 const columns=Number(g.columns),rows=Number(g.rows),width=Number(g.cell?.width),height=Number(g.cell?.height);
 if(![columns,rows].every(n=>Number.isInteger(n)&&n>=1&&n<=256)||!(width>=1&&width<=4096&&height>=1&&height<=4096))return null;
 return {columns,rows,width,height};
}
export const isSheet=asset=>!!asset?.sheet&&!!gridOf(asset);
export const isAtlas=asset=>!!asset?.atlas&&!!gridOf(asset);

/** [name, {sequence, fps, loop}] for every valid clip of a sheet. */
export function sheetClips(asset){
 const grid=gridOf(asset);if(!grid||!asset.sheet?.clips||typeof asset.sheet.clips!=='object')return [];
 const cells=grid.columns*grid.rows;
 return Object.entries(asset.sheet.clips).filter(([name,c])=>typeof name==='string'&&Array.isArray(c?.sequence)&&c.sequence.length>0&&c.sequence.length<=256&&c.sequence.every(i=>Number.isInteger(i)&&i>=0&&i<cells));
}

/** Pixel rectangle of one cell. */
export function cellRect(asset,index){const g=gridOf(asset);if(!g)return null;return {x:(index%g.columns)*g.width,y:Math.floor(index/g.columns)*g.height,width:g.width,height:g.height}}

/** CSS background values that show one cell of the sheet scaled into its box. */
export function cellBackground(asset,index=0){
 const g=gridOf(asset);if(!g)return null;
 const col=index%g.columns,row=Math.floor(index/g.columns);
 return {size:(g.columns*100)+'% '+(g.rows*100)+'%',position:(g.columns===1?0:col*100/(g.columns-1))+'% '+(g.rows===1?0:row*100/(g.rows-1))+'%',ratio:g.width/g.height};
}

// ---- stored (uncompressed) zip, as WarLike ANIMATED writes its sprite zips ----
const CRC_TABLE=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xedb88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
export function crc32(bytes){let c=0xffffffff;for(let i=0;i<bytes.length;i++)c=CRC_TABLE[(c^bytes[i])&255]^(c>>>8);return (c^0xffffffff)>>>0}
/** files: [{name, bytes: Uint8Array}] → Uint8Array of a zip without compression. */
export function storedZip(files){
 const enc=new TextEncoder(),local=[],central=[];let offset=0;
 for(const file of files){
  const name=enc.encode(file.name),data=file.bytes,crc=crc32(data);
  const h=new DataView(new ArrayBuffer(30));h.setUint32(0,0x04034b50,true);h.setUint16(4,20,true);h.setUint16(6,0x0800,true);h.setUint16(8,0,true);
  h.setUint32(14,crc,true);h.setUint32(18,data.length,true);h.setUint32(22,data.length,true);h.setUint16(26,name.length,true);
  local.push(new Uint8Array(h.buffer),name,data);
  const c=new DataView(new ArrayBuffer(46));c.setUint32(0,0x02014b50,true);c.setUint16(4,20,true);c.setUint16(6,20,true);c.setUint16(8,0x0800,true);
  c.setUint32(16,crc,true);c.setUint32(20,data.length,true);c.setUint32(24,data.length,true);c.setUint16(28,name.length,true);c.setUint32(42,offset,true);
  central.push(new Uint8Array(c.buffer),name);
  offset+=30+name.length+data.length;
 }
 const size=central.reduce((s,b)=>s+b.length,0),end=new DataView(new ArrayBuffer(22));
 end.setUint32(0,0x06054b50,true);end.setUint16(8,files.length,true);end.setUint16(10,files.length,true);end.setUint32(12,size,true);end.setUint32(16,offset,true);
 const parts=[...local,...central,new Uint8Array(end.buffer)],out=new Uint8Array(parts.reduce((s,b)=>s+b.length,0));let p=0;for(const b of parts){out.set(b,p);p+=b.length}
 return out;
}

/** Fetch a sheet's PNG and JSON and pack them as the zip WarLike Engine imports. */
export async function engineSheetZip(asset,{fetcher=fetch,resolve=path=>path}={}){
 if(!isSheet(asset)||!safeSheetJsonPath(asset.sheet.json))throw Error('Feuille de sprites invalide.');
 const [png,json]=await Promise.all([asset.spriteUrl,asset.sheet.json].map(async path=>{const r=await fetcher(resolve(path),{credentials:'same-origin'});if(!r.ok)throw Error('HTTP '+r.status);return new Uint8Array(await r.arrayBuffer())}));
 const doc=JSON.parse(new TextDecoder().decode(json));
 if(doc?.schema!=='warlike.animated.sprites.v1'||typeof doc.image!=='string')throw Error('JSON de feuille non reconnu.');
 const base=doc.image.replace(/\.png$/i,'');
 return {filename:base+'.zip',bytes:storedZip([{name:doc.image,bytes:png},{name:base+'.sprites.json',bytes:json}])};
}

// ---- materials: recolour the slots of a sheet with its material mask (R/G/B = slot 1/2/3 weights) ----
export const hexRgb=hex=>{const m=/^#?([0-9a-f]{6})$/i.exec(String(hex||''));if(!m)return null;const n=parseInt(m[1],16);return [n>>16&255,n>>8&255,n&255]};
const lum=(r,g,b)=>(0.2126*r+0.7152*g+0.0722*b)/255;
export const hasMaterials=asset=>!!asset?.materials&&Array.isArray(asset.materials.slots)&&asset.materials.slots.length>0&&/^\.\/assets\/free\/warlike-originals-2d\/[a-z0-9_./-]+\.materials\.png$/i.test(asset.materials.mask||'');
/** Faction colour presets: one colour per slot (null keeps the original). */
export const MATERIAL_PRESETS=[
 {id:'rouge',label:'Rouge',colors:['#a8322c','#5a2a26','#e0d040']},
 {id:'bleu',label:'Bleu',colors:['#2f5aa8','#26324a','#e8e8f0']},
 {id:'vert',label:'Vert',colors:['#3f7a3a','#2c3a24','#e8c040']},
 {id:'jaune',label:'Jaune',colors:['#d8a82a','#5a4a2a','#2a2a2a']},
 {id:'noir',label:'Noir',colors:['#34363a','#1e1f22','#c03a2a']},
 {id:'blanc',label:'Blanc',colors:['#d8dde2','#8a9098','#2f5aa8']},
 {id:'desert',label:'Désert',colors:['#c2a87a','#8a7454',null]},
 {id:'foret',label:'Forêt',colors:['#55603a','#3c4630',null]},
 {id:'urbain',label:'Urbain',colors:['#7a7f86','#3e4248',null]},
 {id:'hiver',label:'Hiver',colors:['#e4e8ec','#b4bcc4',null]}
];
/** New RGBA pixels: every slot pixel takes `colour × luminance ratio` (the original shading is kept). */
export function recolorPixels(base,mask,slots,colors){
 const out=new Uint8ClampedArray(base);
 const plan=slots.map((s,i)=>{const c=hexRgb(colors?.[i]),d=hexRgb(s.default);if(!c||!d)return null;return {c,ref:Math.max(0.04,lum(...d))}});
 if(!plan.some(Boolean))return out;
 for(let p=0;p<out.length;p+=4){
  if(!base[p+3])continue;
  for(let k=0;k<3;k++){
   const w=mask[p+k]/255,s=plan[k];if(!s||w<=0)continue;
   const ratio=lum(base[p],base[p+1],base[p+2])/s.ref,hi=Math.max(0,ratio-1);
   for(let ch=0;ch<3;ch++){const t=Math.min(255,s.c[ch]*Math.min(ratio,1)+(255-s.c[ch])*Math.min(1,hi*0.6)+(ratio>1?s.c[ch]*0:0));out[p+ch]=Math.round(out[p+ch]*(1-w)+t*w)}
  }
 }
 return out;
}
/** JSON of an exported colour variant (same clips and grid, new image name and colours recorded). */
export function variantSheetJson(doc,{suffix,colors}){
 const base=doc.image.replace(/\.png$/i,''),name=base+'-'+suffix;
 const out=structuredClone(doc);out.image=name+'.png';
 out.warlikeOriginals={...(doc.warlikeOriginals||{}),variantOf:doc.warlikeOriginals?.id||base,materialColors:colors,id:(doc.warlikeOriginals?.id||base)+'-'+suffix};
 return {name,json:out};
}
