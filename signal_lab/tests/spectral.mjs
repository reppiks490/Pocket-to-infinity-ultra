// Standalone numerical checks. Only synthetic measurements, no provider access.
import assert from 'node:assert/strict'
import {spectral} from '../spectral.mjs'

const tau=2*Math.PI
const series=(n,fn)=>Array.from({length:n},(_,i)=>fn(i))
const sum=v=>v.reduce((s,x)=>s+x,0)
const avg=v=>sum(v)/v.length
const cos=(n,k,phase=0,a=1)=>series(n,i=>a*Math.cos(tau*i*k/n+phase))
const routes=new Map(spectral.map(t=>[t.id,t]))
assert.equal(routes.size,14)
let calls=0, refusals=0, comparisons=0
function close(x,y,eps=1e-9) {
  assert.ok(Math.abs(x-y)<=eps*Math.max(1,Math.abs(y)),x+' differs from '+y+' beyond tolerance '+eps)
  comparisons++
}
function same(a,b,eps) {
  assert.equal(a.length,b.length)
  a.forEach((x,i)=>close(x,b[i],eps))
}
function contract(value,schema) {
  switch(schema.type) {
    case 'array':
      assert.ok(Array.isArray(value))
      assert.ok(value.length>=schema.minItems && value.length<=schema.maxItems)
      for (const item of value) contract(item,schema.items)
      return
    case 'object':
      assert.equal(Object.getPrototypeOf(value),Object.prototype)
      assert.equal(schema.additionalProperties,false)
      for (const key of schema.required) assert.ok(Object.hasOwn(value,key),key)
      for (const [key,item] of Object.entries(value)) {
        assert.ok(Object.hasOwn(schema.properties,key),key)
        contract(item,schema.properties[key])
      }
      return
    case 'integer': assert.ok(Number.isInteger(value)); break
    case 'number': assert.ok(Number.isFinite(value)); break
    default: assert.equal(typeof value,schema.type)
  }
  if (schema.enum) assert.ok(schema.enum.includes(value))
  if (schema.minimum!=null) assert.ok(value>=schema.minimum && value<=schema.maximum)
}
function run(name,args) {
  const t=routes.get('spectrum.'+name)
  contract(args,t.input)
  const before=JSON.stringify(args)
  const result=t.run(args)
  assert.equal(JSON.stringify(args),before)
  contract(result,t.output)
  assert.ok(JSON.stringify(result).length<2500000)
  calls++
  return result
}
function refuse(name,args,reason) {
  const t=routes.get('spectrum.'+name)
  contract(args,t.input)
  assert.throws(()=>t.run(args),reason)
  refusals++
}
for (const tool of spectral) run(tool.id.slice(9),tool.example)

// Slow, independent definition of a DFT bin.
function dft(x,k) {
  let r=0,i=0
  for (let j=0; j<x.length; j++) {
    r+=x[j]*Math.cos(-tau*j*k/x.length)
    i+=x[j]*Math.sin(-tau*j*k/x.length)
  }
  return [r,i]
}
function direct(x,rate,window,removeMean) {
  const n=x.length
  const w=series(n,i=>{
    const s=Math.sin(Math.PI*i/n)
    if (window==='hann') return s**2
    if (window==='hamming') return .08+.92*s**2
    if (window==='blackman') return .36*s**2+.64*s**4
    return 1
  })
  const mean=removeMean ? avg(x) : 0
  const y=x.map((v,i)=>(v-mean)*w[i])
  const energy=sum(w.map(v=>v*v))
  const full=series(n,i=>Math.hypot(...dft(y,i))**2/(rate*energy))
  const density=full.slice(0,1+Math.floor(n/2)).map((v,i)=>i>0 && 2*i!==n ? v+full[n-i] : v)
  return {density,power:sum(y.map(v=>v*v))/energy}
}
for (const n of [8,9,10,13,16,23,31,32,49,70,97,127]) {
  const sampleRate=391.4
  const x=series(n,i=>5+Math.sin(i*.62)+Math.cos(i*.725)+i%5)
  for (const window of ['rectangular','hann','hamming','blackman']) {
    for (const detrend of [true,false]) {
      const expected=direct(x,sampleRate,window,detrend)
      const actual=run('psd',{values:x,sampleRate,window,detrend})
      same(actual.density,expected.density)
      close(actual.power,expected.power)
      same(actual.frequencies,series(expected.density.length,i=>sampleRate*i/n))
    }
  }
}

