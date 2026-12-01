// 2D asset preview: operates only on genuine sprite records from the bundled catalog.
// Every control is optional, so a page that only has the basic dialog keeps working.
export function setupSpritePreview({install,resolveURL,isInstalled=()=>false,categoryLabel=c=>c,clipLabel=c=>c}){
 const $=id=>document.getElementById(id),dialog=$('spritePreview'),image=$('spritePreviewImage');
 if(!dialog||!image)return;
 let timer=null,asset=null,frame=0,playing=true,list=[],index=-1;
 const stop=()=>{if(timer!==null){clearInterval(timer);timer=null}};
 const clipsOf=a=>Object.entries(a?.frames||{}).filter(([,paths])=>Array.isArray(paths)&&paths.length&&paths.every(p=>resolveURL(p)));
 const entries=()=>{const name=$('spriteAnimation').value;const paths=asset?.frames?.[name];return Array.isArray(paths)&&paths.length?paths:[asset.spriteUrl]};
 const currentPath=()=>{const urls=entries();return urls[frame%urls.length]};
 function showFrame(){
  if(!asset)return;const urls=entries(),at=frame%urls.length,src=resolveURL(urls[at]);if(src)image.src=src;
  $('spriteFrameCount').textContent=urls.length>1?'Image '+(at+1)+' / '+urls.length:'Image fixe';
  const strip=$('spriteFrames');if(strip)[...strip.children].forEach((node,i)=>node.setAttribute('aria-current',i===at?'true':'false'));
  const download=$('spriteDownload');if(download&&src){download.href=src;download.download=urls[at].split('/').at(-1)}
 }
 function buildStrip(){
  const strip=$('spriteFrames');if(!strip)return;const urls=entries();strip.replaceChildren();strip.hidden=urls.length<2;
  urls.forEach((path,i)=>{const button=document.createElement('button');button.type='button';button.className='s2d-frame';button.setAttribute('aria-label','Image '+(i+1));const img=document.createElement('img');img.src=resolveURL(path)||'';img.alt='';img.loading='lazy';button.append(img);button.onclick=()=>{frame=i;setPlaying(false);showFrame()};strip.append(button)});
 }
 function play(){stop();if(!asset||!playing||entries().length<2)return;timer=setInterval(()=>{frame++;showFrame()},1000/Number($('spriteFps').value))}
 function setPlaying(value){playing=value;$('spriteToggle').textContent=playing?'⏸ Pause':'▶ Lire';play()}
 function syncInstall(){const button=$('spriteInstall');if(!button||!asset)return;const done=isInstalled(asset);button.textContent=done?'✓ Envoyé à Library':'Ajouter à Library';button.disabled=done}
 function fillDetails(a,clips){
  const root=$('spritePreviewDetails');if(!root)return;root.replaceChildren();
  const rows=[['Pack',a.packName||a.pack||'—'],['Catégorie',categoryLabel(a.category||'Divers')],['Dimensions',(a.width||'?')+' × '+(a.height||'?')+' px'],['Animations',clips.filter(([,p])=>p.length>1).map(([name,p])=>clipLabel(name)+' ('+p.length+')').join(', ')||'Aucune'],['Auteur',a.author||'—'],['Licence',a.license||'CC0-1.0']];
  for(const [label,value] of rows){const dt=document.createElement('dt');dt.textContent=label;const dd=document.createElement('dd');dd.textContent=value;root.append(dt,dd)}
 }
 function show(a){
  stop();asset=a;frame=0;$('spritePreviewTitle').textContent=a.name;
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
 $('spriteInstall').onclick=async()=>{if(!asset)return;const current=asset;await install(current);if(asset===current)syncInstall()};
 return {open,current:()=>asset,path:currentPath};
}
