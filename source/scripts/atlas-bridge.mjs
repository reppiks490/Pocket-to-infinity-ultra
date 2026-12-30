import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
import {resolve} from 'node:path'
export function makeAtlas(root,compute,discovery,research){
 const dir=resolve(root,'star-atlas'),read=p=>fs.readFileSync(resolve(dir,p),'utf8')
 const index=JSON.parse(fs.readFileSync(resolve(root,'build-galaxy/catalog.json')))
 // New native routes may shift the reference groups. Preserve v2 ordinal IDs by
 // partitioning by the original route name and keeping each reference group intact.
 const oldLocals=JSON.parse(read('original-calculators.json'))
 const ids=JSON.parse(read('v2-identity.json'))
 const recordToIndex=new Map()
 for(const [i,r]of index.rows.entries()){
  const key=JSON.stringify(r.slice(0,2));if(!recordToIndex.has(key))recordToIndex.set(key,[])
  recordToIndex.get(key).push(i)
 }
 const mapped=ids.map(key=>{const i=recordToIndex.get(JSON.stringify(key))?.shift();if(i==null)throw Error('Atlas record missing '+key[1]);return i})
 const skip=new Set(mapped)
 const positions=[...mapped,...index.rows.map((_,i)=>i).filter(i=>!skip.has(i))]
 const catalog={...index,rows:positions.map(i=>index.rows[i])}
 const core=['const PocketCore=(()=>{',compute,discovery,research,
 'const original=new Set('+JSON.stringify(oldLocals)+');',
 'return {has:id=>!original.has(id),run:async(id,a)=>{if(!Object.hasOwn(EXEC_ROUTE_DESCRIPTIONS,id)&&!Object.hasOwn(RESEARCH_ROUTES,id)&&!Object.hasOwn(GALAXY_ROUTES,id))throw Error("No local calculation for "+id);const valid=execValidate(id,a);return execHandler(id,valid,null,()=>{throw Error("Network access disabled")})}}})();'].join('\n')
 fs.writeFileSync(resolve(dir,'dist/pocket-core.js'),core)
 fs.writeFileSync(resolve(dir,'dist/catalog.json'),JSON.stringify(catalog))
 execFileSync(process.execPath,['src/assemble.mjs'],{cwd:dir,stdio:'inherit'})
 let page=read('dist/Pocket-Atlas.html')
 const old=page.match(/<script id="pocket-data" type="application\/json">[\s\S]*?<\/script>/)
 if(!old)throw Error('Atlas catalog missing')
 page=page.replace(old[0],'<script id="pocket-data" type="application/json">__MAP_DATA__</script>')
 return {page,positions}
}
