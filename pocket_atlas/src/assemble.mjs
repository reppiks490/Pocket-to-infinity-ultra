// Run with Node 20+ from the project root. Dist is also the editable source for the web edition.
import { readFileSync as read, writeFileSync as write, readdirSync as ls } from 'node:fs';
import { webcrypto } from 'node:crypto';
import { Script, runInNewContext } from 'node:vm';
const load = name => read('dist/'+name,'utf8');
const dataURL=(type,path)=>'data:'+type+';base64,'+read('dist/'+path).toString('base64');
const serialize=value=>JSON.stringify(value).replaceAll('<','\\u003c').replaceAll('>','\\u003e').replaceAll('&','\\u0026');
const catalog=JSON.parse(load('catalog.json'));
const repoCatalog=JSON.parse(load('repo-catalog.json'));
if(repoCatalog.length!==150 || new Set(repoCatalog.map(x=>x.repo)).size!==150)throw Error('Repository Run Deck must contain 150 unique projects');
if(repoCatalog.some(x=>!x.sha||!/^[0-9a-f]{40}$/i.test(x.sha)||!x.readme_sha256||!/^[0-9a-f]{64}$/i.test(x.readme_sha256)||x.archived||!x.readme_present||!x.source_url?.includes(x.sha)||!x.README_url?.includes(x.sha)))throw Error('Repository Run Deck has an unpinned, archived or uninspected source record');
if(new Set(repoCatalog.map(x=>x.category)).size!==10)throw Error('Repository Run Deck must cover 10 domains');
const ctx={catalog,TextEncoder,URL,URLSearchParams,crypto:webcrypto,clamp:(n,lo,hi)=>Math.min(hi,Math.max(lo,n))};
runInNewContext(['provider-samples.js','providers.js','observations.js','science.js','sphere.js','library.js'].map(load).join('\n')+'\nconst view={items:parseCatalog(catalog),catalog};\n'+load('compute.js')+
  '\nthis.items=view.items;this.calculate=Compute.run;this.tours=TOURS;this.stops=tourSamples;',ctx);
