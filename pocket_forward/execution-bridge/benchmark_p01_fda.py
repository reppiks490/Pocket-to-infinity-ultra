"""Metadata-only benchmark: raw upstream body held in private temporary file and deleted."""
import json,resource,sys,time,tempfile,subprocess
from pathlib import Path
from urllib.request import Request,build_opener
from pocket_executor import NoRedirect,digest
from pypi_stream import read_pypi_info
from universe_rest import PINS,url_for,project
ROUTE='openfda.drug_label_metadata';ARGS={'query':'openfda.generic_name:pembrolizumab','limit':5};FIELDS=PINS[ROUTE]['pick']
def run(mode,path):
 t=time.perf_counter()
 if mode=='full':
  with open(path,'rb') as f:d=json.load(f);records=[project(r,FIELDS) for r in d['results'][:5]]
  metrics={'bytes':Path(path).stat().st_size}
 else:
  with open(path,'rb') as f:rows,metrics=read_pypi_info(f,FIELDS,deadline=time.monotonic()+30,list_limit=5)
  records=[project(r,FIELDS) for r in rows]
 print(json.dumps({'mode':mode,'metrics':metrics,'records':len(records),'metadata_sha256':digest(records),'elapsed_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))
if len(sys.argv)==3:run(sys.argv[1],sys.argv[2])
else:
 with tempfile.TemporaryDirectory(prefix='p01-fda-metadata-') as d:
  p=Path(d)/'raw.json';req=Request(url_for(ROUTE,ARGS),headers={'Accept':'application/json','User-Agent':'Pocket-Public-Read/0.9'});n=0
  with build_opener(NoRedirect()).open(req,timeout=25) as r,p.open('wb') as f:
   while True:
    z=r.read(65536)
    if not z:break
    n+=len(z)
    if n>64*1024*1024:raise RuntimeError('transport bound')
    f.write(z)
  out=[json.loads(subprocess.check_output([sys.executable,__file__,mode,str(p)])) for mode in ('full','stream')]
  assert out[0]['metadata_sha256']==out[1]['metadata_sha256']
  for r in out:print(json.dumps(r))
