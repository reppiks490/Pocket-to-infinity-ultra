import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(fileURLToPath(new URL("..", import.meta.url)));
const templatePath = resolve(root, "worker/index.template.js");
const dataPath = resolve(root, "remote-registry.json.gz");
const outputPath = resolve(root, "worker/index.js");
const [template, compressed] = await Promise.all([
  readFile(templatePath, "utf8"),
  readFile(dataPath),
]);
if (!template.includes("__REGISTRY_GZIP_BASE64__")) throw new Error("Registry template marker missing");
const rawExecutionModule = await readFile(resolve(root, "worker/execution.module.js"), "utf8");
const baseExecutionModule = rawExecutionModule.replace("__ROUTING_CONTRACTS__",()=>execFileSync("python3",[resolve(root,"scripts/export-routing-contracts.py")],{cwd:root,encoding:"utf8"}).trim()).replace("__TASK_RECIPES__",()=>execFileSync("python3",[resolve(root,"scripts/export-task-recipes.py")],{cwd:root,encoding:"utf8"}).trim());
const upstreamModule = await readFile(resolve(root, "worker/upstream.module.js"), "utf8");
const upstreamPins = JSON.parse(await readFile(resolve(root, "worker/upstream-pins.json"), "utf8"));
const restModule=await readFile(resolve(root,"worker/universe-rest.module.js"),"utf8");
const restPins=JSON.parse(await readFile(resolve(root,"worker/universe-rest-pins.json"),"utf8"));
const researchModule=await readFile(resolve(root,"worker/research.module.js"),"utf8");
const pypiStreamModule=await readFile(resolve(root,"worker/pypi-stream.module.js"),"utf8");
const readDiscovery=await readFile(resolve(root,"execution-bridge/discovery.json"),"utf8");
const discovery=(await readFile(resolve(root,"worker/discovery.module.js"),"utf8")).replace("__DISCOVERY__",()=>readDiscovery);
const taskApp=await readFile(resolve(root,"execution-bridge/task_app.html"),"utf8");
const taskModule=(await readFile(resolve(root,"worker/task-intelligence.module.js"),"utf8"))
  .replace('"__TASK_TEMPLATE__"',()=>JSON.stringify(taskApp));
