import hashlib,json,pathlib,subprocess,sys,unittest,datetime as dt,random,copy
from fractions import Fraction as F
P=pathlib.Path(__file__).resolve().parent
for n,h in [('duration_rollup.py','66308ce994be005adc0ad15c64e7278d9ff2176902dea78cf800fe7d0dc4a1ac'),('oracle_duration.py','fac1ecdbbab9e39d10facb667ea1f1f9bbf57d433366e42c159677da6595e86c')]:assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
stamp=lambda t:dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
class Test(unittest.TestCase):
 def parity(self,q,rc=0):
  raw=q if isinstance(q,bytes) else json.dumps(q,separators=(',',':')).encode();a=subprocess.run([sys.executable,'-I','-B',str(P/'duration_rollup.py')],input=raw,capture_output=True);b=subprocess.run(['node',str(P/'cli.js')],input=raw,capture_output=True);self.assertEqual((a.returncode,a.stdout),(b.returncode,b.stdout));self.assertEqual(a.returncode,rc);return a.stdout
 def raw(self,q):return json.loads(subprocess.run([sys.executable,'-I','-B',str(P/'oracle_duration.py')],input=json.dumps(q).encode(),capture_output=True,check=True).stdout)
 def test_example(self):self.assertEqual(self.parity((P/'example.json').read_bytes()),(P/'example-output.json').read_bytes())
 def test_generated(self):
  for seed in range(16):
   rng=random.Random(seed+197);raw=[];seconds={}
   for a in range(-120,120,10):
    for b,e in [(a,a+1),(a+2,a+9)]:
     if rng.randrange(3):
      v=rng.randrange(-80,81)/8;raw.append({'start':stamp(b),'end':stamp(e),'value':v});seconds.update({t:F(str(v)) for t in range(b,e)})
   q={'start':stamp(-120),'end':stamp(120),'target_seconds':10,'value_semantics':'constant' if seed%2 else 'interval_average','coverage_policy':'report','intervals':raw[::-1]};child=self.raw(q);mid=json.loads(self.parity({'report':child,'target_seconds':30}));final=json.loads(self.parity({'report':mid,'target_seconds':120}));self.assertEqual(final,json.loads(self.parity({'report':child,'target_seconds':120})))
   for i,a in enumerate((-120,0)):
    vals=[seconds[t] for t in range(a,a+120) if t in seconds];o=final['bins'][i];self.assertEqual(o['covered_seconds'],len(vals));self.assertEqual(o['uncovered_seconds'],120-len(vals));self.assertEqual(o['value_seconds'],str(sum(vals)));self.assertEqual(o['covered_duration_mean'],str(sum(vals)/len(vals)) if vals else None)
 def test_refusal(self):
  q=json.loads((P/'example.json').read_text());child=q['report']
  for path,value in [(('bins',0,'covered_seconds'),-1),(('bins',0,'interval_count'),0),(('bins',0,'value_seconds'),'2/2'),(('bins',0,'value_seconds'),'1/3'),(('bins',0,'covered_duration_mean'),'0'),(('bins',0,'start'),'1970-01-01T00:00:01Z'),(('summary','interval_count'),5),(('summary','checks','no_overcoverage'),1),(('coverage_policy',),'reject'),(('value_semantics',),'unknown')]:
   x=copy.deepcopy(child);d=x
   for k in path[:-1]:d=d[k]
   d[path[-1]]=value;self.parity({'report':x,'target_seconds':120},2)
  for w in [60,30,90,0,True,120.0]:self.parity({'report':child,'target_seconds':w},2)
  self.parity(b'{"target_seconds":1,"target_seconds":2}',2);self.parity(b'\xff',2);self.parity(b' '*((8*1024*1024)+1),2)
 def test_bound(self):
  q={'start':stamp(0),'end':stamp(10000),'target_seconds':1,'value_semantics':'constant','coverage_policy':'report','intervals':[{'start':stamp(0),'end':stamp(1),'value':1e100},{'start':stamp(1),'end':stamp(2),'value':-1e100},{'start':stamp(9999),'end':stamp(10000),'value':1e-100}]};child=self.raw(q);out=json.loads(self.parity({'report':child,'target_seconds':2}));self.assertEqual(len(out['bins']),5000);self.assertEqual(out['bins'][0]['value_seconds'],'0');self.assertEqual(out['bins'][0]['covered_seconds'],2);self.assertEqual(out['summary']['value_seconds'],'1/'+str(10**100));self.assertEqual(out['summary']['covered_seconds'],3);self.assertEqual(out['summary']['uncovered_seconds'],9997)
if __name__=='__main__':unittest.main()
