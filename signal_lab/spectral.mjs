// Pocket Signal Lab • offline, real-valued sensor measurements. See SPECTRAL.md.
const TAU = Math.PI * 2
const limit = 16384
const nBins = n => 1 + Math.floor(n / 2)
const sequence = (n, f) => Array.from({length:n}, (_, i) => f(i))
const total = a => a.reduce((s,x) => s+x, 0)
const dot = (a,b) => a.reduce((s,x,i) => s+x*b[i], 0)
const squared = a => dot(a,a)
const mean = a => a[0] + a.reduce((s,x) => s+(x-a[0]), 0)/a.length
const clamp = x => Math.max(0,Math.min(1,x))
const zeros = n => new Float64Array(n)
const powerOfTwo = n => 2 ** Math.ceil(Math.log2(n))
function check(ok,message) {
  if (!ok) throw new Error(message)
}

// Iterative, decimation-in-time transform with bit-reverse permutation.
// Inverse scaling is 1/N. Inputs are scratch buffers, never caller arrays.
function radix(re,im,inverse=false) {
  const n = re.length
  for (let i=1,j=0; i<n; i++) {
    let bit = n >> 1
    while (j & bit) {
      j ^= bit
      bit >>= 1
    }
    j ^= bit
    if (i<j) {
      const r=re[i], s=im[i]
      re[i]=re[j]; im[i]=im[j]; re[j]=r; im[j]=s
    }
  }
  for (let span=2; span<=n; span*=2) {
    const half=span/2, step=(inverse ? TAU : -TAU)/span
    for (let k=0; k<half; k++) {
      const c=Math.cos(step*k), s=Math.sin(step*k)
      for (let i=k; i<n; i+=span) {
        const j=i+half, a= c*re[j]-s*im[j], b=s*re[j]+c*im[j]
        re[j]=re[i]-a; im[j]=im[i]-b
        re[i]+=a; im[i]+=b
      }
    }
  }
  if (inverse) for (let i=0; i<n; i++) {
    re[i]/=n; im[i]/=n
  }
}

// Bluestein's identity converts an exact N-point DFT to a padded convolution.
// Reuse the chirp and its spectrum for all frames of the same analysis.
function transform(n) {
  if ((n & (n-1)) === 0) return radix
  const m=powerOfTwo(2*n-1)
  const c=zeros(n), s=zeros(n), kr=zeros(m), ki=zeros(m)
  for (let i=0; i<n; i++) {
    const a=Math.PI*((i*i)%(2*n))/n
    kr[i]=c[i]=Math.cos(a)
    ki[i]=s[i]=Math.sin(a)
    if (i) { kr[m-i]=c[i]; ki[m-i]=s[i] }
  }
  radix(kr,ki)
  return (re,im,inverse=false) => {
    const r=zeros(m), t=zeros(m), sign=inverse ? -1 : 1
    for (let i=0; i<n; i++) {
      r[i]=re[i]*c[i]+sign*im[i]*s[i]
      t[i]=sign*im[i]*c[i]-re[i]*s[i]
    }
    radix(r,t)
    for (let i=0; i<m; i++) {
      const x=r[i]*kr[i]-t[i]*ki[i]
      t[i]=r[i]*ki[i]+t[i]*kr[i]
      r[i]=x
    }
    radix(r,t,true)
    const scale=inverse ? 1/n : 1
    for (let i=0; i<n; i++) {
      re[i]=scale*(r[i]*c[i]+t[i]*s[i])
      im[i]=sign*scale*(t[i]*c[i]-r[i]*s[i])
    }
  }
}

