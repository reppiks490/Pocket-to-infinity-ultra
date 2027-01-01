import copy,hashlib,json,shutil,subprocess,sys,tempfile,unittest
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];L=P.parent;CLI=P/'refinement_seams.py'
C=L/'dependence-frontier/group_frontier.py';E=L/'version-frontier-delta/version_frontier_delta.py';FPROD=L/'paired-group-survival/paired_group_survival.py';H=L/'named-pair-support/named.py';I=L/'named-query-coexistence/coexistence.py';K=L/'named-interval-containment/containment.py';PR=L/'named-window-partition/partition.py';M=L/'cross-context-named-support/cross_context.py';N=L/'common-support-continuity-contract/continuity.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=360)
def receipt(p,q,lf=True):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr)
 assert canon(json.loads(r.stdout))+b'\n'==r.stdout
 return sha(r.stdout if lf else r.stdout[:-1])
def iv(a,b,lc=True,uc=True):return dict(lower=str(a),upper=str(b),lower_closed=lc,upper_closed=uc)
def context(day,bounds,base,windows,groups):
 v={}
 for side in ('old','new'):
  claims=[];sg=[]
  for j,(a,b) in enumerate(bounds):
   sid='synthetic-source-'+str(j);gid='group-'+str(groups[j])
   claims.append(dict(lower=str(a),upper=str(b),measurement_id='m',revision_id=side,source_id=sid,unit='u',window_start=f'2026-01-{day:02d}T00:00:00Z',window_end=f'2026-01-{day:02d}T00:01:00Z'))
   sg.append(dict(source_id=sid,dependence_group_id=gid))
  r=dict(claims=claims,group_id=side,source_groups=sg);v[side]=dict(frontier_request=r,receipt_sha256=receipt(C,r,False),scenario_revision_id=side)
 v['target_k']='2';f=dict(version_request=v,version_receipt_sha256=receipt(E,v,False),group_pairs=[dict(old_group_id='group-'+str(j),new_group_id='group-'+str(j)) for j in sorted(set(groups))])
 h=dict(paired=f,paired_sha256=receipt(FPROD,f,False),queries=[dict(name=name,pairs=[f['group_pairs'][j]]) for j,name in enumerate(('A','B'))])
 i=dict(named_request=h,named_receipt_sha256=receipt(H,h,False),query_names=['A','B']);ih=receipt(I,i);bq=dict(coexistence_request=i,coexistence_stdout_sha256=ih,interval=base)
 k=dict(base_request=bq,base_stdout_sha256=receipt(K,bq),windows=[])
 return rewindow(k,windows)
def rewindow(k,windows):
 k=copy.deepcopy(k);k['windows']=[]
 for w in windows:
  q=dict(k['base_request'],interval=w);k['windows'].append(dict(interval=w,containment_stdout_sha256=receipt(K,q)))
 return dict(request=k,stdout_sha256=receipt(PR,k))
def pair(case='gap',boundary=True,queries=None,extra=None):
 base=iv(0,4);windows=[base]
 bounds=[(0,1),(3,4)];groups=[0,0]
 if case=='supported':bounds.append((2,2));groups.append(0)
 bounds=bounds+bounds+[(0,4)];groups=groups+[1]*len(groups)+[2]
 if case=='unavailable':base=iv(-1,4);windows=[base]
 l=context(1,bounds,base,windows,groups);r=context(2,bounds,base,windows,groups)
 m=dict(left=l,right=r,query_correspondence=[dict(left_name=x,right_name=x) for x in ('A','B')])
 extra=extra if extra is not None else iv(0,2,True,boundary) if case!='unavailable' else iv(-1,-1)
 f=dict(left=rewindow(l['request'],windows+[extra]),right=rewindow(r['request'],windows+[extra]),query_correspondence=m['query_correspondence'])
 policy=dict(minimum_common_supported_fraction='0',maximum_gap_component_width='1',maximum_gap_singletons=1,maximum_unavailable_fraction='1',maximum_unavailable_singletons=1,zero_width_mode='point_only')
 def bind(c,ms):
  q=dict(comparison_request=c,comparison_stdout_sha256=receipt(M,c),required_masks=ms,required_queries=queries or ['all_nominated'],policy=policy)
  return dict(request=q,stdout_sha256=receipt(N,q))
 return dict(coarse=bind(m,[1]),fine=bind(f,[1,3]),coarse_to_fine=[0])
def good(q):
 r=call(CLI,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr);assert b'synthetic-source' not in r.stdout and b'group-' not in r.stdout
 a=json.loads(r.stdout);assert a['input_sha256']==sha(canon(q));return a
