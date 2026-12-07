import {createModelPreviewSession,prepareModelViewer,previewDownloadText} from './model-preview-source.js';
// Optional 3D prefab model preview. Loads an actual GLB and the viewer on request.
export function setup3dPreview({onInstall,isInstalled}){
 const $=id=>document.getElementById(id),dialog=$('modelPreview'),root=$('modelViewport');
 if(!dialog||!root)return null;
 let asset=null,requestId=0;
 const session=createModelPreviewSession();
 const note=message=>{$('modelPreviewStatus').textContent=message};
 function clear(){root.querySelectorAll('model-viewer,img').forEach(x=>{x.pause?.();x.remove()});session.clear()}
 const setClips=viewer=>{const names=viewer.availableAnimations||[],select=$('modelClips');select.replaceChildren(new Option(names.length?'Animation désactivée':'Aucun clip disponible',''));for(const name of names)select.append(new Option(name,name));select.disabled=!names.length;if(names.length){select.value=names[0];viewer.animationName=names[0];viewer.play();}};
 async function loadModel(){
  const selected=asset,id=++requestId;clear();note('Lecture du modèle GLB réel…');$('modelLoad').disabled=true;
  try{
   const [source]=await Promise.all([
    session.load(selected,{onProgress:(loaded,total)=>{if(id===requestId)note(previewDownloadText(loaded,total))}}),
    prepareModelViewer()
   ]);
   if(id!==requestId||!dialog.open)return;
   const info=source.report,view=document.createElement('model-viewer');
   view.src=source.src;view.setAttribute('camera-controls','');view.setAttribute('shadow-intensity','1');
   view.setAttribute('environment-image','neutral');view.setAttribute('tone-mapping','neutral');view.setAttribute('exposure','1');view.setAttribute('alt','Modèle 3D : '+selected.name);
   view.style.cssText='width:100%;height:100%';
   view.addEventListener('load',()=>{if(id!==requestId||!dialog.open)return;setClips(view);note('Modèle chargé · '+info.materials+' matériaux, '+info.textures+' textures. '+(info.warning?'⚠ '+info.warning:'Souris : rotation / molette : zoom'))});
   view.addEventListener('error',()=>{if(id===requestId&&dialog.open)note('Impossible de rendre ce GLB avec le visualiseur. Réessaie le chargement.')});
   note('Préparation de la géométrie et des textures…');root.append(view);
  }catch(error){if(id===requestId&&error.name!=='AbortError'){session.clear();note('Aperçu impossible : '+error.message)}}
  finally{if(id===requestId)$('modelLoad').disabled=false}
 }
 function open(selected){requestId++;clear();asset=selected;$('modelLoad').disabled=false;$('modelPreviewName').textContent=selected.name;
  $('modelPreviewInfo').textContent=selected.author+' · '+selected.packName+' · '+selected.category+' · '+(selected.triangles?selected.triangles+' triangles · ':'')+(selected.animationClips||0)+' clips · '+selected.license;
  $('modelSource').href=selected.source;$('modelScale').value='1';$('modelScaleText').textContent='1×';$('modelCollision').checked=selected.category!=='Nature';
  $('modelClips').replaceChildren(new Option('Aucun clip chargé',''));$('modelClips').disabled=true;
  $('modelInstall').disabled=false;$('modelInstall').textContent='Ajouter à Library';
  note('Clique sur Charger la 3D pour visualiser le véritable modèle.');if(selected.thumb){const img=document.createElement('img');img.src=selected.thumb;img.alt='Aperçu de '+selected.name;img.style.cssText='max-width:90%;max-height:90%;object-fit:contain';root.append(img)}
  if(!dialog.open)dialog.showModal();
 }
 $('modelLoad').onclick=loadModel;
 $('modelClose').onclick=()=>dialog.close();
 dialog.addEventListener('close',()=>{requestId++;clear();asset=null});
 $('modelClips').onchange=e=>{const view=root.querySelector('model-viewer');if(!view)return;if(e.target.value){view.animationName=e.target.value;view.play()}else view.pause()};
 $('modelScale').oninput=e=>$('modelScaleText').textContent=e.target.value+'×';
 $('modelInstall').onclick=async()=>{if(!asset)return;const selected=asset,id=requestId;const button=$('modelInstall');button.disabled=true;note('Vérification du modèle GLB avant installation…');try{const result=await onInstall(selected,{scale:Number($('modelScale').value),collision:$('modelCollision').checked});if(id!==requestId||!dialog.open)return;note(result.installed?'✓ Préréglage ajouté à WarLike Library.':'Ce prefab existe déjà et n’a pas été écrasé.');button.textContent='✓ Envoyé'}catch(e){if(id===requestId&&dialog.open){button.disabled=false;note('Installation : '+e.message)}}};
 return {open};
}
