"""Run exact reviewed original AQ04 via CLI on synthetic fixtures."""
import datetime as dt,hashlib,json,pathlib,random,subprocess,sys
HASH="2368e6d979282526edcd9e55cf53445d8d3f0ba1ac62f303990356f7e0f54581"
def utc(sec):return dt.datetime.fromtimestamp(sec,dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
def fixture(start=0,src=10,tgt=30,bins=3):
 return {"start":utc(start),"end":utc(start+tgt*bins),"source_seconds":src,"target_seconds":tgt,"null_policy":"skip","missing_policy":"count","observations":[]}
def run(path):
 assert hashlib.sha256(path.read_bytes()).hexdigest()==HASH
 rng=random.Random(20261231);cases=[]
 for i in range(30):
  src=rng.choice([1,5,10,30]);tgt=src*rng.randint(1,5);bins=rng.randint(1,5);start=tgt*rng.randint(-20,20)
  q=fixture(start,src,tgt,bins);oracle=[]
  for ts in range(start,start+tgt*bins,src):
   if rng.randrange(4)==0:continue
   k=None if rng.randrange(5)==0 else rng.randint(-200,300)
   q["observations"].append({"timestamp":utc(ts),"value":None if k is None else k/100})
   oracle.append([ts,k])
  rng.shuffle(q["observations"]);cases.append((json.dumps(q,separators=(",",":")),{"start":start,"src":src,"tgt":tgt,"bins":bins,"values":oracle}))
 q=fixture();raw=json.dumps(q,separators=(",",":")).replace('"observations":[]','"observations":[{"timestamp":"1970-01-01T00:00:00Z","value":12345678901234567890123456789012345678901234567890},{"timestamp":"1970-01-01T00:00:10Z","value":1e-100},{"timestamp":"1970-01-01T00:00:20Z","value":-0.0001}]')
 cases.append((raw,None))
 q=fixture();q["observations"]=[{"timestamp":utc(0),"value":1}];base=json.dumps(q,separators=(",",":"))
 for x in ({"source_seconds":0},{"target_seconds":5},{"target_seconds":31},{"source_seconds":True},{"source_seconds":10.0},
 {"null_policy":"bogus"},{"missing_policy":"reject"},{"start":utc(1)},{"end":utc(1000000*30)},{"observations":{}},{"observations":[{"timestamp":utc(1),"value":0}]},{"observations":[{"timestamp":utc(90),"value":0}]},{"observations":[{"timestamp":utc(0),"value":0},{"timestamp":utc(0),"value":1}]},{"observations":[{"timestamp":utc(0),"value":"1"}]},{"observations":[{"timestamp":utc(0),"value":True}]},{"observations":[{"timestamp":utc(0),"value":None}],"null_policy":"reject"},{"observations":[{"timestamp":"2026-02-30T00:00:00Z","value":0}]},{"observations":[{"timestamp":"1970-01-01T00:00:00+00:00","value":0}]}):
  z=dict(q);z.update(x);cases.append((json.dumps(z,separators=(",",":")),None))
 for raw in (base.replace('"value":1','"value":1e101'),base.replace('"value":1','"value":NaN'),base.replace('"value":1','"value":'+('9'*51)),base.replace('"value":1','"value":1,"value":2'),base.replace('"value":1','"value":01'),"{}",base+" trailing","\ufeff"+base):
  cases.append((raw,None))
 rows=[]
 for raw,oracle in cases:
  p=subprocess.run([sys.executable,"-I","-B",str(path)],input=raw.encode(),capture_output=True,timeout=10)
  assert p.returncode in(0,2) and not p.stderr
  rows.append({"raw":raw,"exit":p.returncode,"expected":p.stdout.decode().strip(),"oracle":oracle})
 return {"source_commit":"e464e9cb6f46ca7b9bd512f88ac8e6c33e1d6998","source_sha256":HASH,"seed":20261231,"cases":rows}
if __name__=="__main__":print(json.dumps(run(pathlib.Path(sys.argv[1]).resolve()),indent=2))
