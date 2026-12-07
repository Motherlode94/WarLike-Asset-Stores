// Optional v1 extension. Both Store and Library use the same bounded wire contract.
export const BUNDLE_CAPABILITY='offline-bundle-v1';
export const BUNDLE_MAX_BYTES=25*1024*1024;
export const BUNDLE_MAX_FRAMES=1024;
const finite=(v,min,max)=>typeof v==='number'&&Number.isFinite(v)&&v>=min&&v<=max;
export function bundleMetadata(asset){
 const out={};
 if(asset.pivot!=null){
  if(!finite(asset.pivot.x,-65536,65536)||!finite(asset.pivot.y,-65536,65536))throw Error('Pivot invalide.');
  out.pivot={x:asset.pivot.x,y:asset.pivot.y};
 }
 if(asset.pixelsPerMeter!=null){if(!finite(asset.pixelsPerMeter,.001,65536))throw Error('Échelle invalide.');out.pixelsPerMeter=asset.pixelsPerMeter}
 if(asset.projection!=null){if(!['side','top','iso'].includes(asset.projection))throw Error('Projection invalide.');out.projection=asset.projection}
 for(const key of ['clipFps','clipDurations']){
  if(asset[key]==null)continue;
  const entries=Object.entries(asset[key]);if(entries.length>128||entries.some(([name,v])=>!name||name.length>100||!finite(v,.001,key==='clipFps'?240:86400)))throw Error('Cadence ou durée invalide.');
  out[key]=Object.fromEntries(entries);
 }
 if(asset.materialSlots!=null){
  if(!Array.isArray(asset.materialSlots)||asset.materialSlots.length>256)throw Error('Slots de matériaux invalides.');
  const used=new Set();
  out.materialSlots=asset.materialSlots.map(s=>{
   if(!s||!Number.isInteger(s.index)||s.index<0||s.index>65535||used.has(s.index)||typeof s.name!=='string'||s.name.length>160||!Array.isArray(s.baseColorFactor)||s.baseColorFactor.length!==4||!s.baseColorFactor.every(v=>finite(v,0,1))||!finite(s.roughnessFactor,0,1)||!finite(s.metallicFactor,0,1))throw Error('Slot de matériau invalide.');
   used.add(s.index);return {index:s.index,name:s.name,baseColorFactor:[...s.baseColorFactor],roughnessFactor:s.roughnessFactor,metallicFactor:s.metallicFactor};
  });
 }
 return out;
}
export async function digestHex(bytes,digest=b=>crypto.subtle.digest('SHA-256',b)){return Array.from(new Uint8Array(await digest(bytes)),b=>b.toString(16).padStart(2,'0')).join('')}
export function bundleFingerprintInput(metadata,frames){return new TextEncoder().encode(JSON.stringify({metadata,frames:frames.map(f=>({url:f.url,byteLength:f.byteLength,sha256:f.sha256}))}))}
export function pngDimensions(bytes){
 if(bytes.length<24||![137,80,78,71,13,10,26,10].every((v,i)=>bytes[i]===v)||String.fromCharCode(...bytes.slice(12,16))!=='IHDR')throw Error('Image de clip PNG invalide.');
 const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),w=v.getUint32(16),h=v.getUint32(20);
 if(!w||!h||w>8192||h>8192||w*h>16777216)throw Error('Dimensions PNG invalides.');return [w,h];
}
