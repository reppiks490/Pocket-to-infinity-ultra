from pathlib import Path
import json,hashlib,subprocess,sys,copy
P=Path(__file__).resolve().parent;D=P.parents[2];H=P.parent/'shared-horizon-reporting-contract/horizon_contract.py';N=P.parent/'stratified-panel-coverage-contract/coverage_contract.py';O=P.parent/'panel-reporting-regression/panel_regression.py';S=D/'portable_lattice/l06/quality-contract-regression/regression.py';R=D/'portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py';T=D/'portable_lattice/l06/panel-observed-delivery-quality/delivery_quality.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p,q):
 z=subprocess.run([sys.executable,'-I','-B',str(p)],input=cj(q),capture_output=True,timeout=240);assert (z.returncode,z.stderr)==(0,b'');return dict(request=q,stdout_sha256=sha(z.stdout))
def fr(n,d):return dict(numerator=n,denominator=d)
def source(vectors,groups=None,waves=None,prefix='synthetic-member-'):
 waves=waves or ['w1','w2','w3'];roster=[prefix+str(i) for i in range(len(vectors))]
 records=[dict(id=pid,wave=w,eligible=z!='I',observed=z=='O') for pid,seq in zip(roster,vectors) for w,z in zip(waves,seq) if z!='U']
 return dict(roster=roster,waves=waves,records=records,strata=[dict(roster_ordinals=g,min_complete_known_history_of_roster=fr(0,1)) for g in (groups if groups is not None else [list(range(len(roster)))])])
def panel(src,selected):return dict(src,selected_waves=selected,wave_contracts=[dict(wave=w,min_reported_of_roster=fr(0,1),min_known_eligible_rows=1,min_observed_of_known_eligible=fr(0,1)) for w in selected])
def quality(rows,groups=None):return dict(rows=rows,columns=[dict(name='synthetic-field',max_absent_fraction=fr(1,1),max_null_fraction=fr(1,1),allowed_observed_types=['integer'])],strata=[dict(row_ordinals=g,min_rows=1,min_joint_conforming_fraction=fr(1,1)) for g in (groups if groups is not None else [list(range(len(rows)))])])
def reg(p,a,b,first):
 return bind(p,dict(before=bind(first,a),after=bind(first,b),stratum_pairs=[dict(before_stratum_ordinal=i+1,after_stratum_ordinal=i+1) for i in range(len(a['strata']))]))
def pairs(n):return [dict(quality_pair_ordinal=i+1,panel_pair_ordinal=i+1) for i in range(n)]
def links(xs):return [dict(flat_row_ordinal=i,panel_roster_ordinal=j) for i,j in enumerate(xs)]
def build(vectors,rows,link,groups=None,rowgroups=None,mp=None,horizon='left',delivery='before',waves=None,left=None,right=None,selected=None):
 src=source(vectors,groups,waves);w=src['waves'];left=left or w[:2];right=right or w[1:];p=dict(left=bind(N,panel(src,left)),right=bind(N,panel(src,right)),contract=dict(min_joint_known_count=1,min_joint_known_of_roster=fr(0,1),min_joint_all_observed_of_joint_known=fr(0,1)))
 selected_panel=p[horizon]['request'];other=panel(source(vectors,groups,waves,prefix='other-synthetic-'),selected_panel['selected_waves'])
 pa,pb=(selected_panel,other) if delivery=='before' else (other,selected_panel)
 qa=quality(rows,rowgroups);targetwave=selected or ('w2' if 'w2' in selected_panel['selected_waves'] else selected_panel['selected_waves'][0]);wi=selected_panel['selected_waves'].index(targetwave)+1
 t=dict(quality=reg(S,qa,qa,R),panel=reg(O,pa,pb,N),selected_wave_ordinal=wi,pair_map=mp or pairs(len(qa['strata'])),before_links=links(link),after_links=links(link),contract=dict(min_observed_count=1,min_delivered_rows=1,min_delivery_of_observed=fr(1,1),min_joint_conforming_of_observed=fr(1,1)))
 return dict(horizons=bind(H,p),delivery=bind(T,t),horizon_side=horizon,delivery_side=delivery)