function analyzer(n,{sampleRate,window='hann',detrend=true}) {
  const fft=transform(n), bins=nBins(n), binWidth=sampleRate/n
  const w=sequence(n,i => {
    const angle=TAU*i/n
    switch (window) {
      case 'hann': return .5-.5*Math.cos(angle)
      case 'hamming': return .54-.46*Math.cos(angle)
      case 'blackman': return .42-.5*Math.cos(angle)+.08*Math.cos(2*angle)
      case 'rectangular': return 1
      default: throw new Error('Unknown window')
    }
  })
  const norm=1/(sampleRate*squared(w))
  const factors=sequence(bins,i => (i===0 || i*2===n) ? norm : 2*norm)
  const frequencies=sequence(bins,i=>i*binWidth)
  function frame(values) {
    const offset=detrend ? mean(values) : 0
    const re=Float64Array.from(values,(x,i)=>(x-offset)*w[i]), im=zeros(n)
    fft(re,im)
    return {re,im}
  }
  function density({re,im}) {
    return factors.map((factor,i)=>factor*(re[i]**2+im[i]**2))
  }
  return {frame,density,frequencies,binWidth,bins}
}

function psd(a) {
  const h=analyzer(a.values.length,a)
  const density=h.density(h.frame(a.values))
  return {frequencies:h.frequencies,density,binWidth:h.binWidth,power:total(density)*h.binWidth}
}

function framing(a,paired=false) {
  const n=a.values.length
  const frameSize=a.frameSize ?? Math.min(256,paired ? Math.floor(n/2) : n)
  const hopSize=a.hopSize ?? Math.floor(frameSize/2)
  check(frameSize>=8 && frameSize<=n,'Use a frame of 8 samples or more that fits the record')
  check(hopSize>=1 && hopSize<=frameSize,'Hop must be between one sample and the frame size')
  const frames=1+Math.floor((n-frameSize)/hopSize)
  check(frames*nBins(frameSize)<=60000,'Too many time-frequency cells. Use a larger hop')
  if (paired) {
    check(a.reference.length===n,'Provide equal length signals')
    check(frames>=2,'Coherence needs at least two complete frames')
  }
  const h=analyzer(frameSize,a)
  const get=(x,i)=>h.frame(x.slice(i*hopSize,i*hopSize+frameSize))
  const info={frequencies:h.frequencies,binWidth:h.binWidth,frameSize,hopSize}
  return {h,frames,get,info}
}

function spectrogram(a) {
  const {h,frames,get,info}=framing(a)
  const times=sequence(frames,i=>(i*info.hopSize+(info.frameSize-1)/2)/a.sampleRate)
  const density=sequence(frames,i=>h.density(get(a.values,i)))
  return {...info,times,density}
}

function welch(a) {
  const {h,frames,get,info}=framing(a)
  const density=Array(h.bins).fill(0)
  for (let i=0; i<frames; i++) {
    h.density(get(a.values,i)).forEach((x,j)=>density[j]+=x/frames)
  }
  return {...info,frames,density,power:total(density)*h.binWidth}
}

// S_yx = Y conj(X). Reference X is the input and Y is the response.
function coherence(a) {
  const {h,frames,get,info}=framing(a,true)
  const xx=zeros(h.bins), yy=zeros(h.bins), re=zeros(h.bins), im=zeros(h.bins)
  for (let i=0; i<frames; i++) {
    const x=get(a.reference,i), y=get(a.values,i)
    for (let k=0; k<h.bins; k++) {
      xx[k]+=x.re[k]**2+x.im[k]**2
      yy[k]+=y.re[k]**2+y.im[k]**2
      re[k]+=y.re[k]*x.re[k]+y.im[k]*x.im[k]
      im[k]+=y.im[k]*x.re[k]-y.re[k]*x.im[k]
    }
  }
  const floorX=Math.max(...xx)*1e-24, floorY=Math.max(...yy)*1e-24
  const valid=sequence(h.bins,i=>xx[i]>floorX && yy[i]>floorY)
  const coherence=[],phase=[],gain=[]
  for (let i=0; i<h.bins; i++) {
    const cross=Math.hypot(re[i],im[i])
    coherence.push(valid[i] ? clamp((cross/Math.sqrt(xx[i])/Math.sqrt(yy[i]))**2) : 0)
    gain.push(valid[i] ? cross/xx[i] : 0)
    phase.push(valid[i] ? Math.atan2(im[i],re[i]) : 0)
  }
  return {...info,frames,valid,coherence,phase,gain}
}

