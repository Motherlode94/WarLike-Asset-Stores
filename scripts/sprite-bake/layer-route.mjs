import path from 'node:path';
import {realpath,stat} from 'node:fs/promises';

// Only generated flat GLB names are served, from the explicit run workspace.
export async function resolveLayer(root,name){
 if(!/^[a-zA-Z0-9][a-zA-Z0-9_.-]*\.glb$/.test(name)||name.includes('..'))return null;
 try{
  const file=await realpath(path.join(root,name));
  if(path.dirname(file)!==root||!(await stat(file)).isFile())return null;
  return file;
 }catch{return null}
}
export async function installLayerRoute(page,origin,directory){
 const root=directory?await realpath(directory):null;
 await page.route(origin+'/.sprite-bake-layers/**',async route=>{
  const name=new URL(route.request().url()).pathname.slice('/.sprite-bake-layers/'.length);
  const file=root?await resolveLayer(root,name):null;
  if(!file)return route.fulfill({status:404,body:'Layer unavailable'});
  return route.fulfill({path:file,contentType:'model/gltf-binary'});
 });
}
