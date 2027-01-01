import copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'regression.py';R=ROOT/'portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q) if raw is None else raw,capture_output=True,timeout=60)
def actual(q):
 r=call(ENTRY,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def fr(n,d):return dict(numerator=n,denominator=d)
def col(name='secret-x'):return dict(name=name,max_absent_fraction=fr(1,2),max_null_fraction=fr(0,1),allowed_observed_types=['integer'])
def st(ords,minimum=1):return dict(row_ordinals=ords,min_rows=minimum,min_joint_conforming_fraction=fr(1,2))
def source(rows,strata,columns=None):return dict(rows=rows,columns=columns or [col()],strata=strata)
def bound(q):
 r=call(R,q);assert r.returncode==0,r.stderr;return dict(request=q,stdout_sha256=sha(r.stdout))
def pair(a,b,correspondence=None):
 n=len(a['strata']);return dict(before=bound(a),after=bound(b),stratum_pairs=correspondence or [dict(before_stratum_ordinal=i+1,after_stratum_ordinal=i+1) for i in range(n)])
def sample():
 a=source([{'secret-x':1},{},{'secret-x':1},{'secret-x':None}],[st([0,1]),st([2,3])]);b=source([{'secret-x':1},{'secret-x':None},{'secret-x':1},{}],[st([0,1]),st([2,3])]);return pair(a,b)
def state(x):return 'withheld' if x is None else 'met' if x else 'not_met'
def fraction(x):return Fraction(x['numerator'],x['denominator'])
def oracle(q,s):
 rows=[q['rows'][i] for i in s['row_ordinals']];n=len(rows);eligible=n>=s['min_rows'];allgood=[True]*n;clauses=[]
 for c in q['columns']:
  key=c['name'];a=z=bad=o=0
  for j,r in enumerate(rows):
   if key not in r:a+=1;allgood[j]=False
   elif r[key] is None:z+=1;allgood[j]=False
   else:
    o+=1;t={bool:'boolean',int:'integer',float:'real',str:'string'}[type(r[key])]
    if t not in c['allowed_observed_types']:bad+=1;allgood[j]=False
  clauses.extend([(a,n,state(Fraction(a,n)<=fraction(c['max_absent_fraction']) if eligible else None)),(z,n,state(Fraction(z,n)<=fraction(c['max_null_fraction']) if eligible else None)),(bad,o,state(bad==0 if eligible and o else None))])
 j=sum(allgood);clauses.append((j,n,state(Fraction(j,n)>=fraction(s['min_joint_conforming_fraction']) if eligible else None)))
 return clauses
class Tests(unittest.TestCase):
 def check(self,q):
  r=actual(q);self.assertEqual(r['request_sha256'],sha(canon(q)));self.assertEqual(r['before_stdout_sha256'],q['before']['stdout_sha256']);self.assertEqual(r['after_stdout_sha256'],q['after']['stdout_sha256'])
  states=('met','not_met','withheld');cm={x:dict.fromkeys(states,0) for x in states};sm={x:dict.fromkeys(states,0) for x in states}
  disp=lambda xs:'not_met' if 'not_met' in xs else 'withheld' if 'withheld' in xs else 'met'
  for m,p in zip(r['strata'],q['stratum_pairs']):
   a=q['before']['request'];b=q['after']['request'];aa=oracle(a,a['strata'][p['before_stratum_ordinal']-1]);bb=oracle(b,b['strata'][p['after_stratum_ordinal']-1])
   da,db=disp([a[2] for a in aa]),disp([b[2] for b in bb]);sm[da][db]+=1;self.assertEqual((m['before_state'],m['after_state']),(da,db))
   clauses=[c for x in m['columns'] for c in x['clauses']]+[m['joint_clause']]
   for x,(ln,ld,ls),(rn,rd,rs) in zip(clauses,aa,bb):
    self.assertEqual((x['before_numerator'],x['before_denominator'],x['before_state'],x['after_numerator'],x['after_denominator'],x['after_state']),(ln,ld,ls,rn,rd,rs))
    cm[ls][rs]+=1;self.assertEqual((x['numerator_delta'],x['denominator_delta']),(rn-ln,rd-ld))
    self.assertEqual(fraction(x['rate_delta']) if x['rate_delta'] else None,Fraction(rn,rd)-Fraction(ln,ld) if ld and rd else None)
  self.assertEqual(r['stratum_transition_matrix'],sm);self.assertEqual(r['clause_transition_matrix'],cm)
  return r
 def test_regression_and_recovery(self):
  r=self.check(sample());self.assertEqual(r['overall_transition'],'stable_not_met');self.assertEqual([x['transition'] for x in r['strata']],['definite_regression','definite_recovery']);self.assertNotIn(b'secret-x',canon(r))
 def test_withheld_not_regression(self):
  a=source([{'secret-x':1}]*2,[st([0,1],2)]);b=source([{'secret-x':1}],[st([0],2)]);r=self.check(pair(a,b));self.assertEqual(r['strata'][0]['transition'],'became_withheld_from_met');self.assertEqual(r['stratum_transition_matrix']['met']['not_met'],0)
  r=self.check(pair(b,a));self.assertEqual(r['strata'][0]['transition'],'newly_met')
 def test_same_count_changed_denominator(self):
  a=source([{'secret-x':1},{}],[st([0,1])]);b=source([{}],[st([0])]);r=self.check(pair(a,b));x=r['strata'][0]['columns'][0]['clauses'][0];self.assertEqual(x['numerator_delta'],0);self.assertEqual(x['denominator_delta'],-1);self.assertEqual(x['transition'],'definite_regression')
 def test_explicit_pair_reordering(self):
  q=sample();b=q['after']['request'];b['strata'].reverse();q['after']=bound(b);q['stratum_pairs']=[dict(before_stratum_ordinal=1,after_stratum_ordinal=2),dict(before_stratum_ordinal=2,after_stratum_ordinal=1)]
  r=self.check(q);self.assertEqual([x['transition'] for x in r['strata']],['definite_regression','definite_recovery'])
 def test_typed_unknown(self):
  a=source([{'secret-x':False},{'secret-x':0},{'secret-x':0.0},{'secret-x':None},{}],[st(list(range(5)))])
  b=source([{},{}],[st([0,1])]);r=self.check(pair(a,b));c=r['strata'][0]['columns'][0]['clauses'][2];self.assertEqual(c['transition'],'became_withheld_from_not_met');self.assertIsNone(c['rate_delta'])
 def test_refusal(self):
  q=sample()
  for f in [lambda z:z['before'].update(stdout_sha256='0'*64),lambda z:z['stratum_pairs'][1].update(after_stratum_ordinal=1),lambda z:z.update(stratum_pairs=z['stratum_pairs'][:1]),lambda z:z['stratum_pairs'][0].update(before_stratum_ordinal=True)]:
   x=copy.deepcopy(q);f(x);p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for f in [lambda z:z['columns'][0].update(max_null_fraction=fr(1,2)),lambda z:z['strata'][0].update(min_rows=2)]:
   x=copy.deepcopy(q);b=x['after']['request'];f(b);x['after']=bound(b);p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"a":NaN}'):
   p=call(ENTRY,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_seeded_and_boundary(self):
  rng=random.Random(617)
  for _ in range(8):
   arrays=[]
   for side in range(2):
    rows=[{'secret-x':rng.choice([0,False,None,0.0,''])} if rng.randrange(2) else {} for _ in range(8)]
    arrays.append(source(rows,[st([0,1,2,3]),st([4,5,6,7])]))
   self.check(pair(*arrays))
  q=source([{'secret-x':0}]*256,[st(list(range(256)))]);r=self.check(pair(q,q));self.assertEqual(r['overall_transition'],'stable_met')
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