import collections,tempfile,unittest
from fractions import Fraction
ENTRY=P/'horizon_delivery.py'
HIST=('all_observed','complete_known_not_all_observed','unknown_in_history')
DS=('observed_delivered_conforming','observed_delivered_nonconforming','observed_unreceived','selected_known_eligible_missing','selected_explicit_ineligible','selected_unreported_unknown')
def load(n):return json.loads((P/(n+'.json')).read_bytes())
def call(q,entry=ENTRY):return subprocess.run([sys.executable,'-I','-B',str(entry)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=300)
def oracle(q):
 p=q['horizons']['request'];t=q['delivery']['request'];n=p[q['horizon_side']]['request'];ds=q['delivery_side'];quality=t['quality']['request'][ds]['request'];selected=n['selected_waves'][t['selected_wave_ordinal']-1];u=set(p['left']['request']['selected_waves'])|set(p['right']['request']['selected_waves'])
 by={}
 for l in t[ds+'_links']:
  row=quality['rows'][l['flat_row_ordinal']];ok=all(s['name'] in row and row[s['name']] is not None and {bool:'boolean',int:'integer',float:'real',str:'string'}.get(type(row[s['name']])) in s['allowed_observed_types'] for s in quality['columns']);by[l['panel_roster_ordinal']]=ok
 out=[]
 for g in n['strata']:
  m=collections.Counter()
  for i in g['roster_ordinals']:
   pid=n['roster'][i];records={z['wave']:z for z in n['records'] if z['id']==pid}
   h=HIST[2] if not u<=set(records) else HIST[0] if all(records[w]['observed'] for w in u) else HIST[1]
   if selected not in records:d=DS[5]
   elif not records[selected]['eligible']:d=DS[4]
   elif not records[selected]['observed']:d=DS[3]
   elif i not in by:d=DS[2]
   else:d=DS[0] if by[i] else DS[1]
   m[h,d]+=1
  out.append({h:{d:m[h,d] for d in DS} for h in HIST})
 return out
def rat(a,b):
 if not b:return None
 v=Fraction(a,b);return fr(v.numerator,v.denominator)
def check(q):
 z=call(q);assert (z.returncode,z.stderr)==(0,b'');a=json.loads(z.stdout);assert a['request_sha256']==sha(cj(q)) and a['horizons_stdout_sha256']==q['horizons']['stdout_sha256'] and a['delivery_stdout_sha256']==q['delivery']['stdout_sha256']
 assert a['nominated_panel_stdout_sha256']==q['horizons']['request'][q['horizon_side']]['stdout_sha256']
 assert not any(t in z.stdout for t in (b'synthetic-member-',b'other-synthetic-',b'synthetic-field',b'panel_roster_ordinal',b'flat_row_ordinal'))
 expected=oracle(q);assert len(a['strata'])==len(expected)
 for x,y in zip(a['strata'],expected):
  assert x['history_delivery_matrix']==y
  assert len(x['descriptive_by_history'])==len(HIST)==3
  for h,v in zip(HIST,x['descriptive_by_history']):
   m=y[h];o=sum(m[d] for d in DS[:3]);d=m[DS[0]]+m[DS[1]]
   assert v==dict(history_class=h,roster_count=sum(m.values()),selected_explicit_observed=o,delivered=d,delivered_conforming=m[DS[0]],delivered_of_selected_observed=rat(d,o),conforming_of_delivered=rat(m[DS[0]],d))
 return a
class Tests(unittest.TestCase):
 def test_same_upstream_margins_moved_delivery(self):
  qa=load('all-observed-delivered');qb=load('unknown-history-delivered');a=check(qa);b=check(qb);x,y=a['strata'][0],b['strata'][0];self.assertEqual(qa['horizons'],qb['horizons']);self.assertEqual(x['history_counts'],y['history_counts']);self.assertEqual(x['delivery_counts'],y['delivery_counts']);self.assertEqual(a['original_selected_delivery_disposition'],b['original_selected_delivery_disposition']);self.assertEqual((x['history_delivery_matrix'][HIST[0]][DS[0]],y['history_delivery_matrix'][HIST[0]][DS[0]]),(1,0));self.assertEqual(y['history_delivery_matrix'][HIST[2]][DS[0]],1)
 def test_explicit_known_nonobserved(self):
  x=check(load('known-nonobserved'))['strata'][0];self.assertEqual([x['delivery_counts'][k] for k in DS],[1,1,1,1,1,1]);self.assertEqual(x['history_delivery_matrix'][HIST[1]][DS[0]],1);self.assertEqual(x['history_delivery_matrix'][HIST[0]][DS[1]],1)
 def test_after_right(self):
  a=check(load('after-right'));self.assertEqual((a['delivery_side'],a['horizon_side'],a['selected_wave_ordinal']),('after','right',1));self.assertEqual(a['strata'][0]['history_delivery_matrix'][HIST[2]][DS[0]],1)
 def test_empty(self):
  a=check(load('empty'));self.assertTrue(all(v['delivered_of_selected_observed'] is None and v['conforming_of_delivered'] is None for v in a['strata'][0]['descriptive_by_history']))
 def test_reordered_pair_mapping(self):
  a=check(load('reordered-strata'));self.assertEqual(len(a['strata']),2);self.assertEqual(a['strata'][0]['history_delivery_matrix'][HIST[0]][DS[1]],1);self.assertEqual(a['strata'][1]['history_delivery_matrix'][HIST[1]][DS[0]],1)
 def test_refusal_wrong_side_valid_receipt(self):
  q=load('all-observed-delivered')
  for f in (lambda z:z.update(horizon_side='right'),lambda z:z.update(delivery_side='after'),lambda z:z['horizons'].update(stdout_sha256='0'*64),lambda z:z['delivery'].update(stdout_sha256='0'*64),lambda z:z.update(delivery_side='unknown')):
   y=copy.deepcopy(q);f(y);z=call(y);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"INVALID_SHARED_HORIZON_DELIVERY"}\n'))
  # Both P and T receipts stay exact valid when only selected side is changed.
  self.assertEqual(bind(T,q['delivery']['request'])['stdout_sha256'],q['delivery']['stdout_sha256']);self.assertEqual(bind(H,q['horizons']['request'])['stdout_sha256'],q['horizons']['stdout_sha256'])
  for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff'):
   z=call(raw);self.assertEqual((z.returncode,z.stdout),(2,b''))
 def test_max_roster_waves_records_and_links(self):
  w=['w'+str(i) for i in range(16)];q=build(['O'*16]*256,[{'synthetic-field':i} for i in range(256)],list(range(256)),waves=w,left=w[:8],right=w[8:],selected=w[7])
  self.assertEqual(len(q['horizons']['request']['left']['request']['records']),4096);a=check(q);self.assertEqual(a['union_wave_count'],16);self.assertEqual(a['strata'][0]['history_delivery_matrix'][HIST[0]][DS[0]],256);self.assertEqual(a['strata'][0]['descriptive_by_history'][0]['conforming_of_delivered'],fr(1,1))
 def test_two_field_joint_quality(self):
  # Same chosen N envelope, actual T rebind with two nominal allowed-type columns.
  # One conforming, one absent second field, one null second field, one real
  # where integer required, and one Boolean where integer required.
  rows=[{'synthetic-field':1,'second-field':2},{'synthetic-field':1},{'synthetic-field':1,'second-field':None},{'synthetic-field':1,'second-field':2.0},{'synthetic-field':False,'second-field':2}]
  q=build(['OOO','OOO','OOU','IOM','OOU'],rows,list(range(5)));p=q['horizons']['request']['left'];t=q['delivery']['request'];x=quality(rows);x['columns'].append(dict(name='second-field',max_absent_fraction=fr(1,1),max_null_fraction=fr(1,1),allowed_observed_types=['integer']))
  t['quality']=reg(S,x,x,R);q['delivery']=bind(T,t);self.assertEqual(cj(p),cj(t['panel']['request']['before']))
  a=check(q);r=a['strata'][0];self.assertEqual(r['delivery_counts'][DS[0]],1);self.assertEqual(r['delivery_counts'][DS[1]],4)
  self.assertEqual(r['history_delivery_matrix'][HIST[0]][DS[0]],1);self.assertEqual(r['history_delivery_matrix'][HIST[0]][DS[1]],1);self.assertEqual(r['history_delivery_matrix'][HIST[1]][DS[1]],1);self.assertEqual(r['history_delivery_matrix'][HIST[2]][DS[1]],2)
 def test_pins(self):
  q=load('all-observed-delivered');pins=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);e=root/ENTRY.relative_to(D);e.parent.mkdir(parents=True);e.write_bytes(ENTRY.read_bytes());marker=root/'marker'
   for x in pins:
    p=root/x['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((D/x['path']).read_bytes())
   self.assertEqual(call(q,e).returncode,0)
   for x in pins:
    p=root/x['path'];b=p.read_bytes();c=('open('+repr(str(marker))+').close()\n').encode();p.write_bytes(c+b' '*(len(b)-len(c)));r=call(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.unlink();r=call(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(b)
if __name__=='__main__':unittest.main()