function bands(a) {
  const {frequencies,density,power,binWidth}=psd(a)
  const powers=a.bands.map(([low,high])=>{
    check(low<high && high<=a.sampleRate/2,'Each band must increase and stay within Nyquist')
    // Clip the edge cells to the physical domain. Each still owns a full bin of power.
    let acc=0
    for (let i=0; i<density.length; i++) {
      const left=Math.max(0,frequencies[i]-binWidth/2)
      const right=Math.min(a.sampleRate/2,frequencies[i]+binWidth/2)
      const overlap=Math.max(0,Math.min(high,right)-Math.max(low,left))
      acc+=density[i]*binWidth*overlap/(right-left)
    }
    return acc
  })
  return {power,powers,fractions:powers.map(p=>power>0 ? clamp(p/power) : 0)}
}

function features(a) {
  const {frequencies:f,density:d,power}=psd(a)
  const sum=total(d)
  check(sum>0,'Spectral descriptors need nonzero power')
  const p=d.map(x=>x/sum), centroid=dot(p,f)
  const bandwidth=Math.sqrt(total(p.map((x,i)=>x*(f[i]-centroid)**2)))
  let cumulative=0, rolloff=f.at(-1)
  for (let i=0; i<p.length; i++) {
    cumulative+=p[i]
    if (cumulative>=(a.fraction ?? .85)) { rolloff=f[i]; break }
  }
  const entropy=-total(p.map(x=>x>0 ? x*Math.log(x) : 0))/Math.log(p.length)
  const flatness=Math.exp(total(p.map(x=>Math.log(x*p.length)))/p.length)
  return {power,centroid,bandwidth,rolloff,entropy:clamp(entropy),flatness:clamp(flatness)}
}

function peakOffset(l,c,r) {
  const curvature=l-2*c+r
  return curvature ? Math.max(-.5,Math.min(.5,.5*(l-r)/curvature)) : 0
}
function peaks(a) {
  const {density:d,binWidth}=psd(a), candidates=[]
  const threshold=Math.max(...d)*(a.relativeFloor ?? .001)
  for (let k=1; k<d.length; k++) {
    if (d[k]<threshold || d[k]<=d[k-1] || d[k]<(d[k+1] ?? 0)) continue
    const offset=d[k-1]>0 && d[k+1]>0 ?
      peakOffset(Math.log(d[k-1]),Math.log(d[k]),Math.log(d[k+1])) : 0
    candidates.push({frequency:(k+offset)*binWidth,density:d[k],bin:k})
  }
  candidates.sort((a,b)=>b.density-a.density)
  const selected=[]
  for (const p of candidates) {
    if (selected.every(q=>Math.abs(p.frequency-q.frequency)>=(a.separation ?? 0))) selected.push(p)
    if (selected.length===(a.count ?? 5)) break
  }
  return {binWidth,peaks:selected}
}