// The extreme real bins have no distinct negative-frequency partner.
const edge={values:series(16,i=>1+(i%2 ? -3 : 3)),sampleRate:16,detrend:false,window:'rectangular'}
const integrated=run('bands',{...edge,bands:[[0,.25],[.25,7.5],[7.5,8],[0,8]]})
same(integrated.powers,[.5,.5,9,10])
same(integrated.fractions,[.05,.05,.9,1])
const odd=run('bands',{values:cos(15,7),sampleRate:15,window:'rectangular',bands:[[0,7],[7,7.5]]})
same(odd.powers,[.25,.25])
refuse('bands',{...edge,bands:[[1,8.01]]},/Nyquist/)
refuse('bands',{...edge,bands:[[2,2]]},/increase/)

const flat=run('features',{values:series(9,i=>i===0?1:0),sampleRate:9,window:'rectangular',detrend:false})
close(flat.centroid,20/9)
close(flat.bandwidth,Math.sqrt(60/9-(20/9)**2))
close(flat.flatness,2**(4/5)/(9/5))
close(flat.entropy,(Math.log(9)-8*Math.log(2)/9)/Math.log(5))
assert.equal(flat.rolloff,4)
const zeros={values:Array(32).fill(0),sampleRate:32}
refuse('features',zeros,/nonzero/)
assert.equal(run('peaks',zeros).peaks.length,0)
const mixed=cos(256,10.25).map((v,i)=>v+.25*Math.cos(tau*42*i/256))
const p=run('peaks',{values:mixed,sampleRate:256})
assert.equal(p.peaks.length,2)
close(p.peaks[0].frequency,10.25,.002)
close(p.peaks[1].frequency,42,.0001)
assert.equal(run('peaks',{values:mixed,sampleRate:256,separation:40}).peaks.length,1)
assert.equal(run('peaks',{values:mixed,sampleRate:256,relativeFloor:.13}).peaks.length,1)

const sampled={values:series(31,i=>i%7-i*i/64),sampleRate:20,frameSize:9,hopSize:5}
const stft=run('spectrogram',sampled)
same(stft.times,[.2,.45,.7,.95,1.2])
const rows=series(5,i=>direct(sampled.values.slice(5*i,5*i+9),20,'hann',true))
rows.forEach(({density},i)=>same(stft.density[i],density))
const welch=run('welch',sampled)
same(welch.density,series(5,i=>avg(rows.map(row=>row.density[i]))))
close(welch.power,avg(rows.map(row=>row.power)))
assert.equal(welch.frames,5)
refuse('welch',{...sampled,frameSize:34},/fits/)
refuse('spectrogram',{...sampled,hopSize:10},/Hop/)
refuse('spectrogram',{values:Array(8192).fill(0),sampleRate:1,frameSize:64,hopSize:1},/cells/)
const chirp=series(8192,i=>Math.cos(tau*(32*i+i*i/32)/8192))
const scan=run('spectrogram',{values:chirp,sampleRate:8192,frameSize:256,hopSize:64})
assert.equal(scan.times.length,125)
const argmax=x=>x.indexOf(Math.max(...x))
assert.equal(argmax(scan.density[0]),1)
assert.equal(argmax(scan.density.at(-1)),17)

