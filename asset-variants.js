// Genuine Quaternius model variants often share a silhouette. Make their
// authored geometry/material differences explicit without claiming duplicates.
export function assetVariantInfo(asset){
 const path=String(asset?.id||asset?.name||'').toLowerCase().replace(/[_ ]/g,'-');
 const textured=/(?:^|-)mat(?:$|-)/.test(path);
 const base=/(?:^|-)base(?:$|-)/.test(path);
 const gable=/(?:^|-)gableroof(?:$|-)/.test(path);
 const round=/(?:^|-)roundroof(?:$|-)/.test(path);
 const sign=/(?:^|-)sign(?:$|-)/.test(path);
 if(!/ultimatetexturedbuildings/.test(path))return null;
 const shape=gable?'Toit à pignon':round?'Toit arrondi':sign?'Avec enseigne':'Bâtiment standard';
 const finish=textured?'Version avec matériaux':base?'Version de base':'Version standard';
 const key=path.replace(/(?:-mat|-base)+$/g,'').replace(/-(?:gableroof|roundroof|sign)$/,'');
 return {shape,finish,base,textured,key,description:shape+' · '+finish};
}
export function relatedAssetVariants(asset,all,limit=14){
 const info=assetVariantInfo(asset);if(!info)return [];
 return all.filter(item=>item.id!==asset.id&&item.author===asset.author&&item.pack===asset.pack&&assetVariantInfo(item)?.key===info.key).slice(0,limit);
}

// In the browsing grid, show the authored textured variant when available.
// Keep every original asset addressable and exportable from the detail variants.
export function preferTexturedVariants(items,all=items){
 const textured=new Set(all.filter(a=>assetVariantInfo(a)?.textured).map(a=>{
  const info=assetVariantInfo(a);return [a.author,a.pack,info.key,info.shape].join('|');
 }));
 return items.filter(a=>{
  const info=assetVariantInfo(a);
  return !info||info.textured||!textured.has([a.author,a.pack,info.key,info.shape].join('|'));
 });
}

const damageAuthor=a=>['WarLike','WarLike Originals'].includes(a?.author);
export function damageFamily(asset,all){
 if(!damageAuthor(asset))return [];
 const sameAuthor=a=>a.author===asset.author;
 const samePack=a=>sameAuthor(a)&&a.pack===asset.pack;
 // Published masters can keep a historical pack and ID after a sync. Explicit
 // stateOf and damageIds links take precedence over pack/name heuristics.
 const master=all.find(a=>sameAuthor(a)&&a.id===asset.stateOf)
  ||all.find(a=>sameAuthor(a)&&a.id!==asset.id&&Object.values(a.damageIds||{}).includes(asset.id))
  ||all.find(a=>samePack(a)&&a.id===asset.id.replace(/-damaged(?:-light)?$/,''));
 if(!master)return [];
 const family=[{key:'master',label:'Intact',asset:master}];
 for(const [key,suffix,label] of [['damagedLight','-damaged-light','Endommagé'],['damaged','-damaged','Détruit']]){
  const id=master.damageIds?.[key]||master.id+suffix;
  const variant=all.find(a=>sameAuthor(a)&&a.id!==master.id&&((a.id===id&&(a.pack===master.pack||a.stateOf===master.id||master.damageIds?.[key]===a.id))||(a.stateOf===master.id&&a.assetState===key)));
  if(variant)family.push({key,label,asset:variant});
 }
 return family.length>1&&family.some(v=>v.asset.id===asset.id)?family:[];
}
export function preferMasterStates(items,all=items){
 const visible=new Set(items.map(a=>a.id));
 return items.filter(a=>{const family=damageFamily(a,all);return !family.length||family[0].asset.id===a.id||!visible.has(family[0].asset.id)});
}

// Browse/search returns one master card per explicitly connected family.
// Personal filters retain the matching original records and their install/favorite IDs.
export function browseMasterStates(items,all=items){
 const seen=new Set(),out=[];
 for(const a of items){
  const family=damageFamily(a,all),master=family[0]?.asset||a;
  if(seen.has(master.id))continue;
  seen.add(master.id);out.push(master);
 }
 return out;
}
