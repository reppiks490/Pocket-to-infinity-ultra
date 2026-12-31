import json,sys,hashlib,io,wave
from pathlib import Path
from fractions import Fraction as F
from media_timing import analyze,Refusal
cases=[]
for id,rate,frames,channels,width,fps,known in [
 ('short-stereo',48000,480,2,2,'24',(0,'-1/100')),
 ('fractional-frame',48000,1001,1,2,'30000/1001',(1,'1001/80000')),
 ('half-frame-tie',48000,1000,2,2,'24',(0,'-1/48')),
 ('exact-frame',44100,1470,1,1,'30',(1,'0'))]:
 b=io.BytesIO()
 with wave.open(b,'wb') as w:
  w.setnchannels(channels);w.setsampwidth(width);w.setframerate(rate);w.writeframes(bytes([128 if width==1 else 0])*(frames*channels*width))
 raw=b.getvalue()
 with wave.open(io.BytesIO(raw),'rb') as w:
  n=w.getnframes();sr=w.getframerate();ch=w.getnchannels();sw=w.getsampwidth()
 duration=F(frames,rate);q=dict(rate=fps,unit='seconds',rounding='nearest_even',segments=[dict(id=id,start='0',end=str(duration))])
 r=analyze(q);s=r['segments'][0]
 # Fractional-frame second case: 1/(30000/1001) - 1001/48000 = 1001/80000 exactly.
 want=dict(duration=str(duration),sample_frames=frames,channels=channels,bytes_per_sample=width,end_frame=known[0],residual=known[1])
 actual=dict(duration=str(F(n,sr)),sample_frames=n,channels=ch,bytes_per_sample=sw,end_frame=s['end_frame'],residual=s['end_residual_seconds'])
 cases.append(dict(id=id,input=q,wave_sha256=hashlib.sha256(raw).hexdigest(),wave_bytes=len(raw),expected=want,actual=actual,pass_=want==actual))
try:analyze(dict(rate='48000',unit='frames',rounding='nearest_even',segments=[dict(id='audio-sample-rate-out-of-video-bound',start='0',end='480') ]));actual='accepted'
except Refusal as e:actual=str(e)
cases.append(dict(id='raw-audio-sample-rate-outside-target-contract',expected='rate',actual=actual,pass_=actual=='rate'))
assert cases[0]['actual']['duration']!='1/50' # counting stereo samples as frames doubles duration
print(json.dumps(dict(target_commit='59751186ece5a3084fb81cda3314be32c80d35bb',target_sha256=hashlib.sha256(Path('media_timing.py').read_bytes()).hexdigest(),python=sys.version,scope='silence only; target consumes separately derived duration not audio content, no playback',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
