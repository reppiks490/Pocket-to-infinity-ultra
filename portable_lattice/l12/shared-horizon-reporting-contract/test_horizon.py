import copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'horizon_contract.py';N=ROOT/'portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py'
STATES=('all_observed','complete_known_not_all_observed','unknown_in_history')
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q) if raw is None else raw,capture_output=True,timeout=120)
def actual(q):
 r=call(ENTRY,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def fr(a,b):return dict(numerator=a,denominator=b)
def frac(v):return Fraction(v['numerator'],v['denominator'])
def wave_contract(w):return dict(wave=w,min_reported_of_roster=fr(0,1),min_known_eligible_rows=1,min_observed_of_known_eligible=fr(0,1))
def source(vectors,waves=None,groups=None):
 waves=waves or ['secret-w1','secret-w2','secret-w3'];roster=['secret-id'+str(i) for i in range(len(vectors))]
 records=[dict(id=pid,wave=w,eligible=s!='I',observed=s=='O') for pid,seq in zip(roster,vectors) for w,s in zip(waves,seq) if s!='U']
 return dict(roster=roster,waves=waves,records=records,strata=[dict(roster_ordinals=g,min_complete_known_history_of_roster=fr(1,2)) for g in (groups if groups is not None else [list(range(len(roster)))])])
def bind(q):
 r=call(N,q);assert r.returncode==0,r.stderr;return dict(request=q,stdout_sha256=sha(r.stdout))
def pair(src,left,right,minimum=1,known=fr(1,2),observed=fr(1,1)):
 def q(sel):return dict(src,selected_waves=sel,wave_contracts=[wave_contract(w) for w in sel])
 return dict(left=bind(q(left)),right=bind(q(right)),contract=dict(min_joint_known_count=minimum,min_joint_known_of_roster=known,min_joint_all_observed_of_joint_known=observed))
def sample(disjoint=False):
 s=source(['OOU','UOO'] if disjoint else ['OOO','UOU']);w=s['waves'];return pair(s,w[:2],w[1:])
def oracle(q):
 a=q['left']['request'];b=q['right']['request'];L=a['selected_waves'];R=b['selected_waves'];common=[w for w in L if w in R];exclusiveL=[w for w in L if w not in R];exclusiveR=[w for w in R if w not in L]
 rd={(r['id'],r['wave']):'O' if r['observed'] else 'M' if r['eligible'] else 'I' for r in a['records']}
 def classify(i,ws):
  s=[rd.get((i,w),'U') for w in ws]
  return STATES[0] if all(x=='O' for x in s) else STATES[1] if 'U' not in s else STATES[2]
 out=[]
 for stratum in a['strata']:
  ids=[a['roster'][i] for i in stratum['roster_ordinals']];m={x:dict.fromkeys(STATES,0) for x in STATES}
  for i in ids:m[classify(i,L)][classify(i,R)]+=1
  j=sum(m[x][y] for x in STATES[:2] for y in STATES[:2]);o=m[STATES[0]][STATES[0]]
  def scope(ws):
   if not ws:return None
   return dict(known_count=sum(classify(i,ws)!=STATES[2] for i in ids),observed_count=sum(classify(i,ws)==STATES[0] for i in ids))
  out.append((len(ids),m,j,o,scope(common),scope(exclusiveL),scope(exclusiveR)))
 return out
class Tests(unittest.TestCase):
 def check(self,q):
  r=actual(q);self.assertEqual(r['request_sha256'],sha(canon(q)));self.assertEqual(r['left_stdout_sha256'],q['left']['stdout_sha256']);self.assertEqual(r['right_stdout_sha256'],q['right']['stdout_sha256'])
  expected=oracle(q);self.assertEqual(len(r['strata']),len(expected));self.assertEqual(len(expected),len(q['left']['request']['strata']))
  for p,(n,m,j,o,common,left,right) in zip(r['strata'],expected):
   self.assertEqual(p['history_matrix'],m);self.assertEqual((p['joint_known_count'],p['joint_all_observed_count']),(j,o))
   for k,v in [('overlap',common),('left_exclusive',left),('right_exclusive',right)]:
    x=p[k]
    if v is None:self.assertIsNone(x)
    else:self.assertEqual({i:x[i] for i in v},v)
   c=q['contract'];km=Fraction(j,n)>=frac(c['min_joint_known_of_roster']) if n else None;om=Fraction(o,j)>=frac(c['min_joint_all_observed_of_joint_known']) if j>=c['min_joint_known_count'] else None
   self.assertEqual((p['joint_known_met'],p['joint_all_observed_met']),(km,om))
  return r
 def test_same_marginals_different_union(self):
  a=self.check(sample());b=self.check(sample(True));x=a['strata'][0];y=b['strata'][0];self.assertEqual((x['left_known_count'],x['right_known_count']),(y['left_known_count'],y['right_known_count']));self.assertEqual(x['overlap']['known_count'],y['overlap']['known_count']);self.assertEqual((x['joint_known_count'],y['joint_known_count']),(1,0));self.assertEqual(a['overall_disposition'],'met');self.assertEqual(b['overall_disposition'],'not_met');self.assertNotIn(b'secret-',canon(a))
 def test_known_nonobserved(self):
  s=source(['OIM','OOO']);w=s['waves'];q=pair(s,w[:2],w[1:],minimum=2,known=fr(1,1),observed=fr(1,1));r=self.check(q);p=r['strata'][0];self.assertEqual((p['joint_known_count'],p['joint_all_observed_count']),(2,1));self.assertEqual(p['history_matrix'][STATES[1]][STATES[1]],1);self.assertFalse(p['joint_all_observed_met'])
 def test_disjoint_and_subset(self):
  s=source(['OOO','UOU']);w=s['waves'];a=self.check(pair(s,[w[0]],[w[2]]));self.assertIsNone(a['strata'][0]['overlap'])
  b=self.check(pair(s,[w[1]],w));self.assertIsNone(b['strata'][0]['left_exclusive']);self.assertEqual(b['strata'][0]['overlap']['known_count'],2)
 def test_empty_and_floor(self):
  s=source([],groups=[[]]);w=s['waves'];a=self.check(pair(s,w[:2],w[1:]));self.assertEqual(a['overall_disposition'],'withheld');self.assertIsNone(a['strata'][0]['joint_known_fraction'])
  s=source(['OOO','UUU']);w=s['waves'];b=self.check(pair(s,w[:2],w[1:],minimum=2));self.assertEqual(b['strata'][0]['joint_all_observed_withheld_reason'],'below_minimum_joint_known')
 def test_refusals(self):
  q=sample()
  for f in [lambda z:z['left'].update(stdout_sha256='0'*64),lambda z:z['contract'].update(min_joint_known_count=0),lambda z:z['contract'].update(min_joint_known_of_roster=fr(2,1))]:
   x=copy.deepcopy(q);f(x);p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for f in [lambda r:r['wave_contracts'][0].update(min_reported_of_roster=fr(1,1)),lambda r:r['strata'][0].update(min_complete_known_history_of_roster=fr(1,1)),lambda r:r['records'].reverse()]:
   x=copy.deepcopy(q);z=x['right']['request'];f(z);x['right']=bind(z);p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  x=copy.deepcopy(q);x['right']=copy.deepcopy(x['left']);p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"a":1.0}'):
   p=call(ENTRY,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_seeded_and_boundary(self):
  rng=random.Random(1208)
  for _ in range(6):
   s=source([''.join(rng.choice('OMIU') for _ in range(3)) for i in range(6)],groups=[[0,1],[2,3,4,5]]);w=s['waves'];self.check(pair(s,w[:2],w[1:]))
  w=['w'+str(i) for i in range(16)];s=source(['U'*16]*256,w);r=self.check(pair(s,w[:8],w[8:]));self.assertEqual(r['union_wave_count'],16);self.assertEqual(r['strata'][0]['roster_count'],256)
 def test_actual_max_records_both_horizons(self):
  # Unlike the earlier 256×16 potential-state case with no records,
  # all 4096 records are actually supplied and qualified by both N runs.
  w=['w'+str(i) for i in range(16)]
  vectors=['O'*16]*128+['OM'*8]*64+['OI'*8]*64
  src=source(vectors,w,groups=[list(range(128)),list(range(128,256))])
  self.assertEqual(len(src['records']),4096)
  q=pair(src,w[:8],w[8:],minimum=128,known=fr(1,1),observed=fr(1,2))
  r=self.check(q);self.assertEqual(r['union_wave_count'],16);self.assertEqual(len(r['strata']),2)
  self.assertEqual([x['joint_known_count'] for x in r['strata']],[128,128])
  self.assertEqual([x['joint_all_observed_count'] for x in r['strata']],[128,0])
  self.assertEqual(r['strata'][1]['history_matrix'][STATES[1]][STATES[1]],128)
  self.assertEqual([x['disposition'] for x in r['strata']],['met','not_met'])
 def test_pins(self):
  q=sample();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for row in pins:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    (d/row['path']).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