const calculations=ctx.items.filter(e=>e.isLocal);
const examples=[];
for(const entry of calculations){
  const input=entry.row[4];
  const result=await ctx.calculate(entry.raw,input);
  examples.push({record:entry.id,name:entry.name,route:entry.raw,input,result});
}
write('dist/calculation-examples.json',JSON.stringify(examples,null,2)+'\n');
let count=0;
for(const t of ctx.tours) {
  for(const [key] of t.steps) {
    const entry=ctx.items.find(e=>e.raw===key);
    if(!entry)throw Error('Unknown tour stop '+key);
    if(entry.isLocal&&ctx.stops[t.id]?.[key])await ctx.calculate(key,ctx.stops[t.id][key]);
    count++;
  }
}
const api=runInNewContext(['flow.js','recipes.js','missions.js'].map(load).join('\n')+'\nFlow.init();({Flow,Recipes,Providers,Missions})',ctx);
const {Flow,Recipes,Providers,Missions}=api;
const recipeList=Recipes.list();
let stepCount=0;
for(const recipe of recipeList){
  const saved=Flow.validate(JSON.parse(JSON.stringify(Recipes.build(recipe.id))));
  const outputs=new Map();
  for(const n of saved.nodes){
    const entry=Flow.find(n.tool),input=Flow.resolve(n,outputs);
    const output=entry.isOnline?Providers.sample(entry.raw,input):await Flow.local(entry,input);
    if(!output)throw Error('Missing example for '+entry.raw);
    outputs.set(n.id,{ok:true,input,output});stepCount++;
  }
}
for(const t of ctx.items.filter(x=>x.isOnline))if(!Providers.sample(t.raw,t.row[4]))throw Error('No offline sample for '+t.raw);
for(const m of Missions.list){
  const {name,rows,source,primary,secondary}=Missions.data(m.id);
  const base=await Flow.local(Flow.find('mix.data'),{rows,source});
  await Flow.local(Flow.find('mix.compare'),{x:base.rows.map(r=>r[primary]),y:base.rows.map(r=>r[secondary])});
}
console.log(Providers.routes.length,'lookup snapshots ·',recipeList.length,'recipes ·',stepCount,'steps ·',Missions.list.length,'connected missions');
console.log(repoCatalog.length,'pinned GitHub REA dossiers ·',repoCatalog.filter(x=>x.quickstart).length,'README setup snippets ·',repoCatalog.filter(x=>x.test_command).length,'README test notes');
const html=load('index.html'),css=Array.from(html.matchAll(/<link rel="stylesheet" href="([^"]+)">/g),m=>load(m[1])).join('\n');
const icon=dataURL('image/svg+xml','mark.svg');
const images={};
for(const filename of ls('dist/assets/planets').filter(f=>f.endsWith('.webp'))){
  const key='assets/planets/'+filename;
  images[key]=dataURL('image/webp',key);
}
for(const filename of ls('dist/assets/sky').filter(f=>f.endsWith('.webp'))){
  const key='assets/sky/'+filename;
  images[key]=dataURL('image/webp',key);
}
for(const filename of ls('dist/assets/nasa').filter(f=>f.endsWith('.jpg'))){
  const key='assets/nasa/'+filename;
  images[key]=dataURL('image/jpeg',key);
}
const rights = ['inter','manrope'].map(name=>load('assets/'+name+'-OFL.txt')).concat(
  'Earth textures from the three.js examples, earth_atmos_2048.jpg and earth_clouds_1024.png.',
  load('assets/three-license.txt')
).join('\n');
const galaxy=dataURL('image/webp','assets/andromeda.webp');
images['assets/andromeda.webp']=galaxy;
const inlineCSS=':root{--galaxy:url("'+galaxy+'")}\n'+css.replaceAll(/url\(["']?assets\/andromeda.webp["']?\)/g,'var(--galaxy)')
  .replaceAll(/url\(["']?(assets\/(?:sky|planets)\/[^"')]+.webp)["']?\)/g,(m,k)=>'url("'+images[k]+'")')
  .replaceAll('assets/inter.woff2',dataURL('font/woff2','assets/inter.woff2'))
  .replaceAll('assets/manrope.woff2',dataURL('font/woff2','assets/manrope.woff2'));
const scripts=Array.from(html.matchAll(/<script src="([^"]+)"><\/script>/g),m=>load(m[1])).join('\n');
new Script(scripts);
const inlineScripts='<script id="pocket-data" type="application/json">'+serialize(catalog)+'</script>\n'+
  '<script id="font-licenses" type="text/plain">'+rights+'</script>\n'+
  '<script>window.atlasAssets='+serialize(images)+';window.atlasExamples='+serialize(examples)+';window.atlasRepoCatalog='+serialize(repoCatalog)+';</script>\n'+
  '<script>\n'+scripts.replace(/<\/script/gi,'<\\/script')+'\n</script>';
const output=html.replaceAll(/<link rel="preload" [^>]*>/g,'')
  .replaceAll('mark.svg',icon)
  .replace('<link rel="stylesheet" href="atlas.css">',()=>'<style>\n'+inlineCSS+'\n</style>')
  .replaceAll(/<link rel="stylesheet" href="[^"]+">/g,'')
  .replaceAll(/<script src="[^"]+"><\/script>/g,'')
  .replace('</body>',()=>inlineScripts+'\n</body>');
write('dist/Pocket-Atlas.html',output.replace(/[ \t]+$/gm,'').trimEnd()+'\n');
console.log('Pocket',catalog.edition,'·',ctx.items.length,'entries ·',ctx.tours.length,'tours ·',count,'stops ·',examples.length,'completed calculation examples');
console.log('Offline file',Buffer.byteLength(output),'bytes ·',Object.keys(images).length-1,'bundled images');

