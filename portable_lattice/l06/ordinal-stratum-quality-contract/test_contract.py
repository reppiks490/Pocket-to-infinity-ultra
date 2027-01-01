import copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'quality_contract.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(q=None,raw=None,path=ENTRY):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=40)
def actual(q):
 p=call(q);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
def fr(a,b):return dict(numerator=a,denominator=b)
def col(name,absent=fr(1,2),null=fr(0,1),types=['integer']):return dict(name=name,max_absent_fraction=absent,max_null_fraction=null,allowed_observed_types=types)
def strata(ids,minimum=1,joint=fr(1,2)):return dict(row_ordinals=ids,min_rows=minimum,min_joint_conforming_fraction=joint)
def sample():return dict(rows=[{'secret-x':1},{},{'secret-x':1},{'secret-x':None}],columns=[col('secret-x')],strata=[strata([0,1]),strata([2,3])])
def oracle(q):
 out=[]
 for s in q['strata']:
  rows=[q['rows'][i] for i in s['row_ordinals']];n=len(rows);enough=n>=s['min_rows'];states=[];good=[]
  for c in q['columns']:
   name=c['name'];vals=[r.get(name) for r in rows if name in r]
   types=dict.fromkeys(['boolean','integer','real','string'],0)
   for x in vals:
    if x is not None:types[{bool:'boolean',int:'integer',float:'real',str:'string'}[type(x)]]+=1
   a=n-len(vals);z=sum(x is None for x in vals);bad=sum(v for k,v in types.items() if k not in c['allowed_observed_types'])
   f=lambda v,k:Fraction(v,n)<=Fraction(c[k]['numerator'],c[k]['denominator']) if enough else None
   states.append((a,z,types,bad,f(a,'max_absent_fraction'),f(z,'max_null_fraction'),bad==0 if enough and sum(types.values()) else None))
   good.append({i for i,r in enumerate(rows) if name in r and r[name] is not None and {bool:'boolean',int:'integer',float:'real',str:'string'}[type(r[name])] in c['allowed_observed_types']})
  joint=len(set.intersection(*good));j=s['min_joint_conforming_fraction'];met=Fraction(joint,n)>=Fraction(j['numerator'],j['denominator']) if enough else None
  out.append((n,states,joint,met))
 return out
class Tests(unittest.TestCase):
 def check(self,q):
  r=actual(q);self.assertEqual(r['request_sha256'],sha(canon(q)));self.assertEqual(len(r['strata']),len(q['strata']))
  for a,(n,states,joint,met) in zip(r['strata'],oracle(q)):
   self.assertEqual((a['row_count'],a['joint_conforming_rows'],a['joint_conforming_met']),(n,joint,met))
   for c,s in zip(a['columns'],states):self.assertEqual((c['absent'],c['null'],c['observed_types'],c['disallowed_observed'],c['absent_met'],c['null_met'],c['type_met']),s)
  return r
 def test_absent_vs_null(self):
  r=self.check(sample());self.assertEqual([a['disposition'] for a in r['strata']],['met','not_met']);self.assertEqual(r['overall_disposition'],'not_met');self.assertNotIn(b'secret-x',canon(r))
 def test_types(self):
  q=dict(rows=[{'x':False},{'x':0},{'x':0.0},{'x':-0.0},{'x':''},{'x':None},{}],columns=[col('x',fr(1,7),fr(1,7),['integer','boolean','string'])],strata=[strata(list(range(7)),joint=fr(3,7))])
  r=self.check(q);c=r['strata'][0]['columns'][0];self.assertEqual(c['observed_types'],dict(boolean=1,integer=1,real=2,string=1));self.assertEqual(c['disallowed_observed'],2);self.assertFalse(c['type_met'])
 def test_joint(self):
  q=dict(rows=[{'x':1},{'y':1},{'x':1,'y':1},{}],columns=[col('x'),col('y')],strata=[strata([0,1]),strata([2,3])]);r=self.check(q);self.assertEqual([s['joint_conforming_rows'] for s in r['strata']],[0,1]);self.assertEqual([s['disposition'] for s in r['strata']],['not_met','met'])
 def test_withheld(self):
  q=dict(rows=[{'x':1}],columns=[col('x')],strata=[strata([0],minimum=2),strata([],minimum=1)])
  r=self.check(q);self.assertEqual(r['overall_disposition'],'withheld');self.assertEqual([a['disposition'] for a in r['strata']],['withheld','withheld']);self.assertIsNone(r['strata'][1]['columns'][0]['observed_rate'])
  q=dict(rows=[{}],columns=[col('x',fr(1,1),fr(1,1))],strata=[strata([0],joint=fr(0,1))]);r=self.check(q);self.assertIsNone(r['strata'][0]['columns'][0]['type_met']);self.assertEqual(r['overall_disposition'],'withheld')
 def test_refusals(self):
  for fn in [lambda z:z['strata'][1].update(row_ordinals=[1,2]),lambda z:z['strata'][1].update(row_ordinals=[2]),lambda z:z['strata'][1].update(row_ordinals=[2,True]),lambda z:z['columns'][0].update(max_absent_fraction=fr(2,1)),lambda z:z['columns'][0].update(allowed_observed_types=['integer','integer']),lambda z:z['strata'][0].update(min_rows=0),lambda z:z['rows'][0].update(extra={'nested':1}),lambda z:z['strata'][0].update(min_joint_conforming_fraction=fr(0,0))]:
   q=sample();fn(q);p=call(q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"a":NaN}'):
   p=call(raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_cap_and_seeded(self):
  q=dict(rows=[{'x':0}]*256,columns=[col('x')],strata=[strata(list(range(256)))]);self.check(q)
  q['rows'].append({'x':1});q['strata'][0]['row_ordinals'].append(256);p=call(q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  rng=random.Random(613)
  for _ in range(16):
   rows=[{k:rng.choice([0,False,None,0.0,'']) for k in ('x','y') if rng.randrange(2)} for _ in range(9)]
   q=dict(rows=rows,columns=[col('x'),col('y',fr(1,3),fr(1,3),['boolean','real'])],strata=[strata([0,1,2]),strata([3,4,5],minimum=4),strata([6,7,8])]);self.check(q)
 def test_actual_receipt_hashes(self):
  q=sample();r=self.check(q);M=ROOT/'portable_lattice/l06/missingness.py';L=ROOT/'portable_lattice/l01/schema_drift.py';names=[c['name'] for c in q['columns']]
  for spec,s in zip(q['strata'],r['strata']):
   rows=[q['rows'][i] for i in spec['row_ordinals']];a=call(dict(rows=rows,columns=names),path=M);self.assertEqual(a.returncode,0)
   proj=[{f'f{k}':x[n] for k,n in enumerate(names) if n in x} for x in rows];b=call(dict(before=[],after=proj),path=L);self.assertEqual(b.returncode,0)
   self.assertEqual(s['missingness_receipt_sha256'],sha(canon(json.loads(a.stdout))));self.assertEqual(s['schema_profile_receipt_sha256'],sha(canon(json.loads(b.stdout))))
 def test_pins(self):
  q=sample();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for row in pins:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    (d/row['path']).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=call(q,path=d/ENTRY.relative_to(ROOT));self.assertEqual((p.returncode,p.stdout),(2,b''));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
