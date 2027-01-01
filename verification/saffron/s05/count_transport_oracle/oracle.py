import json,random,subprocess,hashlib
from pathlib import Path
from enclosure import evaluate as legacy
from portable_enclosure import evaluate
from sparse_portable import evaluate as sparse
def run():
 rng=random.Random(60)
 targets=list(range(2**53-8,2**53+9))+[0,1,2,10**16+1,10**32+1]
 targets += [10**rng.randrange(17,101)+rng.randrange(1,10000) for i in range(100)]
 rows=[]
 for n in targets:
  # Count n on an integer lattice, empty grid for n=0.
  bounds=["0",str(n-1)] if n else ["1/3","2/3"]
  a={"bounds":bounds,"places":0};old=legacy(a);new=evaluate(a)
  assert old["grid_points"]==n and new["grid_points"]["exact"]==str(n)
  assert {k:v for k,v in new.items() if k not in ("schema_version","grid_points")}=={k:v for k,v in old.items() if k!="grid_points"}
  rows.append({"expected":str(n),"previous":old["grid_points"],"corrected":new["grid_points"]})
 for p in (0,1,15,16,18,32):
  a={"bounds":["-1","1"],"places":p};n=2*10**p+1;old=legacy(a);new=evaluate(a);assert old["grid_points"]==n
  rows.append({"expected":str(n),"previous":old["grid_points"],"corrected":new["grid_points"]})
 records=[{"id":str(i),"op":"add","left":["0",str(2**53+2*i)],"right":["0","0"]} for i in range(60)]
 records += [{"id":"undefined","op":"divide","left":["0","0"],"right":["0","1"]},{"id":"missing","op":"add"},{"id":"invalid","op":"add","left":9007199254740993,"right":False},{"id":"zero","op":"add","left":["0","0"],"right":["0","0"]}]
 batch=sparse({"items":records,"places":0})
 program="""
const d=JSON.parse(require('fs').readFileSync(0,'utf8'));let losses=0,checked=0;
for(const x of d.rows){
 const n=BigInt(x.expected);if(BigInt(x.previous)!==n)losses++;
 if(BigInt(x.corrected.exact)!==n)throw Error('exact mismatch');
 if(n<=9007199254740991n){if(!Number.isSafeInteger(x.corrected.safe_number)||BigInt(x.corrected.safe_number)!==n)throw Error('safe mismatch')}
 else if(x.corrected.safe_number!==null)throw Error('unsafe projection');
 checked++;
}
for(let i=0;i<60;i++){const n=9007199254740993n+2n*BigInt(i);const g=d.batch.items[i].grid.grid_points;if(BigInt(g.exact)!==n||g.safe_number!==null)throw Error('batch mismatch')}
if(d.batch.items[60].grid!==null||d.batch.items[61].grid!==null||d.batch.items[62].left_raw_json!=='9007199254740993'||d.batch.items[63].grid.grid_points.exact!=='1')throw Error('state mismatch');
console.log(JSON.stringify({old_rounded:losses,corrected_checks:checked,sparse_rows:64,version:process.version}));
"""
 q=subprocess.run(["node","-e",program],input=json.dumps({"rows":rows,"batch":batch}),text=True,check=True,capture_output=True)
 r=json.loads(q.stdout);assert r["old_rounded"]>0
 r["mismatches"]=0;r["interface"]="local Python to Node JSON only";r["source_sha256"]={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ("enclosure.py","exact_count.py","portable_enclosure.py","sparse_portable.py")}
 return r
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
