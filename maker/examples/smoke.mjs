import assert from 'node:assert/strict'
import {readFileSync,readdirSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {chain,deliver,execute} from '../engine.mjs'
import {strictJSON} from '../../signal_lab/strict.mjs'

const here=new URL('./',import.meta.url)
const read=name=>strictJSON(readFileSync(new URL(name,here),'utf8'))
const compare=(v,expected)=>assert.ok(Math.abs(v-expected)<1e-7*expected)
const checks={
 'desk-shelf':r=>{
  assert.equal(r.sheets,1)
  assert.equal(r.placements.length,5)
  const area=xs=>xs.reduce((s,p)=>s+p.width*p.height,0)
  assert.equal(area(r.placements),124.5*(268*2+342*3))
  assert.equal(area(r.placements)+area(r.remnants)+r.kerfArea,(600-12)**2)
 },
 'photo-frame':r=>{
  assert.ok(r.proven&&r.count===1)
  assert.deepEqual(r.bars[0].cuts.map(c=>c.length).sort((a,b)=>a-b),[140,140,190,190])
  assert.equal(r.bars[0].offcut,740-2*8-3*3-2*(140+190))
 },
 'coin-tray':r=>assert.deepEqual([r.blankWidth,r.blankHeight,r.folds.length],[105+2*19,70+2*19,4]),
 'luggage-tag':r=>{
  assert.equal(r.outlines.length,2)
  for(const [x,y] of r.folds.flat())assert.ok(x>=13-1e-8&&x<=74+1e-8&&y>=4&&y<=24)
 },
 'cable-labels':r=>assert.deepEqual(r.labels,Array.from({length:12},(_,i)=>'PATCH-'+(i+11))),
 'camera-pad':r=>{
  const volume=(72*42-4*5*5/2)*3
  compare(r.volume,volume)
  compare(r.grams,volume*1.18/1000)
 },
 'leather-seam':r=>{
  assert.equal(r.centers.length,65)
  compare(r.perimeter,r.count*r.pitch)
  assert.ok(r.pitch>3.95&&r.pitch<4.05)
 },
 'fluted-knob':r=>{
  const inspected=execute('solid.audit',{mesh:r})
  assert.ok(inspected.closed&&inspected.signedVolume>0&&inspected.components===1)
  assert.equal(inspected.max[2]-inspected.min[2],18)
 },
 'wheel-clearance':r=>assert.ok(!r.surfaceContact&&r.relation==='disjoint'),
 'warm-trace':r=>{
  assert.ok(r.ohms>1.7241e-8*.075/(.0015*.000035))
  compare(r.dropMv,350*r.ohms)
  compare(r.lossMw,.35*r.dropMv)
 }
}
const files=readdirSync(here).filter(x=>x.endsWith('.json'))
assert.equal(files.length,Object.keys(checks).length)
const plans={}
let steps=0,chains=0,exports=0,bindings=0
for(const file of files){
 const name=file.slice(0,-5)
 const plan=plans[name]=read(file)
 const out=await deliver(plan)
 assert.deepEqual(out.skipped,[])
 assert.equal(out.receipts.length,plan.steps.length)
 assert.equal(Buffer.from(out.download.base64,'base64').readUInt32LE(0),0x04034b50)
 const formats=out.result.outlines?['template.svg','template.dxf','template.pdf']:
   out.result.vertices?['part.stl','part.3mf']:[]
 assert.deepEqual(out.outputs.map(f=>f.name),formats)
 checks[name](out.result)
 steps+=plan.steps.length
 if(plan.steps.length>1)chains++
 bindings+=plan.steps.reduce((n,s)=>n+Object.keys(s.bind||{}).length,0)
 exports+=out.outputs.length
}
const replay=read('photo-frame.replay')
assert.deepEqual(replay.plan,plans['photo-frame'])
function cliReplay(value){
 const out=spawnSync(process.execPath,[fileURLToPath(new URL('../cli.mjs',here)),'replay'],
  {env:{},input:JSON.stringify(value),encoding:'utf8',timeout:15000})
 assert.ifError(out.error)
 return out
}
const valid=cliReplay(replay)
assert.equal(valid.status,0,valid.stderr)
checks['photo-frame'](strictJSON(valid.stdout).result)
replay.plan.steps[0].args.width+=1
const refused=cliReplay(replay)
assert.equal(refused.status,1)
assert.match(refused.stderr,/Receipt differs/)
const moved=plans['wheel-clearance']
moved.steps[2].args.translate=[.4,0,0]
const {result}=await chain(moved)
assert.ok(result.surfaceContact&&result.relation==='overlap')
console.log(JSON.stringify({projects:files.length,steps,chains,bindings,exports,projectZips:files.length,
 savedReceiptReplayed:true,editedInputRefused:true,shaftInterferenceDetected:true}))
