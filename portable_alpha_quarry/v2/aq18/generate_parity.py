"""Generate fixture outputs from exact reviewed pinned candidate Python file."""
import hashlib,itertools,json,pathlib,random,subprocess,sys
SRC="1ee9f3e7a3233642100efcd1eed388a5708b4885529ea28f7ba0e8ab172fa703"
def run(path):
 assert hashlib.sha256(path.read_bytes()).hexdigest()==SRC
 rng=random.Random(20261231)
 cases=[]
 for i in range(64):
  n,m=rng.randint(1,5),rng.randint(1,6)
  rows=[[None if rng.randrange(5)==0 else rng.randint(-8,8) for _ in range(m)] for _ in range(n)]
  cases.append(json.dumps({"costs":rows},separators=(",",":")))
 cases.extend([json.dumps({"costs":[[0]*16 for _ in range(16)]}),json.dumps({"costs":[[10**9,-10**9],[None,0]]}),json.dumps({"costs":[[0],[0]]}),r'{"co\u0073ts":[[-0]]}'])
 cases.extend(['{"costs":[[1.0]]}','{"costs":[[1e0]]}','{"costs":[[true]]}','{"costs":[[null]],"costs":[[1]]}','{"costs":[[1],[2,3]]}','{"costs":[[1000000001]]}','{"costs":[[-1000000001]]}','{"costs":[[]]}','{"costs":[]}','{"costs":[[1]],"extra":0}','{"costs":[[01]]}','{"costs":[[NaN]]}','{"costs":[[1,]]}','{"costs":[[1]]} trailing','\ufeff{"costs":[[1]]}','{}'])
 rows=[]
 for raw in cases:
  p=subprocess.run([sys.executable,"-I","-B",str(path)],input=raw.encode("utf-8"),capture_output=True,timeout=15)
  assert p.returncode in (0,2) and not p.stderr
  rows.append({"raw":raw,"exit":p.returncode,"expected":json.loads(p.stdout)})
 return {"source_commit":"63718e1911a4c8d33dd240287e2ee13a3d5f5659","source_sha256":SRC,"seed":20261231,"cases":rows}
if __name__=="__main__":
 print(json.dumps(run(pathlib.Path(sys.argv[1]).resolve()),indent=2,ensure_ascii=False))
