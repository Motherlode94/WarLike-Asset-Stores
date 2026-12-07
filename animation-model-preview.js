import {inspectGlbAnimations} from './animation-audit.js';
import {createModelPreviewSession,prepareModelViewer,previewDownloadText} from './model-preview-source.js';
let active=null;
export const clearAnimationPreview=()=>active?.();
export function attachAnimationPreview(button,body,asset){
 let close=null;
 button.onclick=async()=>{
  if(close&&active===close){close();return}close?.();clearAnimationPreview();
  const session=createModelPreviewSession(),report=document.createElement('p');report.className='animation-report';
  let closed=false,viewer=null,controls=null;
  close=()=>{closed=true;session.clear();viewer?.pause();viewer?.remove();controls?.remove();report.remove();button.disabled=false;button.textContent='▶ Tester les clips';if(active===close)active=null}
  active=close;button.disabled=true;button.textContent='Chargement…';body.append(report);
  try{
   const [source]=await Promise.all([
    session.load(asset,{maxBytes:32*1024*1024,onProgress:(loaded,total)=>{if(!closed)report.textContent=previewDownloadText(loaded,total)}}),prepareModelViewer()
   ]);
   if(closed)return;
   const audit=inspectGlbAnimations(await source.blob.arrayBuffer());if(closed)return;
   if(!audit.clips.length){report.textContent='Aucune animation présente dans le GLB, malgré son référencement.';button.textContent='Fermer l’aperçu';return}
   report.textContent=audit.valid+'/'+audit.clips.length+' clips structurellement valides'+(audit.invalid?' · '+audit.clips.filter(x=>!x.valid).map(x=>x.name+': '+x.problems.join(', ')).join(' ; '):'')+'. Préparation du rendu…';
   viewer=document.createElement('model-viewer');viewer.className='animation-preview';viewer.src=source.src;
   for(const [key,value] of [['camera-controls',''],['environment-image','neutral'],['shadow-intensity','1'],['interaction-prompt','none']])viewer.setAttribute(key,value);
   controls=document.createElement('div');controls.className='animation-control';
   const select=document.createElement('select');select.setAttribute('aria-label','Animation');
   const pause=document.createElement('button');pause.className='btn';pause.textContent='Pause';
   const play=document.createElement('button');play.className='btn';play.textContent='Lecture';
   viewer.addEventListener('load',()=>{
    if(closed)return;const names=viewer.availableAnimations||[];select.replaceChildren(...names.map(name=>new Option(name,name)));
    if(names.length){viewer.animationName=names[0];viewer.play({repetitions:Infinity});report.textContent+=' · '+names.length+' clips reconnus par le lecteur.'}else report.textContent+=' · Aucun clip reconnu par le lecteur 3D.';
   });
   viewer.addEventListener('error',()=>{if(!closed)report.textContent+=' · Échec de chargement du lecteur 3D.'});
   select.onchange=()=>{viewer.animationName=select.value;viewer.play({repetitions:Infinity})};
   pause.onclick=()=>viewer.pause();play.onclick=()=>viewer.play({repetitions:Infinity});
   controls.append(select,pause,play);body.append(viewer,controls);button.textContent='Fermer l’aperçu';
  }catch(error){if(!closed&&error.name!=='AbortError'){session.clear();report.textContent='Échec du test : '+error.message;button.textContent='Réessayer';if(active===close)active=null}}
  finally{if(!closed)button.disabled=false}
 };
}
