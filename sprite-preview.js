// 2D asset preview: operates only on genuine sprite records from the bundled catalog.
// Every control is optional, so a page that only has the basic dialog keeps working.
import {isSheet,sheetClips,cellRect,engineSheetZip,hasMaterials,MATERIAL_PRESETS,recolorPixels,variantSheetJson,storedZip,safeSheetJsonPath} from './sprite-sheet.js';
export function setupSpritePreview({install,resolveURL,isInstalled=()=>false,categoryLabel=c=>c,clipLabel=c=>c}){
 const $=id=>document.getElementById(id),dialog=$('spritePreview'),image=$('spritePreviewImage');
 if(!dialog||!image)return;
 let timer=null,asset=null,frame=0,playing=true,list=[],index=-1;
 const stop=()=>{if(timer!==null){clearInterval(timer);timer=null}};
 // A sheet asset (one PNG grid) plays its cells through a canvas; frame-file assets keep their PNG paths.
 const clipsOf=a=>isSheet(a)?sheetClips(a).map(([name,c])=>[name,c.sequence]):Object.entries(a?.frames||{}).filter(([,paths])=>Array.isArray(paths)&&paths.length&&paths.every(p=>resolveURL(p)));
 const jsonURL=path=>safeSheetJsonPath(path)?new URL('./'+path.replace(/^\.\//,''),location.href).href:null;
 const anyURL=path=>/\.json$/i.test(path)?jsonURL(path):resolveURL(path);
 let sheetImage=null,maskImage=null,recolored=null,materialColors=null,presetId=null;const cellCache=new Map();
 const cellURL=index=>{if(!sheetImage?.complete||!sheetImage.naturalWidth)return '';if(cellCache.has(index))return cellCache.get(index);const r=cellRect(asset,index),c=document.createElement('canvas');c.width=r.width;c.height=r.height;c.getContext('2d').drawImage(recolored||sheetImage,r.x,r.y,r.width,r.height,0,0,r.width,r.height);const url=c.toDataURL('image/png');cellCache.set(index,url);return url};
 const entries=()=>{const name=$('spriteAnimation').value;if(isSheet(asset)){const clip=sheetClips(asset).find(([n])=>n===name)||sheetClips(asset)[0];return clip?clip[1].sequence:[0]}const paths=asset?.frames?.[name];return Array.isArray(paths)&&paths.length?paths:[asset.spriteUrl]};
 const currentPath=()=>{const urls=entries();return urls[frame%urls.length]};
 function showFrame(){
  if(!asset)return;const urls=entries(),at=frame%urls.length;
  if(isSheet(asset)){const url=cellURL(urls[at]);if(url)image.src=url;$('spriteFrameCount').textContent=urls.length>1?'Image '+(at+1)+' / '+urls.length:'Image fixe';
   const strip=$('spriteFrames');if(strip)[...strip.children].forEach((node,i)=>node.setAttribute('aria-current',i===at?'true':'false'));
   const download=$('spriteDownload');if(download){download.href=resolveURL(asset.spriteUrl)||'#';download.download=asset.spriteUrl.split('/').at(-1)}return}
  const src=resolveURL(urls[at]);if(src)image.src=src;
  $('spriteFrameCount').textContent=urls.length>1?'Image '+(at+1)+' / '+urls.length:'Image fixe';
  const strip=$('spriteFrames');if(strip)[...strip.children].forEach((node,i)=>node.setAttribute('aria-current',i===at?'true':'false'));
  const download=$('spriteDownload');if(download&&src){download.href=src;download.download=urls[at].split('/').at(-1)}
 }
 function buildStrip(){
  const strip=$('spriteFrames');if(!strip)return;const urls=entries();strip.replaceChildren();strip.hidden=urls.length<2;
  urls.forEach((path,i)=>{const button=document.createElement('button');button.type='button';button.className='s2d-frame';button.setAttribute('aria-label','Image '+(i+1));const img=document.createElement('img');img.src=isSheet(asset)?cellURL(path):resolveURL(path)||'';img.alt='';img.loading='lazy';button.append(img);button.onclick=()=>{frame=i;setPlaying(false);showFrame()};strip.append(button)});
 }
 function play(){stop();if(!asset||!playing||entries().length<2)return;timer=setInterval(()=>{frame++;showFrame()},1000/Number($('spriteFps').value))}
 function setPlaying(value){playing=value;$('spriteToggle').textContent=playing?'⏸ Pause':'▶ Lire';play()}
 function syncInstall(){const button=$('spriteInstall');if(!button||!asset)return;const done=isInstalled(asset);button.textContent=done?'✓ Envoyé à Library':'Ajouter à Library';button.disabled=done}
 function fillDetails(a,clips){
  const root=$('spritePreviewDetails');if(!root)return;root.replaceChildren();
  const cell=a.sheet?.cell||a.atlas?.cell;
  const rows=[['Pack',a.packName||a.pack||'—'],['Catégorie',categoryLabel(a.category||'Divers')],...(a.perspectiveLabel?[['Perspective',a.perspectiveLabel]]:[]),...(a.faction?[['Faction',a.faction+(a.variant&&a.variant!=='signature'?' · '+a.variant:'')]]:[]),
   ['Dimensions',cell?(cell.width+' × '+cell.height+' px par image · feuille '+(a.width||'?')+' × '+(a.height||'?')):(a.width||'?')+' × '+(a.height||'?')+' px'],...(a.realSizeMeters?[['Taille réelle',String(a.realSizeMeters).replace('.',',')+' m (64 px = 1 m)']]:[]),['Animations',clips.filter(([,p])=>p.length>1).map(([name,p])=>clipLabel(name)+' ('+p.length+')').join(', ')||'Aucune'],['Auteur',a.author||'—'],['Licence',a.license||'CC0-1.0']];
  for(const [label,value] of rows){const dt=document.createElement('dt');dt.textContent=label;const dd=document.createElement('dd');dd.textContent=value;root.append(dt,dd)}
 }
 function show(a){
  stop();asset=a;frame=0;$('spritePreviewTitle').textContent=a.name;cellCache.clear();
  if(isSheet(a)){const img=new Image();sheetImage=img;img.onload=()=>{if(asset===a&&sheetImage===img){if(materialColors)applyMaterials();else{buildStrip();showFrame()}}};img.src=resolveURL(a.spriteUrl)||''}else sheetImage=null;
  const zip=$('spriteEngineZip');if(zip)zip.hidden=!isSheet(a);
  buildMaterials(a);
  image.style.imageRendering=a.pixelArt||Math.max(a.width||64,a.height||64)<=32?'pixelated':'auto';image.alt='Aperçu de '+a.name;
  const select=$('spriteAnimation'),clips=clipsOf(a),animated=clips.some(([,paths])=>paths.length>1);
  select.replaceChildren();
  if(!clips.length)select.append(new Option('Image fixe',''));else clips.forEach(([name,paths])=>select.append(new Option(clipLabel(name)+' · '+paths.length+(paths.length>1?' images':' image'),name)));
  const first=clips.find(([,paths])=>paths.length>1);if(first)select.value=first[0];
  select.disabled=clips.length<2;
  const controls=$('spriteAnimControls');if(controls)controls.hidden=!animated;
  $('spriteSource').href=a.sourceUrl||'https://kenney.nl/assets';
  fillDetails(a,clips);buildStrip();syncInstall();
  const position=$('spritePosition');if(position)position.textContent=list.length>1?(index+1)+' / '+list.length:'';
  for(const id of ['spritePrev','spriteNext']){const button=$(id);if(button)button.disabled=list.length<2}
  showFrame();setPlaying(true);
 }
 function open(a,rows=null){
  list=Array.isArray(rows)&&rows.length?rows:[a];index=Math.max(0,list.indexOf(a));
  $('spriteZoom').value='1';image.style.transform='scale(1)';$('spriteFps').value='8';$('spriteFpsLabel').textContent='8 ips';
  show(a);if(!dialog.open)dialog.showModal();
 }
 function step(delta){if(list.length<2)return;index=(index+delta+list.length)%list.length;show(list[index])}
 $('spriteClose').onclick=()=>dialog.close();
 dialog.addEventListener('close',()=>{stop();asset=null;image.removeAttribute('src')});
 dialog.addEventListener('click',event=>{if(event.target===dialog)dialog.close()});
 dialog.addEventListener('keydown',event=>{
  if(event.target instanceof HTMLInputElement||event.target instanceof HTMLSelectElement)return;
  if(event.key==='ArrowRight'){event.preventDefault();step(1)}
  else if(event.key==='ArrowLeft'){event.preventDefault();step(-1)}
  else if(event.key===' '&&!(event.target instanceof HTMLButtonElement)&&!(event.target instanceof HTMLAnchorElement)){event.preventDefault();setPlaying(!playing)}
 });
 $('spriteAnimation').onchange=()=>{frame=0;buildStrip();showFrame();play()};
 $('spriteFps').oninput=e=>{$('spriteFpsLabel').textContent=e.target.value+' ips';play()};
 $('spriteZoom').oninput=e=>{image.style.transform='scale('+e.target.value+')'};
 $('spriteToggle').onclick=()=>setPlaying(!playing);
 if($('spritePrev'))$('spritePrev').onclick=()=>step(-1);
 if($('spriteNext'))$('spriteNext').onclick=()=>step(1);
 const stage=$('spriteStage');
 document.querySelectorAll('[data-sprite-bg]').forEach(button=>{button.onclick=()=>{if(stage)stage.dataset.bg=button.dataset.spriteBg;document.querySelectorAll('[data-sprite-bg]').forEach(other=>other.setAttribute('aria-pressed',String(other===button)))}});
 // ---- materials: recolour the material slots (mask R/G/B) and export the variant ----
 function sheetPixels(img){const c=document.createElement('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(img,0,0);return {canvas:c,ctx:g,data:g.getImageData(0,0,c.width,c.height)}}
 function applyMaterials(){
  if(!asset||!hasMaterials(asset)||!sheetImage?.complete||!maskImage?.complete)return;
  const any=materialColors?.some(Boolean);
  if(!any){recolored=null}else{const b=sheetPixels(sheetImage),m=sheetPixels(maskImage);b.data.data.set(recolorPixels(b.data.data,m.data.data,asset.materials.slots,materialColors));b.ctx.putImageData(b.data,0,0);recolored=b.canvas}
  cellCache.clear();buildStrip();showFrame();
  document.querySelectorAll('#spriteMaterialPresets .s2d-preset').forEach(n=>n.setAttribute('aria-pressed',String(n.dataset.preset===presetId)));
 }
 function buildMaterials(a){
  const box=$('spriteMaterials');if(!box)return;box.hidden=!hasMaterials(a);recolored=null;materialColors=null;presetId=null;maskImage=null;if(box.hidden)return;
  const slots=$('spriteMaterialSlots');slots.replaceChildren();
  a.materials.slots.forEach((s,i)=>{const label=document.createElement('label');label.className='s2d-slot';const input=document.createElement('input');input.type='color';input.value=/^#[0-9a-f]{6}$/i.test(s.default)?s.default:'#888888';input.dataset.slot=String(i);
   input.oninput=()=>{materialColors=materialColors||a.materials.slots.map(()=>null);materialColors[i]=input.value;presetId='perso';applyMaterials()};label.append(input,document.createTextNode(s.label||s.id));slots.append(label)});
  const presets=$('spriteMaterialPresets');presets.replaceChildren();
  for(const pr of MATERIAL_PRESETS){const b=document.createElement('button');b.type='button';b.className='s2d-preset';b.dataset.preset=pr.id;const dot=document.createElement('i');dot.style.background=pr.colors[0];b.append(dot,document.createTextNode(pr.label));
   b.onclick=()=>{materialColors=a.materials.slots.map((_,i)=>pr.colors[i]??null);presetId=pr.id;slots.querySelectorAll('input').forEach((input,i)=>{if(pr.colors[i])input.value=pr.colors[i]});applyMaterials()};presets.append(b)}
  const img=new Image();maskImage=img;img.onload=()=>{if(asset===a)applyMaterials()};img.src=resolveURL(a.materials.mask)||'';
  $('spriteMaterialStatus').textContent='Le masque garde l’ombrage d’origine ; la variante exportée est une vraie feuille animée.';
 }
 if($('spriteMaterialReset'))$('spriteMaterialReset').onclick=()=>{if(!asset)return;materialColors=null;presetId=null;$('spriteMaterialSlots').querySelectorAll('input').forEach((input,i)=>{input.value=asset.materials.slots[i].default});applyMaterials()};
 if($('spriteVariantZip'))$('spriteVariantZip').onclick=async()=>{
  if(!asset||!recolored||!safeSheetJsonPath(asset.sheet?.json)){$('spriteMaterialStatus').textContent='Choisis d’abord des couleurs.';return}
  try{const png=new Uint8Array(await (await new Promise(r=>recolored.toBlob(r,'image/png'))).arrayBuffer());
   const doc=await (await fetch(jsonURL(asset.sheet.json),{credentials:'same-origin'})).json();
   const {name,json}=variantSheetJson(doc,{suffix:presetId||'perso',colors:materialColors});
   const bytes=storedZip([{name:name+'.png',bytes:png},{name:name+'.sprites.json',bytes:new TextEncoder().encode(JSON.stringify(json,null,1))}]);
   const url=URL.createObjectURL(new Blob([bytes],{type:'application/zip'})),link=document.createElement('a');link.href=url;link.download=name+'.zip';document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),4000);
   $('spriteMaterialStatus').textContent='✓ '+name+'.zip : Engine → Assets → « Importer mes sprites PNG (ou une feuille WarLike ANIMATED) ».'}
  catch(e){$('spriteMaterialStatus').textContent='Export impossible : '+e.message}};
 if($('spriteEngineZip'))$('spriteEngineZip').onclick=async()=>{if(!isSheet(asset))return;const button=$('spriteEngineZip'),label=button.textContent;button.disabled=true;
  try{const {filename,bytes}=await engineSheetZip(asset,{resolve:anyURL});const url=URL.createObjectURL(new Blob([bytes],{type:'application/zip'})),a=document.createElement('a');a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),4000);button.textContent='✓ '+filename}
  catch(e){button.textContent='Échec : '+e.message}finally{button.disabled=false;setTimeout(()=>{button.textContent=label},3000)}};
 $('spriteInstall').onclick=async()=>{if(!asset)return;const current=asset;await install(current);if(asset===current)syncInstall()};
 return {open,current:()=>asset,path:currentPath};
}
