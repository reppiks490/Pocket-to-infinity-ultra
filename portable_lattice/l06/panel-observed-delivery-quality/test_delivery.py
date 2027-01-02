import copy,functools,hashlib,json,random,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'delivery_quality.py'
S=ROOT/'portable_lattice/l06/quality-contract-regression/regression.py';R=ROOT/'portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py';O=ROOT/'portable_lattice/l12/panel-reporting-regression/panel_regression.py';N=ROOT/'portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q) if raw is None else raw,capture_output=True,timeout=240)
def bound(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return dict(request=q,stdout_sha256=sha(r.stdout))
def actual(q):
 r=call(ENTRY,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def fr(n,d):return dict(numerator=n,denominator=d)
def frac(v):return Fraction(v['numerator'],v['denominator'])
def quality(rows,groups=None,minimum=1):
 return dict(rows=rows,columns=[dict(name='secret-a',max_absent_fraction=fr(1,1),max_null_fraction=fr(1,1),allowed_observed_types=['integer'])],strata=[dict(row_ordinals=g,min_rows=minimum,min_joint_conforming_fraction=fr(1,1)) for g in (groups if groups is not None else [list(range(len(rows)))])])
def panel(prefix,states,groups=None,minimum=1):
 roster=[prefix+str(i) for i in range(len(states))];waves=['secret-wave']
 return dict(roster=roster,waves=waves,selected_waves=waves,records=[dict(id=pid,wave=waves[0],eligible=z!='I',observed=z=='O') for pid,z in zip(roster,states) if z!='U'],
  strata=[dict(roster_ordinals=g,min_complete_known_history_of_roster=fr(0,1)) for g in (groups if groups is not None else [list(range(len(states)))])],
  wave_contracts=[dict(wave=waves[0],min_reported_of_roster=fr(0,1),min_known_eligible_rows=minimum,min_observed_of_known_eligible=fr(0,1))])
def reg(p,a,b,first,B):
 pairs=B or [dict(before_stratum_ordinal=i+1,after_stratum_ordinal=i+1) for i in range(len(a['strata']))]
 return bound(p,dict(before=bound(first,a),after=bound(first,b),stratum_pairs=pairs))
def policy(minobs=1,mindelivery=1,delivery=fr(1,1),quality=fr(1,1)):return dict(min_observed_count=minobs,min_delivered_rows=mindelivery,min_delivery_of_observed=delivery,min_joint_conforming_of_observed=quality)
def links(seq):return [dict(flat_row_ordinal=i,panel_roster_ordinal=j) for i,j in enumerate(seq)]
def build(qa,qb,pa,pb,bl,al,c=None,s_pairs=None,o_pairs=None,pair_map=None):
 return dict(quality=reg(S,qa,qb,R,s_pairs),panel=reg(O,pa,pb,N,o_pairs),selected_wave_ordinal=1,
    pair_map=pair_map or [dict(quality_pair_ordinal=i+1,panel_pair_ordinal=i+1) for i in range(len(qa['strata']))],before_links=links(bl),after_links=links(al),contract=c or policy())
@functools.lru_cache(None)
def sample():
 row=[{'secret-a':1},{'secret-a':2}]
 return build(quality(row),quality(row),panel('before-secret-','OOMM'),panel('after-secret-','OOOOMMMM'),[0,1],[0,1])
def oracle(q,label,mp):
 a=q['quality']['request'];b=q['panel']['request'];qa=a[label]['request'];pa=b[label]['request'];sp=a['stratum_pairs'][mp['quality_pair_ordinal']-1][label+'_stratum_ordinal'];op=b['stratum_pairs'][mp['panel_pair_ordinal']-1][label+'_stratum_ordinal']
 flat=qa['strata'][sp-1]['row_ordinals'];roster=pa['strata'][op-1]['roster_ordinals'];w=pa['selected_waves'][q['selected_wave_ordinal']-1]
 rd={(x['id'],x['wave']):x for x in pa['records']};people=[rd.get((pa['roster'][j],w)) for j in roster];E=sum(x is not None and x['eligible'] for x in people);O=sum(x is not None and x['observed'] for x in people)
 D=len(flat);Q=0
 for i in flat:
  row=qa['rows'][i];Q+=all(x['name'] in row and row[x['name']] is not None and {bool:'boolean',int:'integer',float:'real',str:'string'}[type(row[x['name']])] in x['allowed_observed_types'] for x in qa['columns'])
 return E,O,D,Q
class Tests(unittest.TestCase):
 def check(self,q):
  r=actual(q);self.assertEqual(r['request_sha256'],sha(canon(q)));self.assertEqual(r['quality_stdout_sha256'],q['quality']['stdout_sha256']);self.assertEqual(r['panel_stdout_sha256'],q['panel']['stdout_sha256'])
  for m,p in zip(r['pairs'],q['pair_map']):
   for label in ('before','after'):
    e,o,d,k=oracle(q,label,p);v=m[label];self.assertEqual((v['known_eligible'],v['observed'],v['delivered'],v['joint_conforming']),(e,o,d,k));self.assertEqual(v['unreceived_observed'],o-d);self.assertEqual(v['quality_lower_count'],k);self.assertEqual(v['quality_ceiling_count'],k+o-d)
    self.assertEqual(frac(v['verified_quality_lower']) if v['verified_quality_lower'] else None,Fraction(k,o) if o else None)
    self.assertEqual(frac(v['verified_quality_ceiling']) if v['verified_quality_ceiling'] else None,Fraction(k+o-d,o) if o else None)
    c=q['contract']
    ds='withheld' if o<c['min_observed_count'] else 'met' if Fraction(d,o)>=frac(c['min_delivery_of_observed']) else 'not_met'
    qs='withheld' if o<c['min_observed_count'] or d<c['min_delivered_rows'] else 'met' if Fraction(k,o)>=frac(c['min_joint_conforming_of_observed']) else 'not_met' if Fraction(k+o-d,o)<frac(c['min_joint_conforming_of_observed']) else 'withheld'
    self.assertEqual((v['delivery_state'],v['quality_state']),(ds,qs))
  return r
 def test_equal_rates_support_gap(self):
  r=self.check(copy.deepcopy(sample()));p=r['pairs'][0];self.assertEqual(p['before']['observed_of_known_eligible'],p['after']['observed_of_known_eligible']);self.assertEqual(p['before']['conditional_quality'],p['after']['conditional_quality'])
  self.assertEqual((p['before']['delivered_of_observed'],p['after']['delivered_of_observed']),(fr(1,1),fr(1,2)));self.assertEqual(p['delivery_transition'],'definite_regression');self.assertEqual(p['quality_transition'],'became_withheld_from_met');self.assertNotIn(b'secret-',canon(r))
 def test_ceiling_failure(self):
  row=[{'secret-a':1},{'secret-a':2}];bad=[{'secret-a':1},{}];q=build(quality(row),quality(bad),panel('a-','OOMM'),panel('b-','OOOOMMMM'),[0,1],[0,1]);r=self.check(q);p=r['pairs'][0];self.assertEqual(p['after']['quality_ceiling_count'],3);self.assertEqual(p['quality_transition'],'definite_regression')
 def test_zero_delivery_observed(self):
  q=build(quality([]),quality([]),panel('a-','II'),panel('b-','OO'),[],[]);r=self.check(q);p=r['pairs'][0];self.assertEqual(p['before']['delivery_state'],'withheld');self.assertEqual(p['after']['delivery_state'],'not_met');self.assertEqual(p['after']['quality_state'],'withheld');self.assertIsNone(p['after']['conditional_quality'])
 def test_links_refusals(self):
  for f in [lambda z:z['after_links'][1].update(panel_roster_ordinal=0),lambda z:z['after_links'][1].update(panel_roster_ordinal=4),lambda z:z['after_links'].pop(),lambda z:z['before_links'][0].update(flat_row_ordinal=True),lambda z:z.update(selected_wave_ordinal=2),lambda z:z['quality'].update(stdout_sha256='0'*64),lambda z:z['pair_map'][0].update(panel_pair_ordinal=2)]:
   q=copy.deepcopy(sample());f(q);p=call(ENTRY,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  q=build(quality([{'secret-a':1},{'secret-a':1}],[[0],[1]]),quality([{'secret-a':1},{'secret-a':1}],[[0],[1]]),panel('a-','OO',[[0],[1]]),panel('b-','OO',[[0],[1]]),[0,1],[0,1]);q['after_links']=links([1,0]);p=call(ENTRY,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  q=build(quality([{'secret-a':1}]),quality([{'secret-a':1}]),panel('a-','OI'),panel('b-','OU'),[0],[0])
  for label in ('before','after'):
   x=copy.deepcopy(q);x[label+'_links'][0]['panel_roster_ordinal']=1;p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_explicit_reordered_pairs(self):
  rows=[{'secret-a':1},{'secret-a':False}];a=quality(rows,[[0],[1]]);b=quality(rows,[[0],[1]])
  pa=panel('a-','OO',[[1],[0]]);pb=panel('b-','OO',[[1],[0]])
  q=build(a,b,pa,pb,[0,1],[0,1],pair_map=[dict(quality_pair_ordinal=1,panel_pair_ordinal=2),dict(quality_pair_ordinal=2,panel_pair_ordinal=1)]);r=self.check(q);self.assertEqual(len(r['pairs']),2)
 def test_floors_and_original_status(self):
  row=[{'secret-a':1}];q=build(quality(row,minimum=2),quality(row,minimum=2),panel('a-','OO',minimum=3),panel('b-','OO',minimum=3),[0],[0],policy(minobs=3,mindelivery=2))
  r=self.check(q);p=r['pairs'][0];self.assertEqual(p['before']['quality_state'],'withheld');self.assertEqual(p['before']['original_quality_joint_state'],'withheld');self.assertEqual(p['before']['original_panel_observation_state'],'withheld')
  q['contract']=policy(minobs=1,mindelivery=2);r=self.check(q);p=r['pairs'][0];self.assertEqual(p['before']['delivery_state'],'not_met');self.assertEqual(p['before']['quality_withheld_reason'],'below_minimum_delivered')
 def test_seeded_and_bound(self):
  rng=random.Random(610)
  for _ in range(3):
   aa=[{'secret-a':rng.choice([0,False,None,0.0])} for _ in range(2)];bb=[{'secret-a':rng.choice([0,False,None,0.0])} for _ in range(3)]
   q=build(quality(aa),quality(bb),panel('a-','OOOM'),panel('b-','OOOOM'),[1,0],[0,2,3],policy());self.check(q)
  rows=[{'secret-a':0}]*256;qa=quality(rows);pa=panel('cap-a-','O'*256);pb=panel('cap-b-','O'*256)
  q=build(qa,qa,pa,pb,list(range(256)),list(range(256)));r=self.check(q);self.assertEqual(r['pairs'][0]['before']['delivered'],256)
  q['after_links'].append(dict(flat_row_ordinal=256,panel_roster_ordinal=256));p=call(ENTRY,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"a":NaN}'):
   p=call(ENTRY,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_selected_second_wave_only(self):
  # Each independently supplied side has one member observed only at
  # wave 1, and another observed only at wave 2. A valid link must
  # address the actual selected-wave observed member, not prior wave.
  def two(prefix):
   q=panel(prefix,'OU');q['waves']=['secret-wave','secret-wave-2'];q['selected_waves']=list(q['waves'])
   q['records'].append(dict(id=q['roster'][1],wave=q['waves'][1],eligible=True,observed=True))
   q['wave_contracts']=[q['wave_contracts'][0],dict(wave=q['waves'][1],min_reported_of_roster=fr(0,1),min_known_eligible_rows=1,min_observed_of_known_eligible=fr(0,1))]
   return q
  row=quality([{'secret-a':1}]);q=build(row,row,two('a-'),two('b-'),[1],[1]);q['selected_wave_ordinal']=2
  r=self.check(q);self.assertEqual(r['selected_wave_ordinal'],2);self.assertEqual(r['pairs'][0]['before']['observed'],1);self.assertEqual(r['pairs'][0]['before']['delivered'],1);self.assertEqual(r['pairs'][0]['before']['quality_state'],'met')
  for label in ('before','after'):
   x=copy.deepcopy(q);x[label+'_links'][0]['panel_roster_ordinal']=0;p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"INVALID_PANEL_DELIVERY_QUALITY"}\n'))
  x=copy.deepcopy(q);x['selected_wave_ordinal']=1;p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_pins(self):
  q=copy.deepcopy(sample());pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for row in pins:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    (d/row['path']).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
