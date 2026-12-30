import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {reference} from '../reference.mjs'
import {validate} from '../schema.mjs'

const text=name=>readFileSync(new URL('../'+name,import.meta.url),'utf8')
const hash=s=>createHash('sha256').update(s).digest('hex')
const origin=JSON.parse(text('reference_data/source.json'))
const source=JSON.parse(text('reference.mjs').match(/^const source=(.*)$/m)[1])
const copy=text('reference_data/allascii.txt')
assert.equal(hash(source),'77fb90e66c40db3e6eb16630bc9c88e4c7c8beddbe5e71be406f2f26e3f67e67')
assert.equal(hash(source),origin.sourceSha256)
assert.equal(Buffer.byteLength(source),origin.sourceBytes)
assert.equal(hash(copy),origin.readableSha256)
assert.equal(copy,source.replace(/ +$/gm,''))
const byId=new Map(reference.map(t=>[t.id.slice(4),t]))
assert.equal(byId.size,9)
let calls=0,comparisons=0,refusals=0
function run(name,override={}){
 const t=byId.get(name)
 const result=validate(t.output,t.run(validate(t.input,{...t.example,...override})))
 calls++
 return result
}
function near(x,y,tol=2e-12){
 assert.ok(Number.isFinite(x)&&Number.isFinite(y)&&Math.abs(x-y)<=tol*Math.max(Math.abs(x),Math.abs(y),1e-60),
  'expected '+y+' got '+x)
 comparisons++
}
function reject(name,override){
 assert.throws(()=>run(name,override))
 refusals++
}
for(const name of byId.keys()){
 run(name)
 reject(name,{extra:true})
 reject(name,{[Object.keys(byId.get(name).example)[0]]:null})
}
const all=[]
for(let offset=0;offset<355;offset+=20){
 const list=run('constants',{query:'*',offset,limit:20})
 assert.equal(list.matches,355)
 all.push(...list.records)
}
assert.equal(all.length,355)
assert.equal(new Set(all.map(x=>x.name)).size,355)
const rows=copy.split('\n').slice(11)
for(const [i,r] of all.entries()){
 assert.equal(r.line,i+12)
 assert.equal(rows[i].split(/\s{2,}/).join('|'),[r.name,r.raw,r.uncertainty,...(r.unit==='1'?[]:[r.unit])].join('|'))
 near(r.value,parseFloat(r.raw.replaceAll(' ','').replace('...','')))
 near(r.standardUncertainty,r.exact?0:parseFloat(r.uncertainty.replaceAll(' ','')))
 assert.equal(r.exact,r.uncertainty==='(exact)')
}
assert.equal(run('constants',{query:' PLANCK CONSTANT '}).value,6.62607015e-34)
assert.equal(run('constants',{query:'wavelength wien'}).records[0].raw,'2.897 771 955... e-3')
assert.equal(run('constants',{query:'speed light vacuum'}).unit,'m s^-1')
assert.equal(run('constants',{query:'vacuum electric permittivity'}).records[0].standardUncertainty,1.4e-21)
reject('constants',{query:'xyz-nothing'})
reject('constants',{query:' '})
reject('constants',{offset:354})
reject('constants',{limit:100})

for(const wavelengthNm of [10,350,555,680,950,10000,100000]){
 const light=run('photon',{wavelengthNm,powerMw:3,efficiency:.45})
 near(light.electronVolts*wavelengthNm,1239.8419843320026)
 near(light.joules*light.photonsPerSecond,.00135)
 near(light.frequencyHz*wavelengthNm,299792458e9)
 for(const objectMm of [50,100,1000]){
  const a=run('lens',{wavelengthNm,objectMm,focalMm:25})
  near(1/a.imageMm+1/objectMm,1/25)
  near(a.magnification,-25/(objectMm-25))
  near(a.airyDiameterUm/a.imageMm,2.44*wavelengthNm/10000)
 }
}
reject('photon',{efficiency:1.1})
reject('lens',{objectMm:50})
reject('lens',{objectMm:30})
for(const ambientC of [-50,0,25,80]){
 for(const watts of [0,.1,1,10,30]){
  const r=run('radiator',{ambientC,watts})
  near(r.convectionW+r.radiationW,watts)
  if(watts)near(r.radiationW,.85*.012*5.670374419e-8*((r.surfaceC+273.15)**4-(ambientC+273.15)**4),1e-9)
  const conv=run('radiator',{ambientC,watts,emissivity:0})
  near(conv.riseK,watts/(12*.012))
  const rad=run('radiator',{ambientC,watts,convection:0})
  near(rad.surfaceC+273.15,Math.pow((ambientC+273.15)**4+watts/(.85*.012*5.670374419e-8),.25),1e-9)
 }
}
reject('radiator',{emissivity:0,convection:0})
reject('radiator',{watts:100000,areaCm2:1})
const thermal=run('noise',{currentUa:0,temperatureC:26.85})
near(thermal.shotArms,0)
near(thermal.johnsonVrms**2,4*1.380649e-23*300*1e7)
near(run('noise',{bandwidthHz:4000}).totalUvRms,2*run('noise').totalUvRms)
reject('noise',{temperatureC:-273.15})
for(const loadOhm of [100,500,1000,12000,100000]){
 const d=run('divider',{loadOhm})
 near(d.outputV,2.5*loadOhm/(5000+loadOhm))
 near(d.loadingPercent,100*(2.5-d.outputV)/2.5)
 near(d.sourceMa*5,d.topMw+d.bottomMw+d.loadMw)
}
reject('divider',{loadOhm:0})
for(const relativePermittivity of [1,1.5,2.25,3.5]){
 const co=run('coax',{relativePermittivity})
 near(co.delayNs,2e9*Math.sqrt(relativePermittivity)/299792458,1e-10)
 near(co.impedanceOhm*co.capacitancePfPerM,co.delayNs*500)
}
reject('coax',{shieldInsideMm:1})
for(const frequencyHz of [1,100,1e4/(2*Math.PI),1e5,1e7]){
 const lo=run('rc',{frequencyHz}),hi=run('rc',{frequencyHz,output:'resistor'})
 near(lo.gain**2+hi.gain**2,1)
 near(hi.phaseDegrees-lo.phaseDegrees,90)
 near(lo.cutoffHz,1e4/(2*Math.PI))
}
reject('rc',{frequencyHz:NaN})
reject('rc',{output:'source'})
const wire=run('trace',{lengthMm:1000,widthMm:10,thicknessUm:100,temperatureC:20,currentA:2})
near(wire.ohms,.017241)
near(wire.lossMw,wire.dropMv*2)
reject('trace',{widthMm:0})
console.log(JSON.stringify({tools:byId.size,nistRows:all.length,calls,comparisons,refusals,
 sourceSha256:origin.sourceSha256,scope:'Offline analytic and conservation checks, all NIST rows and original data bytes'}))