// Fit a floating offset plus a cosine and a sine at every trial frequency.
// Center both columns before solving the two-by-two normal equations.
function lomb({values,times,minFrequency,maxFrequency,steps=256}) {
  const n=values.length
  check(times.length===n && times.every((x,i)=>!i || x>times[i-1]),'Supply one strictly increasing time per observation')
  check(minFrequency<maxFrequency,'Use an increasing frequency range')
  check(steps*n<=4000000,'Reduce trial frequencies or observations')
  const t=times.map(x=>x-times[0])
  check(t[n-1]*maxFrequency<=1e8,'Frequency and span exceed the phase precision limit')
  const base=mean(values), y=values.map(x=>x-base), variance=squared(y)
  check(variance>0,'Uneven-period search needs varying observations')
  const frequencies=sequence(steps,i=>minFrequency+i/(steps-1)*(maxFrequency-minFrequency))
  check(frequencies.every((x,i)=>!i || x>frequencies[i-1]),'Trial frequencies are indistinguishable')
  const power=[], valid=[]
  let best=-1, model
  for (const frequency of frequencies) {
    let cc=0, ss=0, cs=0, yc=0, ys=0, C=0, S=0
    for (let i=0; i<n; i++) {
      const angle=TAU*frequency*t[i], c=Math.cos(angle), s=Math.sin(angle)
      C+=c; S+=s; cc+=c*c; ss+=s*s; cs+=c*s; yc+=y[i]*c; ys+=y[i]*s
    }
    cc-=C*C/n; ss-=S*S/n; cs-=C*S/n
    const det=cc*ss-cs*cs
    if (det<=1e-12*n*n) {
      power.push(0); valid.push(false)
      continue
    }
    const a=(yc*ss-ys*cs)/det, b=(ys*cc-yc*cs)/det
    const score=clamp((a*yc+b*ys)/variance)
    valid.push(true); power.push(score)
    if (score>best) {
      best=score
      model={frequency,amplitude:Math.hypot(a,b),phase:Math.atan2(-b,a),offset:base-(C*a+S*b)/n}
    }
  }
  check(model,'No identifiable frequency. Broaden the range or vary sample times')
  return {frequencies,power,valid,bestPower:best,...model}
}

// Linear, non-circular autocorrelation via a zero-padded power spectrum.
// Compare shifted samples using mean squared difference per overlapping pair,
// then divide by its running average to reject the trivial near-zero minimum.
function pitch({values,sampleRate,minFrequency,maxFrequency,threshold=.15}) {
  const n=values.length, maxLag=Math.floor(n/2)
  const low=minFrequency ?? sampleRate/maxLag, high=maxFrequency ?? sampleRate/2
  check(low<high && high<=sampleRate/2 && low>=sampleRate/maxLag,'Select a range with at least two cycles and at most Nyquist')
  const m=powerOfTwo(2*n), r=zeros(m), s=zeros(m), energy=zeros(n+1)
  const base=mean(values)
  for (let i=0; i<n; i++) {
    r[i]=values[i]-base
    energy[i+1]=energy[i]+r[i]**2
  }
  const missing={detected:false,frequency:0,periodSamples:0,clarity:0}
  if (!energy[n]) return missing
  radix(r,s)
  for (let i=0; i<m; i++) { r[i]=r[i]**2+s[i]**2; s[i]=0 }
  radix(r,s,true)
  const curve=[1]
  let acc=0
  for (let k=1; k<=maxLag+1; k++) {
    const d=Math.max(0,energy[n-k]+energy[n]-energy[k]-2*r[k])/(n-k)
    acc+=d
    curve[k]=acc ? d*k/acc : 1
  }
  for (let k=Math.max(2,Math.floor(sampleRate/high)); k<=Math.min(maxLag,Math.ceil(sampleRate/low)); k++) {
    if (curve[k]>threshold || curve[k]>curve[k-1] || curve[k]>=curve[k+1]) continue
    const delta=curve[k]<1e-12 ? 0 : peakOffset(curve[k-1],curve[k],curve[k+1])
    const periodSamples=k+delta, frequency=sampleRate/periodSamples
    if (frequency>=low && frequency<=high) return {detected:true,periodSamples,frequency,clarity:1-curve[k]}
  }
  return missing
}

function cepstrum({values,sampleRate}) {
  const n=values.length, fft=transform(n)
  const re=Float64Array.from(values), im=zeros(n)
  fft(re,im)
  const mag=sequence(n,i=>Math.hypot(re[i],im[i])), peak=Math.max(...mag)
  check(peak>0,'Log magnitude needs a nonzero signal')
  const floor=Math.max(Number.MIN_VALUE,peak*1e-12)
  for (let i=0; i<n; i++) {
    re[i]=Math.log(Math.max(floor,mag[i]))
    im[i]=0
  }
  fft(re,im,true)
  return {quefrency:sequence(nBins(n),i=>i/sampleRate),cepstrum:Array.from(re.slice(0,nBins(n))),floor}
}

