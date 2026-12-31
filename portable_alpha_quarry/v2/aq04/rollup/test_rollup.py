import pathlib,sys,unittest,json,subprocess,random,copy,datetime as dt,hashlib
if len(sys.argv)>2 and sys.argv[1].startswith('"""'):
 ROLL=sys.argv.pop(1);ORACLE=sys.argv.pop(1)
else:
 root=pathlib.Path(__file__).parent
 ROLL=(root/"rollup.py").read_text();ORACLE=(root/"oracle-aggregate.py").read_text()
def run(source,x,raw=False):
 q=subprocess.run([sys.executable,"-I","-B","-c",source],input=x if raw else json.dumps(x).encode(),capture_output=True,timeout=8)
 assert not q.stderr,q.stderr
 return q.returncode,json.loads(q.stdout)
def instant(i):return (dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)+dt.timedelta(seconds=i)).isoformat(timespec="seconds").replace("+00:00","Z")
def req(rows,target=60,length=360, null="skip",missing="count"):
 return {"start":instant(0),"end":instant(length),"source_seconds":10,"target_seconds":target,"null_policy":null,"missing_policy":missing,"observations":[{"timestamp":instant(i),"value":v} for i,v in rows]}
def report(rows,target=60,length=360):
 c,r=run(ORACLE,req(rows,target,length));assert c==0,r;return r
def roll(r,t=180):return run(ROLL,{"report":r,"target_seconds":t})
class Controls(unittest.TestCase):
 def test_direct_random(self):
  rng=random.Random(4204)
  for i in range(24):
   rows=[(t,rng.choice([None,0,-3,1.25,2.1,13,-0.5])) for t in range(0,360,10) if rng.random()>.3]
   rng.shuffle(rows)
   expected=report(rows,180); self.assertEqual(roll(report(rows)),(0,expected))
 def test_mean_first_last(self):
  rows=[(0,2),(10,4),(20,None),(120,-8),(140,0),(190,3)]
  a=report(rows);rc,b=roll(a);self.assertEqual((rc,b["bins"][0]["mean"],b["bins"][0]["first"],b["bins"][0]["last"],b["bins"][0]["missing_count"]),(0,"-1/2","2","0",13))
 def test_empty(self):
  r=report([]);self.assertEqual(roll(r), (0,report([],180)))
 def test_repeat_coarsen(self):
  vals=[(0,1),(100,2),(200,3),(300,4)]
  c,r=roll(report(vals),120);self.assertEqual(c,0);self.assertEqual(roll(r,360),(0,report(vals,360)))
 def test_bad_resolution(self):
  r=report([])
  for t in (60,30,90,0,True):self.assertEqual(roll(r,t)[0],2)
  self.assertEqual(roll(report([],60,300),180),(2,{"error":"incomplete_parent_bins"}))
 def test_partitions(self):
  base=report([(0,2),(10,3)])
  for field,value in [("count",1),("observed",4),("missing_count",0),("expected",4),("null_count",True),("mean","3"),("first","5"),("max","4"),("sum","8")]:
   x=copy.deepcopy(base);x["bins"][0][field]=value;self.assertEqual(roll(x)[0],2,(field,value))
 def test_summary(self):
  base=report([(0,2)])
  for field,value in [("expected",0),("input_sum","3"),("output_sum","0"),("null_count",False)]:
   x=copy.deepcopy(base);x["summary"][field]=value;self.assertEqual(roll(x)[0],2)
  x=copy.deepcopy(base);x["summary"]["checks"]["sum_exact"]=False;self.assertEqual(roll(x)[0],2)
 def test_malformed(self):
  base=report([(0,2)])
  for field,value in [("start",instant(10)),("end",instant(50)),("sum","2/1"),("mean","-0"),("max","NaN"),("min",2)]:
   x=copy.deepcopy(base);x["bins"][0][field]=value;self.assertEqual(roll(x)[0],2)
  x=copy.deepcopy(base);x["bins"].pop(1);self.assertEqual(roll(x)[0],2)
  self.assertEqual(run(ROLL,b'{"report":{},"report":{}}',True)[0],2)
 def test_impossible_extrema(self):
  r=report([(0,2),(10,3),(20,4)])
  r["bins"][0].update(first="3",last="3",min="2",max="4")
  self.assertEqual(roll(r),(2,{"error":"bin_statistics_infeasible"}))
if __name__=="__main__":unittest.main()
