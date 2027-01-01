from pathlib import Path
from fractions import Fraction
import copy,hashlib,json,subprocess,sys,tempfile,shutil,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'triple_reference.py'
C=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py'
J=ROOT/'portable_lattice/l12/three-wave-common-support/three_common.py'
E=ROOT/'portable_lattice/l20/compositional-acceptance-v2/slice-e7/slice_e7.py'
A=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py'
D=ROOT/'portable_lattice/l06/paired-outcome-denominators/denominators.py'
I=ROOT/'portable_lattice/l06/paired-discordance/discordance.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return hashlib.sha256(r.stdout).hexdigest()
def pair(groups,weights):
 a=dict(required_columns=[],candidates=[dict(column='left_outcome',cost=0),dict(column='right_outcome',cost=0)],strata=[dict(stratum_id=s,minimum_complete=0,rows=rows) for s,rows in groups])
 d=dict(frontier_request=a,frontier_stdout_sha256=digest(A,a),analyses=[dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')])
 i=dict(denominator_request=d,denominator_stdout_sha256=digest(D,d),weights=[dict(stratum_id=s,weight=w) for s,w in weights])
 return dict(request=i,stdout_sha256=digest(I,i))
def make(tr,groups,negative=False,fourth=False):
 ids=['synthetic-id-'+str(i).zfill(2) for i in range(len(tr))]
 waves=['w0','w1','w2']+(['w3'] if fourth else [])
 records=[dict(id=i,wave=w,eligible=x!='I',observed=x=='O') for i,v in zip(ids,tr) for w,x in zip(waves,v) if x!='U']
 c=dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=[]),targets=[dict(wave=w,mode='repeat',measure='eligible_count',op='==' if negative and j==0 else '>=',value='65' if negative and j==0 else '0') for j,w in enumerate(waves)])
 j=dict(joint_request=c,joint_stdout_sha256=digest(C,c),target_indices=[0,1,2])
 e=dict(panel_request=j,panel_stdout_sha256=digest(J,j),compatibility={'mode':'fully_reported_three_wave_common_to_adjacent_pairs'},ordinary_pairs=None)
 selected={i for i,v in enumerate(tr) if all(x!='I' for x in v[:3])}
 def rows(indices,k):return [dict(left_outcome=tr[i][k]=='O',right_outcome=tr[i][k+1]=='O') for i in sorted(set(indices)&selected)]
 w=None
 if selected and not negative and not fourth and not any('U' in v for v in tr):
  e['ordinary_pairs']=[pair([('triple_common',rows(range(len(tr)),k))],[('triple_common',1)]) for k in (0,1)]
  w=[pair([(s,rows(indices,k)) for s,indices,_ in groups],[(s,weight) for s,_,weight in groups]) for k in (0,1)]
 return dict(e7_request=e,e7_stdout_sha256=digest(E,e),strata=[dict(stratum_id=s,roster_ids=[ids[i] for i in indices],weight=weight) for s,indices,weight in groups],weighted_pairs=w)
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);self.assertNotIn(b'synthetic-id-',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_cancellation_weights(self):
  a=self.good(make(['OMO','MOM'],[('a',[0],3),('b',[1],1)]))
  b=self.good(make(['OMO','MOM'],[('a',[0],1),('b',[1],3)]))
  self.assertEqual(a['pooled_pairs'],b['pooled_pairs'])
  self.assertEqual([x['signed_difference'] for x in a['pooled_pairs']],['0','0'])
  self.assertEqual(a['weighted_adjacent_signed_differences'],['-1/2','1/2'])
  self.assertEqual(b['weighted_adjacent_signed_differences'],['1/2','-1/2'])
  self.assertEqual(a['weighted_endpoint_signed_difference'],'0')
  self.assertEqual(b['weighted_endpoint_signed_difference'],'0')
 def test_empty_and_zero_weight(self):
  a=self.good(make(['OMO','OOI'],[('a',[0],1),('b',[1],1)]))
  b=self.good(make(['OMO','OOI'],[('a',[0],1),('b',[1],0)]))
  self.assertEqual(a['common_eligible_count'],1);self.assertEqual(a['pooled_pairs'],b['pooled_pairs'])
  self.assertEqual(a['triple_mask_counts'],[0,0,0,0,0,1,0,0])
  self.assertIsNone(a['weighted_wave_rates']);self.assertEqual(b['weighted_wave_rates'],['1','0','1'])
 def test_withheld(self):
  for tr,kw,why in [(['UOO'],{},'withheld_unknown_selected_cells'),(['III'],{},'withheld_zero_triple_common'),(['OOO'],{'negative':True},'withheld_original_conjunction'),(['OOOO'],{'fourth':True},'withheld_nonmatching_three_wave_model')]:
   a=self.good(make(tr,[('a',[0],1)],**kw));self.assertEqual(a['classification'],why);self.assertFalse(a['weighted_consumer_invoked']);self.assertIsNone(a['weighted_wave_rates'])
 def test_rebound_and_membership(self):
  q=make(['OMO','MOM'],[('a',[0],3),('b',[1],1)])
  for mut in ['duplicate','omit','stale','reversed','weight','bool']:
   z=copy.deepcopy(q)
   if mut=='duplicate':z['strata'][1]['roster_ids']+=z['strata'][0]['roster_ids']
   if mut=='omit':z['strata'][1]['roster_ids']=[]
   if mut=='stale':z['weighted_pairs'][0]['stdout_sha256']='0'*64
   if mut=='reversed':z['weighted_pairs'].reverse()
   if mut=='weight':z['strata'][0]['weight']=4
   if mut=='bool':z['strata'][0]['weight']=True
   self.bad(z)
  self.bad(b'{"e7_request":{},"e7_request":{}}')
 def test_exact_oracle_and_cap(self):
  tr=['OOO','OOM','OMO','OMM','MOO','MOM','MMO','MMM']*8
  gs=[('x',list(range(32)),3),('y',list(range(32,64)),4)]
  r=self.good(make(tr,gs))
  self.assertEqual(r['common_eligible_count'],64)
  self.assertEqual(r['triple_mask_counts'],[sum(sum(2**k for k,b in enumerate(t) if b=='O')==j for t in tr) for j in range(8)])
  rates=[sum(Fraction(w*sum(tr[i][k]=='O' for i in inds),len(inds)*7) for _,inds,w in gs) for k in range(3)]
  self.assertEqual(r['weighted_wave_rates'],list(map(str,rates)))
  self.assertEqual(r['weighted_adjacent_signed_differences'],[str(rates[i+1]-rates[i]) for i in (0,1)])
  self.assertEqual(r['weighted_endpoint_signed_difference'],str(rates[-1]-rates[0]))
 def test_dependency(self):
  q=make(['OMO'],[('a',[0],1)])
  self.good(q)
  ds=json.loads((P/'SOURCE_PINS.json').read_text())['files']
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for d in ds:
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   for d in ds:
    x=root/d['path'];b=x.read_bytes();mark=root/'marker'
    marker=('open('+repr(str(mark))+').close()\n').encode();x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(mark.exists());x.write_bytes(b)
   self.assertEqual(call(cli,q).returncode,0)
if __name__=='__main__':unittest.main()