// Keep DC and even-length Nyquist unchanged. Positive frequencies double,
// negative frequencies vanish, so the real component recovers the input.
function analytic({values,sampleRate}) {
  const n=values.length, fft=transform(n)
  const re=Float64Array.from(values), im=zeros(n)
  fft(re,im)
  for (let k=1; k<n; k++) {
    const scale=2*k<n ? 2 : 2*k===n ? 1 : 0
    re[k]*=scale; im[k]*=scale
  }
  fft(re,im,true)
  const envelope=sequence(n,i=>Math.hypot(re[i],im[i])), floor=Math.max(...envelope)*1e-12
  const valid=envelope.map(x=>x>floor)
  const phase=sequence(n,i=>valid[i] ? Math.atan2(im[i],re[i]) : 0)
  const frequency=sequence(n-1,i=>{
    if (!valid[i] || !valid[i+1]) return 0
    const d=phase[i+1]-phase[i]
    return Math.atan2(Math.sin(d),Math.cos(d))*sampleRate/TAU
  })
  return {quadrature:Array.from(im),envelope,phase,valid,frequency}
}

// Fit harmonics jointly even when the record contains fractional cycles.
// Reorthogonalized modified Gram-Schmidt avoids squaring the condition number.
function harmonics({values,sampleRate,fundamental,count=3}) {
  const n=values.length
  check(2*count+1<n && fundamental*count<sampleRate/2,'Use fewer harmonics below Nyquist with a longer record')
  check(fundamental*n>=sampleRate,'Record at least one complete fundamental period')
  const p=2*count+1, q=[], R=sequence(p,()=>zeros(p)), coeff=zeros(p)
  const base=mean(values), y=values.map(x=>x-base)
  const scale=TAU*fundamental/sampleRate
  for (let j=0; j<p; j++) {
    const v=zeros(n), k=Math.ceil(j/2)
    for (let i=0; i<n; i++) v[i]=j%2 ? Math.cos(i*k*scale) : j ? Math.sin(i*k*scale) : 1
    for (let pass=0; pass<2; pass++) for (let l=0; l<j; l++) {
      const u=q[l], d=dot(u,v)
      R[l][j]+=d
      for (let i=0; i<n; i++) v[i]-=d*u[i]
    }
    const norm=Math.sqrt(squared(v))
    check(norm>1e-7*Math.sqrt(n),'Harmonic basis is ill conditioned')
    R[j][j]=norm
    for (let i=0; i<n; i++) v[i]/=norm
    q.push(v)
    coeff[j]=dot(v,y)
  }
  const residual=y.slice()
  for (let j=0; j<p; j++) for (let i=0; i<n; i++) residual[i]-=coeff[j]*q[j][i]
  for (let j=p-1; j>=0; j--) {
    for (let l=j+1; l<p; l++) coeff[j]-=R[j][l]*coeff[l]
    coeff[j]/=R[j][j]
  }
  const amplitudes=sequence(count,i=>Math.hypot(coeff[2*i+1],coeff[2*i+2]))
  const floor=Math.sqrt(squared(y)/n)*1e-10
  check(amplitudes[0]>floor,'Fundamental below the numerical threshold')
  const phases=amplitudes.map((a,i)=>a>floor ? Math.atan2(-coeff[2*i+2],coeff[2*i+1]) : 0)
  return {amplitudes,phases,offset:base+coeff[0],thd:Math.hypot(...amplitudes.slice(1))/amplitudes[0],
    residualRms:Math.sqrt(squared(residual)/n)}
}

