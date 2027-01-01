from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
import copy,hashlib,json,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'policy_comparison.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=240)
def load(n):return json.loads((P/(n+'.json')).read_bytes())
# Independent exact finite interval-set arithmetic; never imports producer code
# or samples its endpoint grid.
def iv(x):return F(x['lower']),F(x['upper']),x['lower_closed'],x['upper_closed']
def ok(x):return x[0]<x[1] or x[0]==x[1] and x[2] and x[3]
def meet(a,b):
 l=max(a[0],b[0]);r=min(a[1],b[1]);x=(l,r,(l!=a[0] or a[2]) and (l!=b[0] or b[2]),(r!=a[1] or a[3]) and (r!=b[1] or b[3]))
 return x if ok(x) else None
def union(xs):
 out=[]
 for x in sorted(xs,key=lambda z:(z[0],not z[2],z[1])):
  if not out or x[0]>out[-1][1] or x[0]==out[-1][1] and not(x[2] or out[-1][3]):out.append(x);continue
  a,b,l,u=out[-1]
  if x[1]>b:out[-1]=(a,x[1],l,x[3])
  elif x[1]==b:out[-1]=(a,b,l,u or x[3])
 return out
def intersect(a,b):return union([x for p in a for q in b if (x:=meet(p,q)) is not None])
def minus(a,b):
 out=list(a)
 for cut in b:
  nxt=[]
  for x in out:
   v=meet(x,cut)
   if v is None:nxt.append(x);continue
   for y in ((x[0],v[0],x[2],not v[2]),(v[1],x[1],not v[3],x[3])):
    z=meet(x,y)
    if z is not None:nxt.append(z)
  out=nxt
 return union(out)
def stats(rs):return dict(coordinate_width=str(sum((b-a for a,b,_,_ in rs),F(0))),component_count=len(rs),singleton_count=sum(a==b for a,b,_,_ in rs))
def geometry(x):return {k:x[k] for k in ('coordinate_width','component_count','singleton_count')}
L=P.parent
C=L/'dependence-frontier/group_frontier.py';E=L/'version-frontier-delta/version_frontier_delta.py';FPROD=L/'paired-group-survival/paired_group_survival.py';H=L/'named-pair-support/named.py';I=L/'named-query-coexistence/coexistence.py';K=L/'named-interval-containment/containment.py';PR=L/'named-window-partition/partition.py'
def digest(q):return hashlib.sha256(canon(q)).hexdigest()
def receipt(p,q,lf=True):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr)
 assert canon(json.loads(r.stdout))+b'\n'==r.stdout
 return hashlib.sha256(r.stdout if lf else r.stdout[:-1]).hexdigest()
def interval(a,b,lc=True,uc=True):return dict(lower=str(a),upper=str(b),lower_closed=lc,upper_closed=uc)
BASE=interval(0,2);WINDOWS=[interval(0,1),interval(1,2)]
def context(day,bounds,base=None,windows=None,names=('A','B'),unit='u',measurement='m',group_indices=None):
 group_indices=list(range(len(bounds))) if group_indices is None else group_indices
 v={}
 for side in ('old','new'):
  claims=[];groups=[]
  for j,(a,b) in enumerate(bounds):
   sid='synthetic-source-'+str(j);gid='group-'+str(group_indices[j])
   claims.append(dict(lower=str(a),upper=str(b),measurement_id=measurement,revision_id=side,source_id=sid,unit=unit,window_start=f'2026-01-{day:02d}T00:00:00Z',window_end=f'2026-01-{day:02d}T00:01:00Z'))
   groups.append(dict(source_id=sid,dependence_group_id=gid))
  r=dict(claims=claims,group_id=side,source_groups=groups)
  v[side]=dict(frontier_request=r,receipt_sha256=receipt(C,r,False),scenario_revision_id=side)
 v['target_k']='2';f=dict(version_request=v,version_receipt_sha256=receipt(E,v,False),group_pairs=[dict(old_group_id='group-'+str(j),new_group_id='group-'+str(j)) for j in sorted(set(group_indices))])
 h=dict(paired=f,paired_sha256=receipt(FPROD,f,False),queries=[dict(name=name,pairs=[f['group_pairs'][j]]) for j,name in enumerate(names)])
 i=dict(named_request=h,named_receipt_sha256=receipt(H,h,False),query_names=list(names));ih=receipt(I,i)
 bq=dict(coexistence_request=i,coexistence_stdout_sha256=ih,interval=base if base is not None else BASE)
 k=dict(base_request=bq,base_stdout_sha256=receipt(K,bq),windows=[])
 for w in (windows if windows is not None else WINDOWS):
  r=dict(coexistence_request=i,coexistence_stdout_sha256=ih,interval=w)
  k['windows'].append(dict(interval=w,containment_stdout_sha256=receipt(K,r)))
 return dict(request=k,stdout_sha256=receipt(PR,k))
