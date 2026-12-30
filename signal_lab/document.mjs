// Handoff to the existing Pocket html.report_create input contract. No original
// filenames, headings or unselected table cells are transferred to this document.
export function reportDocument({result,receipt}){
 const {levels,clock,psd,peaks,indices,interpolated,steps}=result
 const f=n=>String(Number(n.toPrecision(8)))
 const repaired=steps.some(s=>s.id==='signal.hampel')
 const measurementRows=[
  ['Samples',String(levels.samples)],['Sample rate (Hz)',f(clock.sampleRate)],
  ['Span (seconds)',f(clock.span)],['Mean',f(levels.mean)],
  ['Root mean square',f(levels.rms)],['AC root mean square',f(levels.acRms)],
  ['Minimum',f(levels.min)],['Maximum',f(levels.max)],['Peak to peak',f(levels.peakToPeak)],
  ['Crest factor',levels.crestDefined?f(levels.crestFactor):'Undefined for zero RMS']
 ]
 const sections=[
  {heading:'Recording quality',
   paragraphs:[interpolated?'Irregular sample times were linearly interpolated to the mean rate. The results describe the interpolated recording.':
    'Sample intervals were within 0.1% of the mean interval.'],
   bullets:['Maximum relative timing deviation of the source was '+f(100*clock.maxRelativeJitter)+'%.',
    'The original clock had '+clock.gapAfter.length+' gaps above 1.5 times its median interval.',
    repaired?'A radius-four Hampel filter replaced '+indices.length+' values at a threshold of five scaled median deviations. Check the original trace before interpreting events.':'Spike repair was off.']},
  {heading:'Signal levels',paragraphs:['Amplitudes use the source measurement unit.'],bullets:[],
   table:{caption:'Analyzed channel',headers:['Measurement','Value'],rows:measurementRows}},
  {heading:'Dominant frequencies',
   paragraphs:[peaks.length?'The highest detected nonzero peak was near '+f(peaks[0].frequency)+' Hz.':'No nonzero spectral peaks were detected.',
    'Mean removed, periodic Hann window, '+f(psd.binWidth)+' Hz per bin. Interpolated frequencies are estimates. Density is measured at the peak bin in squared input units per Hz.'],bullets:[],
   ...(peaks.length?{table:{caption:'Up to six spectral peaks',headers:['Hz','Density','Bin'],
    rows:peaks.map(p=>[f(p.frequency),f(p.density),String(p.bin)])}}:{})},
  {heading:'Reproducibility',paragraphs:['Retain the original CSV, import settings and report JSON for replay. A digest checks content. It cannot establish origin.'],
   bullets:['Analysis version '+receipt.version,'Input SHA-256 '+receipt.inputHash,'Result SHA-256 '+receipt.outputHash,
    'Operations in order · '+steps.map(s=>s.id).join(' → ')]}
 ]
 if(result.pair){
  const {referenceColumn,delay,maxLag,replaced,coherence}=result.pair
  const bin=peaks.length?Math.round(peaks[0].frequency/coherence.binWidth):-1
  const bullets=['The reference had '+replaced.length+' repaired readings.']
  if(coherence.valid[bin]){
   bullets.push('At the nearest valid analysis bin of '+f(coherence.frequencies[bin])+' Hz, magnitude-squared coherence was '+
    f(coherence.coherence[bin])+', gain was '+f(coherence.gain[bin])+' and phase was '+f(coherence.phase[bin])+' radians.')
  }
  sections.splice(-1,0,{heading:'Comparison with column '+(referenceColumn+1),bullets,
   paragraphs:[delay?'The best correlation was '+f(delay.correlation)+' at a lag of '+delay.lag+' samples ('+f(delay.seconds)+
    ' seconds). Positive lag means the signal trails the reference.':'Lag is undefined for a constant channel.',
    'The search covered ±'+maxLag+' samples. Repeating patterns can have multiple plausible lags. Coherence alone cannot establish cause.']})
 }
 return {title:'Pocket to Infinity · Signal report',
  subtitle:levels.samples+' samples at '+f(clock.sampleRate)+' Hz over '+f(clock.span)+' seconds',sections}
}
