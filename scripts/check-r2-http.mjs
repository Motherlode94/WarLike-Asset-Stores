#!/usr/bin/env node
// R2.08 — live check of the store's HTTP contract, against a deployed site. Nothing here is simulated: every line
// is a real request, and the script exits 1 on the first broken promise. It certifies the store side only.
//   node scripts/check-r2-http.mjs https://warlike-asset-stores.pages.dev [--origin https://warlike-engine.pages.dev] [--sample 12] [--json report.json]
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const args=process.argv.slice(2),opt=n=>{const i=args.indexOf('--'+n);return i<0?null:args[i+1]};
const base=(args[0]||'').replace(/\/$/,'');if(!/^https?:\/\//.test(base)){console.error('Usage : node scripts/check-r2-http.mjs <url du site> [--origin <origine>] [--sample n] [--json fichier]');process.exit(2)}
const origin=opt('origin')||'https://warlike-engine.pages.dev',sample=Number(opt('sample'))||12;
const models=JSON.parse(readFileSync(new URL('../assets/free/warlike-originals/models.json',import.meta.url),'utf8')).filter(m=>m.variants?.length);
const step=Math.max(1,Math.floor(models.length/sample)),picked=models.filter((_,i)=>i%step===0).slice(0,sample);
const report={base,origin,date:new Date().toISOString(),checked:0,failures:[],sources:{}};
const fail=(url,what)=>{report.failures.push({url,what});console.error('✗ '+url+' — '+what)};
for(const m of picked)for(const v of m.variants){
 const url=base+v.url.slice(1),h={origin};report.checked++;
 try{
  const full=await fetch(url,{headers:h}),data=new Uint8Array(await full.arrayBuffer()),src=full.headers.get('x-warlike-source')||'pages';report.sources[src]=(report.sources[src]||0)+1;
  if(full.status!==200){fail(url,'GET '+full.status);continue}
  if(data.length!==v.bytes)fail(url,'taille '+data.length+' ≠ '+v.bytes);
  if(createHash('sha256').update(data).digest('hex')!==v.sha256)fail(url,'SHA-256 différent du catalogue');
  if(!(full.headers.get('content-type')||'').startsWith(v.contentType))fail(url,'Content-Type '+full.headers.get('content-type'));
  if(full.headers.get('access-control-allow-origin')!=='*')fail(url,'CORS absent');
  const etag=full.headers.get('etag');if(!etag)fail(url,'ETag absent');
  else{const again=await fetch(url,{headers:{...h,'if-none-match':etag}});if(again.status!==304)fail(url,'If-None-Match → '+again.status+' (304 attendu)')}
  const head=await fetch(url,{method:'HEAD',headers:h});if(head.status!==200)fail(url,'HEAD '+head.status);
  const part=await fetch(url,{headers:{...h,range:'bytes=0-11'}}),bytes=new Uint8Array(await part.arrayBuffer());
  if(part.status!==206)fail(url,'Range → '+part.status+' (206 attendu)');
  else{if(bytes.length!==12||bytes.some((b,i)=>b!==data[i]))fail(url,'octets de la plage incorrects');
   if(part.headers.get('content-range')!=='bytes 0-11/'+v.bytes)fail(url,'Content-Range '+part.headers.get('content-range'));
   if(new TextDecoder().decode(bytes.slice(0,4))!=='glTF')fail(url,'en-tête glTF absent')}
  const past=await fetch(url,{headers:{...h,range:'bytes='+(v.bytes+10)+'-'}});if(past.status!==416)fail(url,'plage hors fichier → '+past.status+' (416 attendu)');
  if(src==='r2'){const pre=await fetch(url,{method:'OPTIONS',headers:{origin,'access-control-request-method':'GET','access-control-request-headers':'range'}});
   if(pre.status!==204||!/range/i.test(pre.headers.get('access-control-allow-headers')||''))fail(url,'pré-vol CORS '+pre.status);
   const exposed=full.headers.get('access-control-expose-headers')||'';for(const n of ['ETag','Content-Range','Accept-Ranges'])if(!exposed.includes(n))fail(url,n+' non exposé');
   const pinned=await fetch(url+'?v='+v.sha256,{headers:h});if(!/immutable/.test(pinned.headers.get('cache-control')||''))fail(url,'?v=<sha256> non immuable')}
 }catch(e){fail(url,'requête impossible : '+e.message)}
}
if(opt('json'))writeFileSync(opt('json'),JSON.stringify(report,null,1)+'\n');
console.log((report.failures.length?'ÉCHEC':'OK')+' — '+report.checked+' fichiers vérifiés sur '+base+', sources : '+JSON.stringify(report.sources)+', '+report.failures.length+' défaut(s).');
process.exit(report.failures.length?1:0);