const executionModule = baseExecutionModule+"\n"+discovery+"\n"+pypiStreamModule+"\n"+researchModule + "\n" + upstreamModule.replace("__UPSTREAM_PINS_JSON__", () => JSON.stringify(upstreamPins)) + "\n" + restModule.replace("__UNIVERSE_REST_JSON__", () => JSON.stringify(restPins))+"\n"+taskModule;
if (!template.includes("__EXECUTION_MODULE__")) throw new Error("Execution module marker missing");
import { mkdir } from 'node:fs/promises'
import { execFileSync } from 'node:child_process'
import { pathToFileURL } from 'node:url'
const file=path=>readFile(resolve(root,path),'utf8')
const out=resolve(root,'build-galaxy')
await mkdir(out,{recursive:true})
const [html,css,engine,art,app,atlas,backend,samples]=await Promise.all(['index.html','style.css','engine.js','illustrate.js','app.js','atlas.js','server.js','examples.json'].map(n=>file('galaxy/'+n)))
// Only pure input validators, calculations and their supporting declarations go in the client.
function segment(start,end){
 const a=baseExecutionModule.indexOf(start), b=baseExecutionModule.indexOf(end,a+1)
 if(a<0||b<0)throw Error('Missing local implementation '+start)
 return baseExecutionModule.slice(a,b)
}
const bindings=Object.fromEntries(['crossref.work','europepmc.search','europepmc.references','europepmc.citations','datacite.doi'].map(id=>[id,restPins[id]]))
const computations=[
 'const EXEC_ROUTE_DESCRIPTIONS={}, UPSTREAM_PINS={}, UNIVERSE_REST='+JSON.stringify(bindings)+', EXEC_PUBLIC_MORE={};',
 restModule.slice(restModule.indexOf("function universeRestValidate"),restModule.indexOf("async function universeRestCall")),
 segment('class ExecRefused','async function execFetchJSON'),
 segment('async function execHandler','  if(route==="github.repository")')+'throw Error("Unknown local calculation");}',
 segment('const EXEC_ANALYTICS=', 'async function execWorkflow'),
 segment('const EXEC_TRANSFORMS=', '// END GALAXY COMPUTE')
].join('\n')
const script=[computations,discovery,researchModule,engine,art,app,atlas].join('\n')
if(script.toLowerCase().includes('</script'))throw Error('Unexpected script closing tag')
const page=html.replace('__STYLE__',()=>css).replace('__BROWSER__',()=>script)
const server=backend.replace('__EXAMPLES__',()=>samples).replace('__PAGE__',()=>JSON.stringify(page))
const taskContract=execFileSync("python3",["-I","-B",resolve(root,"execution-bridge/task_contract.py")],{encoding:"utf8"}).trim();
const code=template.replace('__TASK_CONTRACT__',()=>taskContract).replace('__REGISTRY_GZIP_BASE64__',()=>compressed.toString('base64')).replace('__EXECUTION_MODULE__',()=>executionModule).replace('__GALAXY_SITE__',()=>server)
const temp=resolve(out,'bootstrap.mjs')
await writeFile(temp,code.replace('__DOWNLOAD__','""'))
const {default:worker}=await import(pathToFileURL(temp))
for(const [path,name]of [['/offline.html','Pocket-Galaxy.html'],['/api/galaxy','catalog.json']]){
 const res=await worker.fetch(new Request('https://pocket.test'+path),{},{})
 if(!res.ok)throw Error('Generation failed '+await res.text())
 await writeFile(resolve(out,name),await res.text())
}
const {makeAtlas}=await import('./atlas-bridge.mjs')
const generatedAtlas=makeAtlas(root,computations,discovery,researchModule)
const extra=execFileSync("python3",["-I","-B",resolve(root,"scripts/export-browser-lab.py")],{encoding:'utf8'})
const {numericalModules}=await import('./browser-modules.mjs')
const reviewed=await numericalModules()
await writeFile(resolve(out,"browser-dependencies.json"),JSON.stringify(reviewed.manifest,null,2))
const wbScript=[computations,discovery,researchModule,app.slice(app.indexOf('function reference(x){'),app.indexOf('function heading(')),app.slice(app.indexOf('async function localCompute('),app.indexOf('const snapshot=')),await file('galaxy/browser-files.js'),reviewed.script,await file('galaxy/browser-measurements.js'),await file('galaxy/workbench.js')].join('\n')
if(wbScript.toLowerCase().includes('</script'))throw Error('Unexpected workbench closing tag')
const dataTag=(id,s)=>'<script type="application/json" id="workbench-'+id+'">'+s.replaceAll('<','\\u003c')+'</script>'
const wbEmbed=dataTag('data',await file('build-galaxy/catalog.json'))+dataTag('extra',extra)+dataTag('recipe',JSON.stringify(JSON.parse(await file('portable/recipes.json')).find(x=>x.route==='workflow.csv_excel')))+'<script>(()=>{\n'+wbScript+'\n})();</script>'
const bare=await file('portable/Workbench.html')
const wb=bare.replace('<!--POCKET_BROWSER-->',()=>wbEmbed).replace('<meta charset="utf-8">',"<meta charset='utf-8'><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; base-uri 'none'; form-action 'none'\">")
await writeFile(resolve(out,'Pocket-Workbench.html'),wb)
execFileSync('python3',[resolve(root,'scripts/pack-galaxy.py')],{cwd:root,stdio:'inherit'})
const archive=await readFile(resolve(out,'pocket.zip'))
const offline=await readFile(resolve(out,'Pocket-Galaxy.html'))
const split=archive.indexOf(offline)
if(split<1||archive.indexOf(offline,split+1)!==-1)throw Error('Desktop HTML position is ambiguous')
const pieces=[archive.subarray(0,split).toString('base64'),archive.subarray(split+offline.length).toString('base64'),offline.length]
const {gzipSync}=await import("node:zlib")
const client=await file("galaxy/serve-atlas.js")
const photo=generatedAtlas.page.match(/data:image\/webp;base64,[a-zA-Z0-9+/=]{500000,}/)?.[0]
const bases=photo&&generatedAtlas.page.split(photo).length>2?[photo,generatedAtlas.page.replaceAll(photo,'__RC_ASSET__')]:['',generatedAtlas.page]
const atlasSource=client.replace('__ATLAS_CONTENT__',()=>JSON.stringify(gzipSync(JSON.stringify(bases),{level:9}).toString("base64"))).replace('__ATLAS_ORDER__',()=>JSON.stringify(generatedAtlas.positions))
const embedded=code.replace('__DOWNLOAD__',()=>JSON.stringify(pieces))+"\n"+atlasSource
console.log('Compressed script bytes',gzipSync(embedded,{level:9}).length)
await writeFile(outputPath,embedded)
console.log('Plugin bytes',archive.length,'Worker bytes',Buffer.byteLength(embedded))