def wrap(l,r,names=(('A','A'),('B','B'))):return dict(left=l,right=r,query_correspondence=[dict(left_name=a,right_name=b) for a,b in names])
def example():return wrap(context(1,[(0,1),(0,1),(0,2)]),context(2,[(1,2),(1,2),(0,2)]))
def model(q):
 req=q['base_request']['coexistence_request'];h=req['named_request'];f=h['paired'];xs=[];models=[]
 for side in ('old','new'):
  d=f['version_request'][side]['frontier_request'];mp={z['source_id']:z['dependence_group_id'] for z in d['source_groups']};g=defaultdict(list)
  for z in d['claims']:
   a,b=F(z['lower']),F(z['upper']);xs.extend((a,b));g[mp[z['source_id']]].append((a,b,True,True))
  models.append({k:union(v) for k,v in g.items()})
 hull=[(min(xs),max(xs),True,True)];support={}
 for x in h['queries']:
  s=hull
  for z in x['pairs']:s=intersect(s,intersect(models[0][z['old_group_id']],models[1][z['new_group_id']]))
  support[x['name']]=s
 alls=hull
 for x in req['query_names']:alls=intersect(alls,support[x])
 return hull,support,alls
M=L/'cross-context-named-support/cross_context.py'
def policy(mode='point_only',minimum='3/5',gap='1',gap_points=0,unknown='0',unknown_points=0):
 return dict(minimum_common_supported_fraction=minimum,maximum_gap_component_width=gap,maximum_gap_singletons=gap_points,maximum_unavailable_fraction=unknown,maximum_unavailable_singletons=unknown_points,zero_width_mode=mode)
def contract(q,p=None,masks=None,queries=None):
 return dict(comparison_request=q,comparison_stdout_sha256=receipt(M,q),required_masks=masks if masks is not None else [1],required_queries=queries if queries is not None else ['all_nominated'],policy=p if p is not None else policy())
def topology_case(wide=False):
 ivs=[(0,1),(3,5)] if wide else [(0,1),(2,3),(4,5)];bounds=ivs+ivs+[(0,5)];groups=[0]*len(ivs)+[1]*len(ivs)+[2]
 base=interval(0,5);ws=[base]
 return wrap(context(1,bounds,base,ws,group_indices=groups),context(2,bounds,base,ws,group_indices=groups))
def singleton(case):
 base=interval(1,1);ws=[base];l=context(1,[(0,1),(1,2),(0,2)],base,ws)
 bounds=[(0,1),(1,2),(0,2)] if case=='supported' else [(0,0),(2,2),(0,2)] if case=='gap' else [(2,3),(2,3),(2,3)]
 return wrap(l,context(2,bounds,base,ws))
N=L/'common-support-continuity-contract/continuity.py'
def profiles(base,ps):
 q={k:copy.deepcopy(base[k]) for k in ('comparison_request','comparison_stdout_sha256','required_masks','required_queries')};q['profiles']=[]
 for p in ps:
  d=dict(q);d.pop('profiles');d['policy']=p
  q['profiles'].append(dict(policy=p,continuity_stdout_sha256=receipt(N,d)))
 return q
def tradeoff():
 base=interval(0,5);ws=[interval(0,3),interval(4,4)];bounds=[(0,1),(3,3),(0,1),(3,3),(0,5)];groups=[0,0,1,1,2]
 c=wrap(context(1,bounds,base,ws,group_indices=groups),context(2,bounds,base,ws,group_indices=groups))
 b=contract(c,policy(minimum='0',gap='2'),[1,2]);return profiles(b,[policy(minimum='0',gap='2',gap_points=0),policy(minimum='0',gap='1',gap_points=1)])
def good(q):
 r=call(CLI,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr);a=json.loads(r.stdout)
 assert b'synthetic-source' not in r.stdout and b'group-' not in r.stdout
 assert len(a['profiles'])==len(q['profiles'])
 actuals=[]
 for p in q['profiles']:
  x={k:v for k,v in q.items() if k!='profiles'};x['policy']=p['policy'];rr=call(N,x);assert rr.returncode==0 and hashlib.sha256(rr.stdout).hexdigest()==p['continuity_stdout_sha256'];actuals.append(json.loads(rr.stdout))
 assert [x['contract_status'] for x in a['profiles']]==[x['contract_status'] for x in actuals]
 assert len(a['requirements'])==len(q['required_masks'])*len(q['required_queries'])
 for j,t in enumerate(a['requirements']):
  assert t['statuses']==[r['requirements'][j]['status'] for r in actuals]
  assert t['checks']==[r['requirements'][j]['checks'] for r in actuals]
 for comp in a['comparisons']:
  i,j=comp['left_profile'],comp['right_profile'];left,right=actuals[i]['requirements'],actuals[j]['requirements']
  counts=defaultdict(int)
  for x,y in zip(left,right):counts[x['status'],y['status']]+=1
  assert {(v['left_state'],v['right_state']):v['count'] for v in comp['requirement_status_transitions']}==dict(counts)
  for k,rows in comp['criterion_transitions'].items():
   counts=defaultdict(int)
   for x,y in zip(left,right):counts[x['checks'][k],y['checks'][k]]+=1
   assert {(v['left_state'],v['right_state']):v['count'] for v in rows}==dict(counts)
 return a
