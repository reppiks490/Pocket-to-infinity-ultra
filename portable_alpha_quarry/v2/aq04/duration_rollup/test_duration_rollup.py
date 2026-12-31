import copy,datetime as dt,hashlib,json,pathlib,random,subprocess,sys,unittest
P=pathlib.Path(__file__).resolve().parent
assert hashlib.sha256((P/'oracle_duration.py').read_bytes()).hexdigest()=='fac1ecdbbab9e39d10facb667ea1f1f9bbf57d433366e42c159677da6595e86c'
run=lambda f,q:subprocess.run([sys.executable,'-I','-B',str(P/f)],input=json.dumps(q).encode(),capture_output=True)
class Tests(unittest.TestCase):
 def ok(self,f,q):
  p=run(f,q);self.assertEqual(p.returncode,0,p.stderr+p.stdout);return json.loads(p.stdout)
 def test_example(self):
  q=json.loads((P/'raw-example.json').read_text());child=self.ok('oracle_duration.py',q);self.assertEqual(self.ok('duration_rollup.py',{'report':child,'target_seconds':120}),self.ok('oracle_duration.py',{**q,'target_seconds':120}))
 def test_generated(self):
  for seed in range(18):
   rnd=random.Random(seed);stamp=lambda t:dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ');rows=[]
   for a in range(-120,120,10):
    for b,e in [(a,a+2),(a+3,a+9)]:
     if rnd.randrange(3):rows.append({'start':stamp(b),'end':stamp(e),'value':rnd.randrange(-50,51)/8})
   q={'start':stamp(-120),'end':stamp(120),'target_seconds':10,'value_semantics':'constant' if seed%2 else 'interval_average','coverage_policy':'report','intervals':list(reversed(rows))};child=self.ok('oracle_duration.py',q)
   mid=self.ok('duration_rollup.py',{'report':child,'target_seconds':30});final=self.ok('duration_rollup.py',{'report':mid,'target_seconds':120});self.assertEqual(mid,self.ok('oracle_duration.py',{**q,'target_seconds':30}));self.assertEqual(final,self.ok('oracle_duration.py',{**q,'target_seconds':120}));self.assertEqual(final,self.ok('duration_rollup.py',{'report':child,'target_seconds':120}))
 def test_empty_and_full(self):
  q=json.loads((P/'raw-example.json').read_text())
  for x in [{**q,'intervals':[]},{**q,'coverage_policy':'reject','intervals':[{'start':'1970-01-01T00:00:00Z','end':'1970-01-01T00:01:00Z','value':-3},{'start':'1970-01-01T00:01:00Z','end':'1970-01-01T00:02:00Z','value':3}]}]:
   child=self.ok('oracle_duration.py',x);self.assertEqual(self.ok('duration_rollup.py',{'report':child,'target_seconds':120}),self.ok('oracle_duration.py',{**x,'target_seconds':120}))
 def test_refusals(self):
  q=json.loads((P/'raw-example.json').read_text());child=self.ok('oracle_duration.py',q)
  for path,value in [(('bins',0,'covered_seconds'),-1),(('bins',0,'interval_count'),0),(('bins',0,'interval_count'),41),(('bins',0,'value_seconds'),'2/2'),(('bins',0,'value_seconds'),'1/3'),(('bins',0,'covered_duration_mean'),'0'),(('bins',0,'start'),'1970-01-01T00:00:01Z'),(('summary','interval_count'),5),(('summary','checks','no_overcoverage'),1),(('coverage_policy',),'reject'),(('value_semantics',),'unknown')]:
   x=copy.deepcopy(child);d=x
   for k in path[:-1]:d=d[k]
   d[path[-1]]=value;p=run('duration_rollup.py',{'report':x,'target_seconds':120});self.assertEqual(p.returncode,2,p.stdout)
  for w in [60,30,90,0,True]:self.assertEqual(run('duration_rollup.py',{'report':child,'target_seconds':w}).returncode,2)
  self.assertEqual(run('duration_rollup.py',{'report':{'bins':[]},'target_seconds':120}).returncode,2)
if __name__=='__main__':unittest.main()
