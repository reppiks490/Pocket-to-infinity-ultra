import copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'coverage_contract.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(q=None,raw=None,path=ENTRY):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=60)
def actual(q):
 p=call(q);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
def fr(n,d):return dict(numerator=n,denominator=d)
def rec(i,w,s):return dict(id=i,wave=w,eligible=s!='I',observed=s=='O')
def wc(w,reported=fr(1,2),minimum=1,observed=fr(1,2)):return dict(wave=w,min_reported_of_roster=reported,min_known_eligible_rows=minimum,min_observed_of_known_eligible=observed)
def st(ids,history=fr(1,2)):return dict(roster_ordinals=ids,min_complete_known_history_of_roster=history)
def sample(disjoint=False):
 roster=['private-a','private-b'];waves=['private-first','private-second'];records=[rec(roster[0],waves[0],'O'),rec(roster[1 if disjoint else 0],waves[1],'O')]
 return dict(roster=roster,waves=waves,selected_waves=waves,records=records,strata=[st([0,1])],wave_contracts=[wc(w) for w in waves])
def oracle(q):
 rd={(r['id'],r['wave']):'O' if r['observed'] else 'M' if r['eligible'] else 'I' for r in q['records']};out=[]
 for s in q['strata']:
  ids=[q['roster'][i] for i in s['roster_ordinals']];n=len(ids);states=[[rd.get((i,w),'U') for w in q['selected_waves']] for i in ids]
  known=sum('U' not in row for row in states);f=s['min_complete_known_history_of_roster'];hm=Fraction(known,n)>=Fraction(f['numerator'],f['denominator']) if n else None
  wave=[]
  for j,c in enumerate(q['wave_contracts']):
   counts={x:sum(row[j]==x for row in states) for x in 'OMIU'};reported=n-counts['U'];e=counts['O']+counts['M'];f=c['min_reported_of_roster'];rm=Fraction(reported,n)>=Fraction(f['numerator'],f['denominator']) if n else None
   f=c['min_observed_of_known_eligible'];om=Fraction(counts['O'],e)>=Fraction(f['numerator'],f['denominator']) if e>=c['min_known_eligible_rows'] else None
   wave.append((counts,reported,e,rm,om))
  out.append((n,known,hm,wave))
 return out
class Tests(unittest.TestCase):
 def check(self,q):
  r=actual(q);self.assertEqual(r['request_sha256'],sha(canon(q)))
  for s,(n,k,hm,waves) in zip(r['strata'],oracle(q)):
   self.assertEqual((s['roster_count'],s['complete_known_history_count'],s['complete_known_history_met']),(n,k,hm))
   for w,(c,reported,e,rm,om) in zip(s['waves'],waves):
    self.assertEqual((w['states'],w['reported_count'],w['known_eligible_count'],w['reported_met'],w['observed_met']),(dict(eligible_observed=c['O'],eligible_missing=c['M'],ineligible=c['I'],unknown=c['U']),reported,e,rm,om))
  return r
 def test_history_contract(self):
  a=self.check(sample());b=self.check(sample(True));self.assertEqual(a['overall_disposition'],'met');self.assertEqual(b['overall_disposition'],'not_met')
  self.assertEqual([w['reported_count'] for w in a['strata'][0]['waves']],[w['reported_count'] for w in b['strata'][0]['waves']]);self.assertNotIn(b'private-',canon(a))
 def test_zero_eligible(self):
  q=sample();q['records']=[rec(i,w,'I') for i in q['roster'] for w in q['waves']];a=self.check(q);self.assertEqual(a['overall_disposition'],'withheld')
  for w in a['strata'][0]['waves']:self.assertTrue(w['reported_met']);self.assertIsNone(w['observed_met']);self.assertIsNone(w['observed_rate'])
 def test_unknown_and_strata(self):
  q=sample();q['strata']=[st([0]),st([1]),st([])];q['records'].append(rec(q['roster'][1],q['waves'][1],'M'));q['wave_contracts'][1]['min_known_eligible_rows']=2
  a=self.check(q);self.assertEqual(a['strata'][1]['waves'][0]['states']['unknown'],1);self.assertEqual(a['strata'][1]['waves'][1]['states']['eligible_missing'],1);self.assertIsNone(a['strata'][0]['waves'][1]['observed_met']);self.assertEqual(a['strata'][2]['disposition'],'withheld')
 def test_unselected_never_reporting(self):
  q=sample();q['waves']=q['waves']+['private-third'];q['records'].append(rec(q['roster'][1],'private-third','I'));a=self.check(q);self.assertEqual(a['strata'][0]['never_reported_count'],0);self.assertEqual(a['strata'][0]['waves'][0]['states']['unknown'],1)
 def test_refusal(self):
  for f in [lambda q:q.update(strata=[st([0])]),lambda q:q.update(strata=[st([0,1]),st([1])]),lambda q:q['records'].append(q['records'][0]),lambda q:q['records'].append(rec('unknown-id',q['waves'][0],'O')),lambda q:q['wave_contracts'].reverse(),lambda q:q['wave_contracts'][0].update(min_known_eligible_rows=0),lambda q:q['wave_contracts'][0].update(min_reported_of_roster=fr(2,1)),lambda q:q['records'][0].update(eligible=False),lambda q:q['selected_waves'].reverse()]:
   q=sample();f(q);p=call(q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"a":1.0}'):
   p=call(raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_bounds_and_seeded(self):
  roster=[str(i) for i in range(256)];waves=['a','b'];q=dict(roster=roster,waves=waves,selected_waves=waves,records=[],strata=[st(list(range(256)))],wave_contracts=[wc(w) for w in waves]);self.check(q)
  q['roster'].append('256');q['strata'][0]['roster_ordinals'].append(256);p=call(q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  rng=random.Random(1206)
  for _ in range(10):
   roster=['a','b','c','d'];waves=['w1','w2','w3'];records=[rec(i,w,s) for i in roster for w in waves if (s:=rng.choice('OMIU'))!='U']
   q=dict(roster=roster,waves=waves,selected_waves=waves,records=records,strata=[st([0,2]),st([1,3])],wave_contracts=[wc(w,minimum=2) for w in waves]);self.check(q)
 def test_actual_hashes(self):
  q=sample();r=self.check(q)
  bq=dict(roster=q['roster'],waves=q['waves'],selected_waves=q['selected_waves'],records=q['records'])
  b=subprocess.run([sys.executable,'-B','-E','-s','-S','-m','portable_lattice.l12.balanced.balanced_panel'],cwd=ROOT,input=canon(bq),capture_output=True,timeout=40);self.assertEqual(b.returncode,0,b.stderr)
  a=call(dict(waves=q['waves'],records=q['records']),path=ROOT/'portable_lattice/l12/attrition.py');self.assertEqual(a.returncode,0)
  self.assertEqual(r['strata'][0]['balanced_receipt_sha256'],sha(canon(json.loads(b.stdout))));self.assertEqual(r['strata'][0]['attrition_receipt_sha256'],sha(canon(json.loads(a.stdout))))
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