// One tachometer pulse per turn. Linearly interpolate in time to get an
// equally spaced angular series before folding and measuring the spectrum.
function orders({values,sampleRate,pulseTimes,samplesPerTurn=32,window,detrend}) {
  const turns=pulseTimes.length-1, n=turns*samplesPerTurn
  check(n<=limit,'Reduce samples per turn or the number of turns')
  check(pulseTimes[turns]<=(values.length-1)/sampleRate,'Keep pulses inside the sampled interval')
  const rpm=[], angular=[], synchronous=Array(samplesPerTurn).fill(0)
  for (let k=0; k<turns; k++) {
    const dt=pulseTimes[k+1]-pulseTimes[k]
    check(dt*sampleRate>=2-1e-9,'Each turn must span at least two sample intervals')
    rpm.push(60/dt)
    for (let j=0; j<samplesPerTurn; j++) {
      const t=sampleRate*(pulseTimes[k]+dt*j/samplesPerTurn)
      const i=Math.min(values.length-2,Math.floor(t))
      const x=values[i]+(t-i)*(values[i+1]-values[i])
      angular.push(x)
      synchronous[j]+=x/turns
    }
  }
  const {frequencies,density,binWidth}=psd({values:angular,sampleRate:samplesPerTurn,window,detrend})
  return {rpm,synchronous,orders:frequencies,density,binWidth}
}

// Constant-Q Morlet analysis. Each sampled Gaussian atom has a vanishing
// discrete DC term. Normalize in-phase and quadrature gains separately so a
// real sinusoid at the center frequency reports its physical peak amplitude.
function wavelet({values,sampleRate,frequencies,cycles=6,hopSize}) {
  const n=values.length
  const hop=hopSize ?? Math.ceil(n*frequencies.length/30000)
  const count=Math.ceil(n/hop)
  check(hop<=n && count*frequencies.length<=30000,'Use a hop that fits the record and at most 30000 wavelet cells')
  let cost=0
  const atoms=frequencies.map((f,k)=>{
    check((!k || f>frequencies[k-1]) && f<=.45*sampleRate,'Increase trial frequencies up to 45% of the sample rate')
    const omega=TAU*f/sampleRate, sigma=cycles/omega, radius=Math.ceil(4*sigma)
    check(Math.ceil(radius/hop)*hop+radius<n,'No full wavelet support. Use a longer record, smaller hop or higher frequency')
    cost+=count*(2*radius+1)
    return {omega,sigma,radius}
  })
  check(cost<=8000000,'Reduce the number of frequencies or increase the wavelet hop')
  const times=sequence(count,i=>i*hop/sampleRate)
  const amplitude=[], phase=[], valid=[]
  for (const {omega,sigma,radius} of atoms) {
    const width=2*radius+1
    const w=sequence(width,j=>Math.exp(-.5*((j-radius)/sigma)**2))
    const c=sequence(width,j=>Math.cos(omega*(j-radius)))
    const s=sequence(width,j=>Math.sin(omega*(j-radius)))
    const offset=dot(w,c)/total(w)
    const real=w.map((v,j)=>v*(c[j]-offset)), imag=w.map((v,j)=>v*s[j])
    const realGain=dot(real,c), imagGain=dot(imag,s)
    const a=[], p=[], mask=[]
    for (let i=0; i<n; i+=hop) {
      const full=i>=radius && i+radius<n
      mask.push(full)
      if (!full) { a.push(0); p.push(0); continue }
      let x=0, y=0
      for (let j=0; j<width; j++) {
        const value=values[i+j-radius]-values[i]
        x+=real[j]*value; y-=imag[j]*value
      }
      x/=realGain; y/=imagGain
      a.push(Math.hypot(x,y))
      p.push(x===0 && y===0 ? 0 : Math.atan2(y,x))
    }
    amplitude.push(a); phase.push(p); valid.push(mask)
  }
  return {frequencies:frequencies.slice(),times,hopSize:hop,
    halfWidths:atoms.map(x=>x.radius),amplitude,phase,valid}
}