// Rotate the response by a known phase. Flip alternate frames to destroy coherence.
const pair={reference:cos(400,48),values:cos(400,48,-.6,2),sampleRate:400,frameSize:25,hopSize:25}
const h=run('coherence',pair)
close(h.phase[3],-.6)
close(h.gain[3],2)
close(h.coherence[3],1)
assert.equal(h.valid[8],false)
assert.equal(h.phase[8],0)
const alternating=pair.values.map((v,i)=>Math.floor(i/25)%2 ? v : -v)
close(run('coherence',{...pair,values:alternating}).coherence[3],0)
refuse('coherence',{...pair,reference:pair.reference.slice(1)},/equal/)
refuse('coherence',{...pair,frameSize:400},/two complete/)

// Trial phase is referenced to the first observation, even at a large time origin.
const times=series(75,i=>10000+i/5+.035*Math.sin(i))
const irregular={times,values:times.map(t=>32+1.75*Math.cos(tau*1.15*(t-times[0])-.9)),
  minFrequency:.4,maxFrequency:1.9,steps:151}
const best=run('lomb_scargle',irregular)
close(best.frequency,1.15)
close(best.bestPower,1)
close(best.amplitude,1.75)
close(best.phase,-.9)
close(best.offset,32)
refuse('lomb_scargle',{...irregular,times:times.slice(1)},/strictly/)
refuse('lomb_scargle',{...irregular,times:times.map((t,i)=>i?t:times[1])},/strictly/)
refuse('lomb_scargle',{...irregular,values:times.map(()=>9)},/varying/)
refuse('lomb_scargle',{...irregular,times:series(75,i=>i),minFrequency:1,maxFrequency:2,steps:2},/identifiable/)
refuse('lomb_scargle',{...irregular,steps:4000,values:Array(1001).fill(1),times:series(1001,i=>i)},/Reduce/)
const grid=run('lomb_scargle',{...irregular,times:series(75,i=>i),minFrequency:.25,maxFrequency:.5,steps:2})
assert.deepEqual(grid.valid,[true,false])

// Low-level analytical identities of the periodic Hilbert transform and cepstrum.
for (const n of [32,61,128,157]) {
  const k=7
  const am=series(n,i=>3+.25*Math.cos(tau*i/n))
  const values=cos(n,k).map((x,i)=>x*am[i])
  const result=run('analytic',{values,sampleRate:n})
  same(result.envelope,am)
  same(result.quadrature,am.map((a,i)=>a*Math.sin(tau*i*k/n)))
  same(result.frequency,Array(n-1).fill(k))
  assert.ok(result.valid.every(Boolean))
  const echo=series(n,i=>i===0 ? 1 : i===3 ? .4 : 0)
  const cep=run('cepstrum',{values:echo,sampleRate:n})
  const logMag=series(n,k=>Math.log(Math.hypot(...dft(echo,k))))
  same(cep.cepstrum,cep.quefrency.map((_,i)=>dft(logMag,i)[0]/n))
  close(cep.quefrency[3],3/n)
  assert.equal(argmax(cep.cepstrum),3)
}
refuse('cepstrum',zeros,/nonzero/)
assert.ok(run('analytic',zeros).valid.every(v=>!v))
same(run('analytic',{values:edge.values,sampleRate:edge.sampleRate}).quadrature,Array(16).fill(0))
const cycles=run('pitch',{values:series(1024,i=>17+.3*Math.sin(tau*i/32)+Math.sin(tau*i*2/32)),
  sampleRate:1024,minFrequency:20,maxFrequency:120})
assert.ok(cycles.detected)
close(cycles.periodSamples,32)
close(cycles.frequency,32)
close(cycles.clarity,1)
assert.equal(run('pitch',zeros).detected,false)
assert.equal(run('pitch',{...zeros,values:series(32,i=>i)}).detected,false)
close(run('pitch',{values:cos(400,17.1),sampleRate:400}).frequency,17.1,.002)
refuse('pitch',{...zeros,minFrequency:1},/two cycles/)

// Regress off-bin tones jointly. The record has 11.23 periods of the fundamental.
const theta=series(317,i=>tau*11.23*i/317)
const trial={values:theta.map(t=>9+4*Math.cos(t+.7)+.4*Math.cos(2*t+.1)+.3*Math.cos(3*t-.2)),
  sampleRate:317,fundamental:11.23,count:3}
