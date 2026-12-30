import assert from 'node:assert/strict'
import {sensor} from '../sensor.mjs'
const fn=Object.fromEntries(sensor.map(d=>[d.id.slice(7),d.run]))
const near=(a,b)=>assert.ok(Math.abs(a-b)<=1e-10*Math.max(1,Math.abs(b)),a+' != '+b)
const data={csv:'\uFEFFt,"V, ""A""",note\r\n0,1e-1,"free\ntext"\r\n.8,+.8,abc',separator:'comma',header:true,channel:1,timeColumn:0}
const table=fn.read(data)
assert.deepEqual(table.columns,['t','V, "A"','note'])
assert.deepEqual(table.values,[.1,.8])
near(table.sampleRate,1.25)
for(const csv of [
 'a,b\n1,0\n\n2,1', 'a,b\n1,0\n2', 'a,b\n1,1\n3,NaN','a,b\n1,0\n2,', 'a,b\n1,"0"x\n3,9',
 'a,b\n0,1\n0,2', 'a,b\n1,1\n2,0x11', 'a,b\n1,2\n2,"9','a,b\n1,2\n3,1e300',
 'a,b\n1,2\n3,=SUM(A1)','a,b\n1,2\n\n2,4\n3,1e400'
])assert.throws(()=>fn.read({...data,csv}))
assert.throws(()=>fn.read({...data,sampleRate:2}))
assert.throws(()=>fn.read({...data,channel:0}))
assert.deepEqual(fn.read({csv:'12;2\n14;3\n',separator:'semicolon',header:false,channel:1,sampleRate:5}).times,[0,.2])
assert.deepEqual(fn.read({csv:'t\tv\n1\t9\n2\t3',separator:'tab',header:true,channel:1,timeColumn:0}).values,[9,3])
const timing=fn.clock({times:[1,2,3,4,5,7]})
assert.deepEqual(timing.gapAfter,[4])
assert.equal(timing.uniform,false)
near(timing.medianStep,1)
near(timing.sampleRate,5/6)
assert.throws(()=>fn.clock({times:[9,7]}))
const levels=fn.levels({values:[-3,0,3,4]})
near(levels.mean,1)
near(levels.p05,-2.55)
near(levels.p95,3.85)
near(levels.median,1.5)
near(levels.rms,Math.sqrt(8.5))
near(levels.acRms,Math.sqrt(7.5))
assert.equal(fn.levels({values:[0,0]}).crestDefined,false)
const rate=fn.allan({values:Array.from({length:129},(_,i)=>3*i+5),sampleRate:8})
for(const {blockSamples:m,deviation,pairs,tauSeconds} of rate.levels){
 near(deviation,3*m/Math.SQRT2)
 assert.equal(pairs,130-2*m)
 near(tauSeconds,m/8)
}
assert.deepEqual(fn.rainflow({values:[0,0,1,4,2,3,0]}),{
 turns:5,total:2,cycles:[{range:1,mean:2.5,count:1},{range:4,mean:2,count:.5},{range:4,mean:2,count:.5}]
})
assert.deepEqual(fn.rainflow({values:[4,4,4]}).cycles,[])
for(let n=3;n<=100;n++){
 const x=Array.from({length:n},(_,i)=>(n*i*i*31)%47)
 const {cycles}=fn.rainflow({values:x})
 near(cycles.reduce((s,c)=>s+2*c.count*c.range,0),x.slice(1).reduce((s,v,i)=>s+Math.abs(v-x[i]),0))
}
const energy=fn.energy({values:[3,-1,0,4,4],times:[0,3600,7200,16200,19800],maxGap:3600})
near(energy.deliveredWh,5.125)
near(energy.returnedWh,.625)
near(energy.netWh,4.5)
assert.equal(energy.coveredSeconds,10800)
assert.equal(energy.excludedSeconds,9000)
assert.throws(()=>fn.energy({values:[5,5],times:[0,4],maxGap:1}))
const axes=fn.triaxial({x:[3,3],y:[4,-4],z:[0,0]})
near(axes.vectorRms,5)
near(axes.dynamicRms,4)
assert.throws(()=>fn.triaxial({x:[3,3],y:[4,-4],z:[0,0,1]}))
const rails=fn.clipping({values:[1,1,-1,-1,0,-1],low:-1,high:1,minRun:2})
near(rails.fraction,2/3)
assert.deepEqual(rails.runs,[{rail:'high',start:0,endExclusive:2},{rail:'low',start:2,endExclusive:4}])
const shift=fn.cusum({values:[2,2,-2,-2],baseline:0,scale:1,limit:3,allowance:.5})
assert.deepEqual(shift.crossings,[{index:1,direction:'up',score:3},{index:3,direction:'down',score:-3}])
console.log('Sensor checks passed • tables, clocks, levels, stability, load cycles, energy, axes, saturation, changes')
const meter=fn.energy({values:Array(101).fill(3600),times:Array.from({length:101},(_,i)=>i/10),maxGap:.1})
near(meter.netWh,10)
const fixed=Array(8192).fill(1e9-.07)
assert.equal(fn.triaxial({x:fixed,y:fixed,z:fixed}).dynamicRms,0)
assert.equal(fn.read({csv:'1\n2\n3\n4',header:false,separator:'comma',channel:0,sampleRate:1e8}).sampleRate,1e8)
