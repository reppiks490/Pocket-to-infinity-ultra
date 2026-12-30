import json,statistics,time
import pypi_stream_baseline as baseline,pypi_stream as candidate
from test_p01j import project,cases
for n in [1,2,3,5,17,257,65536]:
 for raw in cases()[0]+cases()[1]:
  out=[]
  for impl in [baseline,candidate]:
   try:out.append(('ok',project(impl,raw,n)))
   except impl.ProjectionError as e:out.append(('refused',str(e)))
  assert out[0]==out[1],(n,raw[:40],out)
payload=b'{"info":{"name":"p","description":"'+b'x'*8000000+b'","version":"1"}}';times={'baseline':[],'candidate':[]};expected=None
for i in range(5):
 for name,impl in ([('baseline',baseline),('candidate',candidate)] if i%2==0 else [('candidate',candidate),('baseline',baseline)]):
  start=time.perf_counter();r=project(impl,payload,65536);times[name].append((time.perf_counter()-start)*1000)
  if expected is None:expected=r
  assert r==expected
print(json.dumps({'bytes':len(payload),'result':expected,'case_comparisons':77,'times_ms':times,'median_ms':{k:statistics.median(v) for k,v in times.items()}},indent=2))