class Tests(unittest.TestCase):
 def test_incomparable_tradeoff(self):
  a=good(tradeoff());self.assertEqual([x['statuses'] for x in a['requirements']],[['pass','fail'],['fail','pass']])
  self.assertEqual(a['comparisons'][0]['relation'],'incomparable_numeric');self.assertIsNone(a['comparisons'][0]['implication_verified'])
 def test_comparable_numeric(self):
  b=load('synthetic-split-gap-pass');a=good(profiles(b,[policy(gap='1/2'),policy(gap='1'),policy(gap='2'),policy(gap='3')]))
  self.assertEqual(a['requirements'][0]['statuses'],['fail','pass','pass','pass'])
  self.assertTrue(all(x['relation']=='left_implies_right' and x['implication_verified'] for x in a['comparisons']))
 def test_point_mode_incomparability(self):
  b=load('synthetic-singleton-pass');a=good(profiles(b,[policy(mode='point_only'),policy(mode='withhold')]))
  self.assertEqual(a['requirements'][0]['statuses'],['pass','withheld']);self.assertEqual(a['comparisons'][0]['relation'],'incomparable_zero_width_mode')
 def test_partial_and_unavailable(self):
  b=load('synthetic-partial-available');a=good(profiles(b,[policy(minimum='0',unknown='0'),policy(minimum='0',unknown='1')]))
  self.assertEqual(a['requirements'][0]['statuses'],['fail','pass_available_only'])
  b=load('synthetic-singleton-unavailable');a=good(profiles(b,[policy(unknown_points=0),policy(unknown_points=1)]))
  self.assertEqual(a['requirements'][0]['statuses'],['fail','withheld']);self.assertTrue(a['comparisons'][0]['implication_verified'])
 def test_refusals(self):
  b=load('synthetic-singleton-pass');q=profiles(b,[policy(mode='point_only'),policy(mode='withhold')])
  for fn in (lambda x:x['profiles'][0].update(continuity_stdout_sha256='0'*64),lambda x:x.update(profiles=[x['profiles'][0]]),lambda x:x.update(profiles=x['profiles']*3),lambda x:x['profiles'][1].update(policy=x['profiles'][0]['policy']),lambda x:x['profiles'][0]['policy'].update(maximum_gap_component_width='2/4'),lambda x:x.update(required_masks=[1,1])):
   z=copy.deepcopy(q);fn(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for raw in (b'{"x":1,"x":2}',b'\xff',b'{"x":-0}'):
   r=call(CLI,raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_wide_exact_geometry(self):
  h='9'*32+'.'+'9'*32;l='-'+h;base=interval(l,h);ws=[base];bounds=[(l,h),(l,h),(l,h)]
  q=wrap(context(1,bounds,base,ws),context(2,bounds,base,ws));b=contract(q,policy(),[1]);a=good(profiles(b,[policy(),policy(gap='2')]))
  self.assertEqual(a['requirements'][0]['statuses'],['pass','pass'])
 def test_all_twelve_literal_sources(self):
  q=profiles(load('synthetic-singleton-pass'),[policy(mode='point_only'),policy(mode='withhold')])
  relatives=['common-support-continuity-contract/continuity.py','cross-context-named-support/cross_context.py','named-window-partition/partition.py','named-pair-support/named.py','paired-group-survival/paired_group_survival.py','version-frontier-delta/version_frontier_delta.py','dependence-frontier/group_frontier.py','frontier/frontier.py','intervals/bounds_audit.py','reconcile.py','named-query-coexistence/coexistence.py','named-interval-containment/containment.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)/'portable_lattice/l18';cli=root/P.name/CLI.name;cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for rel in relatives:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(L/rel,p)
   (root/'unrelated.py').write_text('# inert unrelated source\n');a=call(cli,q);self.assertEqual((a.returncode,a.stdout),(0,call(CLI,q).stdout))
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
    p.unlink();r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
if __name__=='__main__':unittest.main()
