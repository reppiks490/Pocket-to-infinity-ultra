import json,hashlib,pathlib,time,urllib.request,resource,sys
from pypi_stream import read_pypi_info
from pocket_executor import digest
f=pathlib.Path('../p01c-index-numpy.json')
if not f.exists():
 req=urllib.request.Request('https://pypi.org/simple/numpy/',headers={'Accept':'application/vnd.pypi.simple.v1+json','User-Agent':'Pocket-Public-Read/0.9'})
 with urllib.request.urlopen(req,timeout=25) as r, f.open('wb') as dst:
  n=0
  while True:
   z=r.read(65536)
   if not z:break
   n+=len(z)
   if n>64*1024*1024:raise RuntimeError('bound')
   dst.write(z)
mode=sys.argv[1]
keys=['name','versions','meta']
t=time.perf_counter()
if mode=='full':
 d=json.loads(f.read_bytes());out={k:d[k] for k in keys};m={'bytes':f.stat().st_size}
else:
 with f.open('rb') as src:out,m=read_pypi_info(src,keys,deadline=time.monotonic()+30,top_level=True)
r={'mode':mode,'metrics':m,'version_count':len(out['versions']),'metadata_sha256':digest(out),'elapsed_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
print(json.dumps(r))