class Tests(unittest.TestCase):
 def test_reporting_cut_not_gap_split(self):
  a=good(pair());r=a['requirements'][0];g=r['states']['gap'];self.assertEqual((g['coarse_components'],g['fine_fragments'],g['seam_joins']),(1,2,1));self.assertEqual((g['coarse_maximum_component_width'],g['maximum_fine_fragment_width']),('2','1'));self.assertEqual(r['coarse_status'],'fail');self.assertEqual([x['status'] for x in r['fine_reports']],['pass','pass'])
 def test_supported_singleton_real_split(self):
  a=good(pair('supported'));g=a['requirements'][0]['states']['gap'];self.assertEqual((g['coarse_components'],g['fine_fragments'],g['seam_joins']),(2,2,0));self.assertEqual(g['coarse_maximum_component_width'],'1')
 def test_boundary_closure_and_unavailable(self):
  a=good(pair(boundary=False));g=a['requirements'][0]['states']['gap'];self.assertEqual((g['coarse_components'],g['fine_fragments'],g['seam_joins']),(1,2,1))
  a=good(pair('unavailable'));r=a['requirements'][0];self.assertEqual(r['states']['unavailable']['coarse_coordinate_width'],'1');self.assertEqual(r['states']['gap']['coarse_coordinate_width'],'2');self.assertEqual(r['states']['gap']['seam_joins'],0)
 def test_empty_fiber_and_query_coverage(self):
  q=pair(extra=iv(0,4),queries=[0,1,'all_nominated']);a=good(q);self.assertEqual(len(a['requirements']),3)
  for r in a['requirements']:
   self.assertEqual(r['empty_fine_masks'],[1]);self.assertEqual(r['states']['gap']['seam_joins'],0)
 def test_refusals(self):
  q=pair()
  for fn in [lambda x:x.update(coarse_to_fine=[1]),lambda x:x.update(coarse_to_fine=[True]),lambda x:x['fine'].update(stdout_sha256='0'*64),lambda x:x['fine']['request'].update(required_masks=[3]),lambda x:x['fine']['request'].update(required_queries=[0])]:
   z=copy.deepcopy(q);fn(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  # Valid freshly rebound fine receipt, but the coarse interval closure differs.
  z=copy.deepcopy(q);fq=z['fine']['request'];fm=fq['comparison_request']
  for side in ('left','right'):
   k=fm[side]['request'];ws=[copy.deepcopy(w['interval']) for w in k['windows']];ws[0]['upper_closed']=False;fm[side]=rewindow(k,ws)
  fq['comparison_stdout_sha256']=receipt(M,fm);z['fine']['stdout_sha256']=receipt(N,fq)
  r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  self.assertEqual(call(CLI,b'{"x":1,"x":2}').returncode,2)
 def test_max_permuted_injection_complement(self):
  q=json.loads((P/'cut.json').read_bytes());cr=q['coarse']['request'];fr=q['fine']['request'];cm=cr['comparison_request'];fm=fr['comparison_request']
  coarse=[iv(0,1),iv(2,3),iv(2,2)];fine=[iv(1,3),coarse[2],coarse[0],coarse[1]];inj=[2,3,1]
  for side in ('left','right'):
   k=cm[side]['request'];cm[side]=rewindow(k,coarse);fm[side]=rewindow(k,fine)
  for req,model,ms,side in ((cr,cm,list(range(8)),'coarse'),(fr,fm,list(range(16)),'fine')):
   req['required_masks']=ms;req['comparison_stdout_sha256']=receipt(M,model);q[side]['stdout_sha256']=receipt(N,req)
  q['coarse_to_fine']=inj;a=good(q);self.assertEqual((a['coarse_window_count'],a['fine_window_count'],len(a['requirements'])),(3,4,8))
  def project(x):return sum((1<<j) for j,i in enumerate(inj) if x&(1<<i))
  seen=set()
  for x in a['requirements']:
   m=x['coarse_mask'];fs=[f['mask'] for f in x['fine_reports']];self.assertEqual(fs,[i for i in range(16) if project(i)==m]);self.assertFalse(seen.intersection(fs));seen.update(fs)
  self.assertEqual(seen,set(range(16)));zero=a['requirements'][0];self.assertEqual(zero['coarse_mask'],0)
  self.assertEqual(zero['states']['gap']['coarse_coordinate_width'],'1');self.assertEqual(zero['states']['supported']['coarse_coordinate_width'],'1')
  self.assertEqual(sum(F(v['coarse_coordinate_width']) for x in a['requirements'] for v in x['states'].values()),F(4))
  for fn in (lambda z:z.update(coarse_to_fine=[2,2,1]),lambda z:z['fine']['request']['required_masks'].append(15),lambda z:z['fine']['request']['required_masks'].remove(0)):
   z=copy.deepcopy(q);fn(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_literal_sources(self):
  q=pair();deps=json.loads((P/'SOURCE_PINS.json').read_text())['dependencies'];self.assertEqual(len(deps),12)
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);cli=d/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for x in deps:
    f=d/x['path'];f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/x['path'],f)
   for x in deps:
    f=d/x['path'];b=f.read_bytes();f.write_bytes(b' '*len(b));a=call(cli,q);self.assertEqual((a.returncode,a.stdout,a.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));f.write_bytes(b)
   f=d/deps[0]['path'];f.unlink();a=call(cli,q);self.assertEqual((a.returncode,a.stdout,a.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
if __name__=='__main__':unittest.main()
