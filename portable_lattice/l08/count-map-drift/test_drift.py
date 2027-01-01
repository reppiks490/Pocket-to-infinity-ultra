import copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'count_map_drift.py';A=P.parent/'version-mass/version_mass.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=90)
def bind(a):
 r=call(A,a);assert r.returncode==0,r.stderr;return dict(request=copy.deepcopy(a),stdout_sha256=hashlib.sha256(r.stdout).hexdigest())
def make(src,dst,oldmap,newmap,old,new):
 e=[dict(source=s,target=dst[j],version=v) for v,mp in [('v1',oldmap),('v2',newmap)] for s,j in zip(src,mp)]
 base=dict(source_vocab=src,target_vocab=dst,before_version='v1',after_version='v2',cardinality='many_to_one',edges=e)
 return dict(earlier=bind(dict(base,counts=[dict(category=s,count=n) for s,n in zip(src,old)])),later=bind(dict(base,counts=[dict(category=s,count=n) for s,n in zip(src,new)])))
def swap(q):
 a=copy.deepcopy(q['later']['request']);b=copy.deepcopy(q['earlier']['request'])
 for x in (a,b):x['before_version'],x['after_version']=x['after_version'],x['before_version']
 return dict(earlier=bind(a),later=bind(b))
def oracle(dst,m0,m1,c0,c1):
 def totals(m,c):return [sum(n for j,n in zip(m,c) if j==k) for k in range(len(dst))]
 E0,E1,L0,L1=totals(m0,c0),totals(m1,c0),totals(m0,c1),totals(m1,c1)
 out=[]
 for k,(e0,e1,l0,l1) in enumerate(zip(E0,E1,L0,L1)):
  c_old=l0-e0;c_new=l1-e1;m_old=e1-e0;m_new=l1-l0
  out.append(dict(target_ordinal=k,earlier_counts_earlier_map=e0,earlier_counts_later_map=e1,later_counts_earlier_map=l0,later_counts_later_map=l1,net_endpoint_change=l1-e0,count_effect_earlier_map=c_old,count_effect_later_map=c_new,map_effect_earlier_counts=m_old,map_effect_later_counts=m_new,interaction=c_new-c_old,symmetric_count_effect=str(Fraction(c_old+c_new,2)),symmetric_map_effect=str(Fraction(m_old+m_new,2))))
 return out
class Test(unittest.TestCase):
 def good(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));self.assertNotIn(b'hidden-target',p.stdout);self.assertNotIn(b'hidden-source',p.stdout);return json.loads(p.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def check(self,src,dst,m0,m1,c0,c1):
  q=make(src,dst,m0,m1,c0,c1);r=self.good(q);self.assertEqual(r['targets'],oracle(dst,m0,m1,c0,c1));return r
 def test_endpoint_cancel(self):
  r=self.check(['hidden-source-A','hidden-source-B'],['hidden-target-X','hidden-target-Y'],[0,1],[1,0],[1,0],[0,1]);self.assertEqual([x['net_endpoint_change'] for x in r['targets']],[0,0]);self.assertEqual([x['interaction'] for x in r['targets']],[2,-2])
 def test_half_and_reversal(self):
  q=make(['a','b'],['x','y'],[0,1],[1,0],[1,0],[0,0]);r=self.good(q);z=self.good(swap(q))
  self.assertEqual([x['symmetric_count_effect'] for x in r['targets']],['-1/2','-1/2'])
  for x,y in zip(r['targets'],z['targets']):
   self.assertEqual(Fraction(x['symmetric_count_effect']),-Fraction(y['symmetric_count_effect']));self.assertEqual(Fraction(x['symmetric_map_effect']),-Fraction(y['symmetric_map_effect']));self.assertEqual(x['net_endpoint_change'],-y['net_endpoint_change']);self.assertEqual(x['interaction'],y['interaction'])
 def test_typed_large_counts(self):
  s=[False,0,0.0,'0'];self.check(s,s,[0,1,2,3],[3,2,1,0],[(1<<63)-1,1,0,3],[1,0,2,(1<<63)-1])
 def test_constant_count_or_map_and_zero(self):
  self.check(['a','b'],['x','y'],[0,1],[1,0],[2,3],[2,3]);self.check(['a','b'],['x','y'],[0,1],[0,1],[2,3],[3,5]);self.check(['a','b'],['x','y'],[0,1],[1,0],[0,0],[0,0])
 def test_seeded(self):
  rng=random.Random(808);s=list(range(6));d=['x','y','z']
  for _ in range(12):
   m0=list(range(3))+[rng.randrange(3) for j in range(3)];m1=m0.copy();rng.shuffle(m1);self.check(s,d,m0,m1,[rng.randrange(10) for j in s],[rng.randrange(10) for j in s])
 def test_actual_256(self):
  s=list(range(256));self.check(s,s,s,list(reversed(s)),[i%7 for i in s],[i%11 for i in s])
 def test_refusals(self):
  q=make(['a','b'],['x','y'],[0,1],[1,0],[1,2],[2,1])
  for f in [lambda x:x['later'].update(stdout_sha256='0'*64),lambda x:x['later']['request']['counts'].pop(),lambda x:x['later']['request']['counts'][0].update(count=True),lambda x:x['later']['request']['counts'][0].update(count=1.0),lambda x:x['later']['request']['edges'].pop(),lambda x:x['later']['request']['source_vocab'].reverse(),lambda x:x['later']['request']['target_vocab'].reverse(),lambda x:x.update(extra=True)]:
   z=copy.deepcopy(q);f(z);self.bad(z)
  z=copy.deepcopy(q);z['later']=bind(dict(z['later']['request'],before_version='v2',after_version='v1'));self.bad(z)
  self.bad(b'{"earlier":{},"earlier":{}}')
  z=make([0.0,'a'],[0.0,'x'],[0,1],[1,0],[1,2],[2,1]);self.bad(canon(z).replace(b'0.0',b'-0.0'))
  self.bad(canon(z).replace(b'0.0',b'0.'+b'0'*621))
 def test_dependency_gates(self):
  q=make(['a','b'],['x','y'],[0,1],[1,0],[1,2],[2,1]);deps=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    x=root/d['path'];orig=x.read_bytes();code=('open('+repr(str(marker))+').close()\n').encode();x.write_bytes(code+b' '*(len(orig)-len(code)));a=call(entry,q);self.assertEqual((a.returncode,a.stdout,a.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());x.write_bytes(orig)
if __name__=='__main__':unittest.main()