const real={type:'number'}, flag={type:'boolean'}
const num=(minimum,maximum)=>({type:'number',minimum,maximum})
const int=(minimum,maximum)=>({type:'integer',minimum,maximum})
const arr=(items,minItems=1,maxItems=limit)=>({type:'array',items,minItems,maxItems})
const obj=(properties,optional=[])=>({type:'object',properties,
  required:Object.keys(properties).filter(k=>!optional.includes(k)),additionalProperties:false})
const unit=num(0,1), rate=num(1e-9,1e12), hz=num(0,1e12)
const size=int(1,limit), frame=int(8,limit), values=arr(num(-1e12,1e12),8)
const uniform={values,sampleRate:rate}
const taper={window:{type:'string',enum:['hann','rectangular','hamming','blackman']},detrend:flag}
const segments={...taper,frameSize:frame,hopSize:size}
const sampled=(extra={},options=taper)=>obj({...uniform,...extra,...options},Object.keys(options))
const bins=arr(real,5,nBins(limit)), flags=arr(flag,5,nBins(limit))
const axis={frequencies:bins,binWidth:real}, spectrum={...axis,density:bins,power:real}
const shape={frameSize:frame,hopSize:size}
const example={values:[1,0,-1,0,1,0,-1,0,1,0,-1,0,1,0,-1,0],sampleRate:16}
const stack={...example,frameSize:8,hopSize:4}
const tool=(name,title,description,input,output,example,run)=>({
  id:'spectrum.'+name,title,description,input,output:obj(output),example,run
})