const harmonics=run('harmonics',trial)
same(harmonics.amplitudes,[4,.4,.3])
same(harmonics.phases,[.7,.1,-.2])
close(harmonics.offset,9)
close(harmonics.thd,.125)
close(harmonics.residualRms,0)
refuse('harmonics',{...trial,count:16},/Nyquist/)
refuse('harmonics',{...trial,fundamental:.5},/period/)
refuse('harmonics',{...trial,values:theta.map(t=>Math.cos(2*t))},/threshold/)

// Four turns at different speeds but identical shaft phase.
const lengths=[40,24,32,16], samplesPerTurn=8
const pulses=[0]
for (const n of lengths) pulses.push(pulses.at(-1)+n/128)
const rotor={values:[...lengths.flatMap(n=>cos(n,2)),1],sampleRate:128,pulseTimes:pulses,samplesPerTurn,window:'rectangular'}
const order=run('order_tracking',rotor)
same(order.rpm,lengths.map(n=>60*128/n))
same(order.synchronous,cos(8,2))
close(order.orders[argmax(order.density)],2)
close(sum(order.density)*order.binWidth,.5)
refuse('order_tracking',{...rotor,pulseTimes:[0,.2,.2]},/turn/)
refuse('order_tracking',{...rotor,pulseTimes:[0,1,2]},/interval/)
refuse('order_tracking',{...rotor,samplesPerTurn:4096,pulseTimes:[0,.1,.2,.3,.4,.5]},/Reduce/)

// Wavelet amplitudes and phases are local cosines. Each lower-frequency
// filter has longer support, and incomplete edge windows are masked exactly.
const tone={values:cos(1024,96,.23,1.25).map(x=>x+1e4),sampleRate:1024,
  frequencies:[48,96,192],cycles:6,hopSize:4}
const bank=run('wavelet',tone)
const middle=128
assert.equal(bank.times[middle],.5)
assert.ok(bank.amplitude[0][middle]<.001)
assert.ok(bank.amplitude[2][middle]<.02)
for (let k=0; k<3; k++) {
  const width=Math.ceil(4*6*1024/(tau*tone.frequencies[k]))
  assert.equal(bank.halfWidths[k],width)
  for (let j=0; j<256; j++) {
    const full=j*4>=width && j*4+width<1024
    assert.equal(bank.valid[k][j],full)
    if (!full) assert.equal(bank.amplitude[k][j],0)
    if (full && k===1) {
      close(bank.amplitude[k][j],1.25)
      close(Math.cos(bank.phase[k][j]),Math.cos(tau*96*j*4/1024+.23))
      close(Math.sin(bank.phase[k][j]),Math.sin(tau*96*j*4/1024+.23))
    }
  }
}
const burst=run('wavelet',{...tone,values:tone.values.map((x,i)=>i<512?0:x-1e4)})
close(burst.amplitude[1][64],0)
close(burst.amplitude[1][192],1.25)
refuse('wavelet',{...tone,frequencies:[48,48]},/Increase/)
refuse('wavelet',{...tone,frequencies:[512]},/45%/)
refuse('wavelet',{...tone,frequencies:[1]},/support/)
refuse('wavelet',{...tone,frequencies:series(32,i=>i+48),hopSize:1},/cells/)
refuse('wavelet',{...tone,frequencies:series(20,i=>i*.01+8),hopSize:1},/Reduce/)

// Worst supported FFT sizes, including an odd record with no Nyquist bin.
for (const n of [16381,16384]) {
  const long={values:cos(n,1111,.3,3),sampleRate:n,window:'rectangular'}
  const large=run('psd',long)
  close(large.power,4.5)
  assert.equal(argmax(large.density),1111)
  close(large.density[1111],4.5)
  const phase=run('analytic',{values:long.values,sampleRate:n})
  close(phase.frequency.at(-1),1111)
}
console.log(JSON.stringify({suite:'spectral',routes:routes.size,calls,refusals,comparisons}))
