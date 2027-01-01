import copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'panel_regression.py';N=ROOT/'portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q) if raw is None else raw,capture_output=True,timeout=90)
def actual(q):
 r=call(ENTRY,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def fr(n,d):return dict(numerator=n,denominator=d)
def frac(v):return Fraction(v['numerator'],v['denominator'])
def wc(w,minimum=1):return dict(wave=w,min_reported_of_roster=fr(1,2),min_known_eligible_rows=minimum,min_observed_of_known_eligible=fr(1,2))
def source(prefix,vectors,groups,minimum=1,history=fr(1,2)):
 waves=['secret-wave-1','secret-wave-2'];roster=[prefix+str(i) for i in range(len(vectors))]
 records=[dict(id=pid,wave=w,eligible=s!='I',observed=s=='O') for pid,seq in zip(roster,vectors) for w,s in zip(waves,seq) if s!='U']
 return dict(roster=roster,waves=waves,selected_waves=waves,records=records,strata=[dict(roster_ordinals=g,min_complete_known_history_of_roster=history) for g in groups],wave_contracts=[wc(w,minimum) for w in waves])
def bound(q):
 r=call(N,q);assert r.returncode==0,r.stderr;return dict(request=q,stdout_sha256=sha(r.stdout))
def pair(a,b,relation=None):
 return dict(before=bound(a),after=bound(b),stratum_pairs=relation or [dict(before_stratum_ordinal=i+1,after_stratum_ordinal=i+1) for i in range(len(a['strata']))])
def sample():
 a=source('before-secret-', ['OO','UU','UU','UU'],[[0,1],[2,3]])
 b=source('after-secret-', ['UU','UU','OO','UU'],[[0,1],[2,3]])
 return pair(a,b)
def withheld():
 a=source('before-secret-', ['OO','OO','MM','MM'],[[0,1,2,3]],minimum=3)
 b=source('after-secret-', ['OO','MM','II','II'],[[0,1,2,3]],minimum=3)
 return pair(a,b)
def state(v):return 'withheld' if v is None else 'met' if v else 'not_met'
def oracle(q,s):
 ids=[q['roster'][i] for i in s['roster_ordinals']];n=len(ids);rd={(r['id'],r['wave']):'eligible_observed' if r['observed'] else 'eligible_missing' if r['eligible'] else 'ineligible' for r in q['records']}
 vec=[[rd.get((i,w),'unknown') for w in q['selected_waves']] for i in ids];k=sum('unknown' not in x for x in vec);clauses=[(k,n,state(Fraction(k,n)>=frac(s['min_complete_known_history_of_roster']) if n else None))]
 counts=[]
 for j,c in enumerate(q['wave_contracts']):
  z={x:sum(v[j]==x for v in vec) for x in ('eligible_observed','eligible_missing','ineligible','unknown')};rep=n-z['unknown'];e=z['eligible_observed']+z['eligible_missing'];o=z['eligible_observed'];counts.append(z)
  clauses.extend([(rep,n,state(Fraction(rep,n)>=frac(c['min_reported_of_roster']) if n else None)),(o,e,state(Fraction(o,e)>=frac(c['min_observed_of_known_eligible']) if e>=c['min_known_eligible_rows'] else None))])
 return clauses,counts
class Tests(unittest.TestCase):
 def check(self,q):
  r=actual(q);self.assertEqual(r['request_sha256'],sha(canon(q)));self.assertEqual(r['before_stdout_sha256'],q['before']['stdout_sha256']);self.assertEqual(r['after_stdout_sha256'],q['after']['stdout_sha256'])
  states=('met','not_met','withheld');cm={x:dict.fromkeys(states,0) for x in states};sm={x:dict.fromkeys(states,0) for x in states};disp=lambda xs:'not_met' if 'not_met' in xs else 'withheld' if 'withheld' in xs else 'met'
  for p,m in zip(q['stratum_pairs'],r['strata']):
   a,b=q['before']['request'],q['after']['request'];aa,ac=oracle(a,a['strata'][p['before_stratum_ordinal']-1]);bb,bc=oracle(b,b['strata'][p['after_stratum_ordinal']-1]);da,db=disp([x[2] for x in aa]),disp([x[2] for x in bb]);sm[da][db]+=1
   self.assertEqual((m['before_state'],m['after_state']),(da,db))
   clauses=[m['history_clause']]+[c for w in m['waves'] for c in (w['reported_clause'],w['observation_clause'])]
   for x,(ln,ld,ls),(rn,rd,rs) in zip(clauses,aa,bb):
    cm[ls][rs]+=1;self.assertEqual((x['before_numerator'],x['before_denominator'],x['before_state'],x['after_numerator'],x['after_denominator'],x['after_state']),(ln,ld,ls,rn,rd,rs))
    self.assertEqual((x['numerator_delta'],x['denominator_delta']),(rn-ln,rd-ld));self.assertEqual(frac(x['rate_delta']) if x['rate_delta'] else None,Fraction(rn,rd)-Fraction(ln,ld) if ld and rd else None)
   for w,x,y in zip(m['waves'],ac,bc):self.assertEqual(w['state_count_deltas'],{k:y[k]-x[k] for k in x})
  self.assertEqual(r['clause_transition_matrix'],cm);self.assertEqual(r['stratum_transition_matrix'],sm);return r
 def test_opposite(self):
  r=self.check(sample());self.assertEqual(r['overall_transition'],'stable_not_met');self.assertEqual([a['transition'] for a in r['strata']],['definite_regression','definite_recovery']);self.assertNotIn(b'secret-',canon(r))
 def test_equal_rate_support_loss(self):
  r=self.check(withheld());w=r['strata'][0]['waves'][0];x=w['observation_clause'];self.assertEqual(x['rate_delta'],fr(0,1));self.assertEqual(x['denominator_delta'],-2);self.assertEqual(x['transition'],'became_withheld_from_met');self.assertEqual(w['after_observation_withheld_reason'],'below_minimum_known_eligible');self.assertEqual(r['overall_transition'],'became_withheld_from_met')
 def test_zero_vs_positive(self):
  a=source('before-', ['II','II'],[[0,1]],minimum=2);b=source('after-', ['OO','II'],[[0,1]],minimum=2);r=self.check(pair(a,b));w=r['strata'][0]['waves'][0]
  self.assertEqual((w['before_observation_withheld_reason'],w['after_observation_withheld_reason']),('zero_known_eligible','below_minimum_known_eligible'));self.assertIsNone(w['observation_clause']['rate_delta']);self.assertEqual(w['observation_clause']['transition'],'stable_withheld')
 def test_empty_and_reorder(self):
  x=sample();b=x['after']['request'];b['strata'].reverse();x['after']=bound(b);x['stratum_pairs']=[dict(before_stratum_ordinal=1,after_stratum_ordinal=2),dict(before_stratum_ordinal=2,after_stratum_ordinal=1)];self.check(x)
  a=source('a-', ['OO'],[[0],[]]);b=source('b-', ['OO','OO'],[[0],[1]]);r=self.check(pair(a,b));self.assertEqual(r['strata'][1]['transition'],'newly_met')
 def test_unknown_ineligible_shift(self):
  a=source('a-', ['OO','UU'],[[0,1]]);b=source('b-', ['OO','II'],[[0,1]]);r=self.check(pair(a,b));w=r['strata'][0]['waves'][0];self.assertEqual(w['state_count_deltas']['unknown'],-1);self.assertEqual(w['state_count_deltas']['ineligible'],1);self.assertEqual(w['observation_clause']['denominator_delta'],0)
 def test_refusal(self):
  q=sample()
  for f in [lambda z:z['before'].update(stdout_sha256='0'*64),lambda z:z['stratum_pairs'][1].update(after_stratum_ordinal=1),lambda z:z.update(stratum_pairs=z['stratum_pairs'][:1]),lambda z:z['stratum_pairs'][0].update(before_stratum_ordinal=True)]:
   x=copy.deepcopy(q);f(x);p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for f in [lambda z:z['wave_contracts'][0].update(min_known_eligible_rows=2),lambda z:z['strata'][0].update(min_complete_known_history_of_roster=fr(1,1))]:
   x=copy.deepcopy(q);b=x['after']['request'];f(b);x['after']=bound(b);p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"a":1.0}'):
   p=call(ENTRY,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_seeded_and_bound(self):
  rng=random.Random(1207)
  for _ in range(6):
   a=source('a-', [''.join(rng.choice('OMIU') for _ in range(2)) for i in range(4)],[[0,1],[2,3]],minimum=2)
   b=source('b-', [''.join(rng.choice('OMIU') for _ in range(2)) for i in range(6)],[[0,1,2],[3,4,5]],minimum=2);self.check(pair(a,b))
  q=source('x-', ['UU']*256,[list(range(256))]);r=self.check(pair(q,q));self.assertEqual(r['overall_transition'],'stable_not_met')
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