export const spectral=[
  tool('psd','Measure power spectral density',
    'One-sided periodogram in squared units per Hz. Exact record length. Default periodic Hann with mean removal.',
    sampled(),spectrum,example,psd),
  tool('welch','Average power spectra over time',
    'Welch estimate from complete windows with independent mean removal. Defaults to 256 samples or less and half-frame hops.',
    sampled({},segments),{...spectrum,...shape,frames:size},stack,welch),
  tool('spectrogram','Locate changing frequencies in time',
    'Time-frequency density by window. Row times are sample midpoints in seconds. Up to 60000 cells.',
    sampled({},segments),{...axis,...shape,times:arr(real),density:arr(bins)},
    {...stack,values:[1,0,-1,0,1,0,-1,0,1,-1,1,-1,1,-1,1,-1]},spectrogram),
  tool('coherence','Compare synchronized input and response',
    'Welch magnitude-squared coherence, transfer gain and response phase in radians relative to reference. At least two complete frames.',
    sampled({reference:values},segments),{...axis,...shape,frames:size,valid:flags,coherence:bins,phase:bins,gain:bins},
    {...stack,reference:example.values,values:example.values.map(x=>-2*x)},coherence),
  tool('bands','Integrate power in frequency bands',
    'Provide [low, high] Hz pairs up to Nyquist. Fractional bin overlaps include DC and Nyquist energy.',
    sampled({bands:arr(arr(hz,2,2),1,128)}),{power:real,powers:arr(real,1,128),fractions:arr(unit,1,128)},
    {...example,bands:[[0,2],[2,6],[6,8]]},bands),
  tool('features','Describe spectral shape',
    'Power-weighted centroid, bandwidth, rolloff frequency at fraction (default 0.85), normalized entropy and flatness.',
    sampled({},{...taper,fraction:num(.001,1)}),{power:real,centroid:real,bandwidth:real,rolloff:real,entropy:unit,flatness:unit},
    example,features),
  tool('peaks','Find dominant frequencies',
    'Rank local maxima above a relative power density floor. Excludes DC. Optional minimum separation in Hz. Frequencies use local log interpolation.',
    sampled({},{...taper,count:int(1,64),separation:hz,relativeFloor:unit}),
    {binWidth:real,peaks:arr(obj({frequency:real,density:real,bin:size}),0,64)},example,peaks),
  tool('lomb_scargle','Search periods in irregular observations',
    'Floating-mean Lomb–Scargle. Increasing times in seconds. Power gives the variance explained at each evenly spaced trial frequency in Hz.',
    obj({values,times:arr(num(-1e12,1e12),8),minFrequency:rate,maxFrequency:rate,steps:int(2,4096)},['steps']),
    {frequencies:arr(real,2,4096),power:arr(unit,2,4096),valid:arr(flag,2,4096),bestPower:unit,frequency:real,amplitude:real,phase:real,offset:real},
    {values:[1,0,-1,0,1,-1,0,1],times:[0,.25,.5,.75,1,1.5,1.75,2],minFrequency:.5,maxFrequency:1.5,steps:21},lomb),
  tool('pitch','Estimate a repeating cycle',
    'First reliable minimum of normalized lag difference. Needs two cycles. A missing period has detected false. Threshold defaults to 0.15.',
    sampled({},{minFrequency:rate,maxFrequency:rate,threshold:num(.001,.99)}),
    {detected:flag,frequency:real,periodSamples:real,clarity:unit},example,pitch),
  tool('cepstrum','Detect echoes with the real cepstrum',
    'Inverse transform of natural log magnitude. Nonnegative quefrencies in seconds with a relative amplitude floor of 1e-12.',
    obj(uniform),{quefrency:bins,cepstrum:bins,floor:real},
    {values:[1,0,0,.4,0,0,0,0,0,0,0,0,0,0,0,0],sampleRate:16},cepstrum),
  tool('analytic','Extract envelope and instantaneous frequency',
    'Periodic Hilbert quadrature, amplitude, wrapped phase in radians and adjacent phase differences in Hz. Use on narrow-band signals.',
    obj(uniform),{quadrature:arr(real,8),envelope:arr(real,8),phase:arr(real,8),valid:arr(flag,8),frequency:arr(real,7,limit-1)},
    example,analytic),
  tool('harmonics','Fit harmonics and measure distortion',
    'Joint least-squares fit with DC offset. Provide fundamental Hz and harmonic count including the fundamental. THD is an amplitude ratio.',
    sampled({fundamental:rate},{count:int(2,16)}),
    {amplitudes:arr(real,2,16),phases:arr(real,2,16),offset:real,thd:real,residualRms:real},
    {...example,sampleRate:32,fundamental:4,count:2,values:[1.25,1,-.25,-1,-.75,-1,-.25,1,1.25,1,-.25,-1,-.75,-1,-.25,1]},harmonics),
  tool('wavelet','Localize transient oscillations',
    'Morlet analysis with variable-width Gaussian windows. Rows are trial frequencies in Hz. Columns are times in seconds. Validity requires full support.',
    sampled({frequencies:arr(rate,1,64)},{cycles:num(4,12),hopSize:size}),
    {frequencies:arr(rate,1,64),times:arr(real),hopSize:size,halfWidths:arr(size,1,64),
      amplitude:arr(arr(real),1,64),phase:arr(arr(real),1,64),valid:arr(arr(flag),1,64)},
    {values:[...example.values,...example.values],sampleRate:32,frequencies:[8,12],cycles:4,hopSize:2},wavelet),
  tool('order_tracking','Track vibrations through speed changes',
    'Give one tachometer pulse per turn in seconds. Angular interpolation yields shaft-synchronous averages, RPM and power density by rotational order.',
    sampled({pulseTimes:arr(hz,3,2049)},{...taper,samplesPerTurn:int(8,4096)}),
    {rpm:arr(real,2,2048),synchronous:arr(real,8,4096),orders:bins,density:bins,binWidth:real},
    {values:[1,0,-1,0,1,0,-1,0,1,0,-1,0,1,0,-1,0,1],sampleRate:16,pulseTimes:[0,.5,1],samplesPerTurn:8},orders)
]
