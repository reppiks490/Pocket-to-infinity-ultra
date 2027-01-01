from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
import copy,hashlib,json,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'continuity.py'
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
def oracle(q,mask,query):
 c=q['comparison_request'];l=c['left']['request'];r=c['right']['request'];z=[iv(l['base_request']['interval'])];ws=[iv(x['interval']) for x in l['windows']]
 for j,w in enumerate(ws):z=intersect(z,[w]) if mask&(1<<j) else minus(z,[w])
 lh,ls,la=model(l);rh,rs,ra=model(r)
 if query=='all_nominated':a,b=la,ra
 else:x=c['query_correspondence'][query];a,b=ls[x['left_name']],rs[x['right_name']]
 available=intersect(z,intersect(lh,rh));supported=intersect(available,intersect(a,b));gap=minus(available,supported);unavailable=minus(z,available)
 return z,available,supported,gap,unavailable
def good(q):
 r=call(CLI,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr);a=json.loads(r.stdout)
 assert b'synthetic-source' not in r.stdout and b'group-' not in r.stdout
 assert len(a['requirements'])==len(q['required_masks'])*len(q['required_queries'])
 p=q['policy'];states=[]
 for x in a['requirements']:
  z,avail,s,g,u=oracle(q,x['mask'],x['query']);sets=dict(geometry=z,available=avail,supported=s,gap=g,unavailable=u)
  for k,v in sets.items():assert geometry(x[k])==stats(v),(k,x[k],stats(v))
  mx=max((b-a for a,b,_,_ in g),default=F(0));assert x['largest_gap_component_width']==str(mx)
  va=sum((b-a for a,b,_,_ in avail),F(0));vz=sum((b-a for a,b,_,_ in z),F(0));vs=sum((b-a for a,b,_,_ in s),F(0));vu=sum((b-a for a,b,_,_ in u),F(0))
  f=vs/va if va else None;uf=vu/vz if vz else None
  assert x['common_supported_fraction']==(str(f) if f is not None else None) and x['unavailable_fraction']==(str(uf) if uf is not None else None)
  def ratio(v,region,limit,minimum):
   if v is None:return 'point_only' if region and p['zero_width_mode']=='point_only' else 'undefined'
   return 'pass' if (v>=F(limit) if minimum else v<=F(limit)) else 'fail'
  checks=dict(minimum_common_supported_fraction=ratio(f,avail,p['minimum_common_supported_fraction'],True),maximum_gap_component_width='pass' if mx<=F(p['maximum_gap_component_width']) else 'fail',maximum_gap_singletons='pass' if sum(a==b for a,b,_,_ in g)<=p['maximum_gap_singletons'] else 'fail',maximum_unavailable_fraction=ratio(uf,z,p['maximum_unavailable_fraction'],False),maximum_unavailable_singletons='pass' if sum(a==b for a,b,_,_ in u)<=p['maximum_unavailable_singletons'] else 'fail')
  assert x['checks']==checks
  status='fail' if 'fail' in checks.values() else 'withheld' if not avail or 'undefined' in checks.values() else 'pass_available_only' if u else 'pass'
  assert x['status']==status;states.append(status)
 assert a['contract_status']==('fail' if 'fail' in states else 'withheld' if 'withheld' in states else 'pass_available_only' if 'pass_available_only' in states else 'pass')
 return a
class Tests(unittest.TestCase):
 def test_connected_gap_tolerance(self):
  a=good(contract(topology_case()));b=good(contract(topology_case(True)))
  self.assertEqual((a['requirements'][0]['common_supported_fraction'],b['requirements'][0]['common_supported_fraction']),('3/5','3/5'))
  self.assertEqual((a['contract_status'],b['contract_status']),('pass','fail'))
  self.assertEqual((a['requirements'][0]['largest_gap_component_width'],b['requirements'][0]['largest_gap_component_width']),('1','2'))
 def test_singleton_policy(self):
  a=good(contract(singleton('supported')));b=good(contract(singleton('gap')));u=good(contract(singleton('unavailable'),policy(unknown_points=1)))
  self.assertEqual((a['contract_status'],b['contract_status'],u['contract_status']),('pass','fail','withheld'))
  self.assertIsNone(a['requirements'][0]['common_supported_fraction'])
  self.assertEqual(good(contract(singleton('supported'),policy(mode='withhold')))['contract_status'],'withheld')
 def test_partial_available_and_empty(self):
  base=interval(0,2);ws=[base]
  q=wrap(context(1,[(0,1),(0,1),(0,2)],base,ws),context(2,[(1,2),(1,2),(1,2)],base,ws))
  a=good(contract(q,policy(minimum='0',unknown='1'),[1],[0,'all_nominated']));self.assertEqual(a['contract_status'],'pass_available_only')
  q=topology_case();a=good(contract(q,policy(),[0],['all_nominated']));self.assertEqual(a['contract_status'],'withheld')
 def test_refusals(self):
  q=contract(singleton('supported'))
  for fn in (lambda x:x.update(comparison_stdout_sha256='0'*64),lambda x:x.update(required_masks=[1,1]),lambda x:x.update(required_masks=[2]),lambda x:x.update(required_queries=[True]),lambda x:x['policy'].update(maximum_gap_component_width='2/4'),lambda x:x['policy'].update(zero_width_mode='guess')):
   z=copy.deepcopy(q);fn(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for raw in (b'{"x":1,"x":2}',b'\xff',b'{"x":-0}'):
   r=call(CLI,raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_disconnected_mask_does_not_bridge(self):
  base=interval(0,2);ws=[interval(1,1)];bounds=[(1,1),(1,1),(0,2)]
  q=wrap(context(1,bounds,base,ws),context(2,bounds,base,ws));a=good(contract(q,policy(minimum='0'),[0]))
  r=a['requirements'][0];self.assertEqual(r['gap']['component_count'],2);self.assertEqual(r['largest_gap_component_width'],'1');self.assertEqual(a['contract_status'],'pass')
 def test_unavailable_tolerance_fail(self):
  a=good(contract(singleton('unavailable'),policy(unknown_points=0)));self.assertEqual(a['contract_status'],'fail');self.assertEqual(a['requirements'][0]['unavailable']['singleton_count'],1)
 def test_all_literal_sources(self):
  q=contract(singleton('supported'));relatives=['cross-context-named-support/cross_context.py','named-window-partition/partition.py','named-pair-support/named.py','paired-group-survival/paired_group_survival.py','version-frontier-delta/version_frontier_delta.py','dependence-frontier/group_frontier.py','frontier/frontier.py','intervals/bounds_audit.py','reconcile.py','named-query-coexistence/coexistence.py','named-interval-containment/containment.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)/'portable_lattice/l18';cli=root/P.name/CLI.name;cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for rel in relatives:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(L/rel,p)
   (root/'unrelated.py').write_text('# inert unrelated source\n');a=call(cli,q);self.assertEqual((a.returncode,a.stdout),(0,call(CLI,q).stdout))
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
    p.unlink();r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
if __name__=='__main__':unittest.main()
