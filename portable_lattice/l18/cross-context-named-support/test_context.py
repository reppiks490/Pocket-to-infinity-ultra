from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
import copy,hashlib,json,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'cross_context.py'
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
def context(day,bounds,base=None,windows=None,names=('A','B'),unit='u',measurement='m'):
 v={}
 for side in ('old','new'):
  claims=[];groups=[]
  for j,(a,b) in enumerate(bounds):
   sid='synthetic-source-'+str(j);gid='group-'+str(j)
   claims.append(dict(lower=str(a),upper=str(b),measurement_id=measurement,revision_id=side,source_id=sid,unit=unit,window_start=f'2026-01-{day:02d}T00:00:00Z',window_end=f'2026-01-{day:02d}T00:01:00Z'))
   groups.append(dict(source_id=sid,dependence_group_id=gid))
  r=dict(claims=claims,group_id=side,source_groups=groups)
  v[side]=dict(frontier_request=r,receipt_sha256=receipt(C,r,False),scenario_revision_id=side)
 v['target_k']='2';f=dict(version_request=v,version_receipt_sha256=receipt(E,v,False),group_pairs=[dict(old_group_id='group-'+str(j),new_group_id='group-'+str(j)) for j in range(len(bounds))])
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
def oracle(q):
 l=q['left']['request'];r=q['right']['request'];b=[iv(l['base_request']['interval'])];ws=[iv(x['interval']) for x in l['windows']];lh,ls,la=model(l);rh,rs,ra=model(r)
 pairs=[(ls[x['left_name']],rs[x['right_name']]) for x in q['query_correspondence']]+[(la,ra)]
 out=[]
 # The last region is the full base itself, not a sum of components
 # of disjoint masks (which can join at common included boundaries).
 for mask in list(range(1<<len(ws)))+[-1]:
  z=b
  if mask>=0:
   for j,w in enumerate(ws):z=intersect(z,[w]) if mask&(1<<j) else minus(z,[w])
  queries=[]
  for a,c in pairs:
   def states(h,s):return {'supported':intersect(z,s),'gap':minus(intersect(z,h),s),'unavailable':minus(z,h)}
   aa,bb=states(lh,a),states(rh,c);queries.append({(x,y):stats(intersect(v,w)) for x,v in aa.items() for y,w in bb.items()})
  out.append((stats(z),queries))
 return out
def good(q):
 r=call(CLI,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr)
 for term in (b'synthetic-source',b'group-',b'window_start',b'left_name',b'right_name'):assert term not in r.stdout
 a=json.loads(r.stdout);o=oracle(q)
 masks=1<<len(q['left']['request']['windows']);n=len(q['query_correspondence'])
 assert len(a['masks'])==masks and len(o)==masks+1
 sections=a['masks']+[a['global']]
 assert len(sections)==len(o)==masks+1
 for j,(m,(g,queries)) in enumerate(zip(sections,o)):
  assert (j==masks or m['mask']==j) and geometry(m['geometry'])==g
  assert len(m['queries'])==n and len(queries)==n+1
  assert [x['query_ordinal'] for x in m['queries']]==list(range(n))
  for got,exp in zip(m['queries']+[m['all_nominated']],queries):
   assert len(got['transitions'])==len(exp)==9
   assert {(x['left_state'],x['right_state']):geometry(x) for x in got['transitions']}==exp
 return a
class Tests(unittest.TestCase):
 def test_equal_margins_shift(self):
  a=good(example());tr={(x['left_state'],x['right_state']):x for x in a['global']['all_nominated']['transitions']}
  self.assertEqual(tr[('supported','supported')]['coordinate_width'],'0');self.assertEqual(tr[('supported','supported')]['singleton_count'],1)
  self.assertEqual(tr[('supported','gap')]['coordinate_width'],'1');self.assertEqual(tr[('gap','supported')]['coordinate_width'],'1')
 def test_unavailable_not_gap(self):
  q=wrap(context(1,[(0,1),(0,1),(0,2)]),context(2,[(1,2),(1,2),(1,2)]));a=good(q)
  tr={(x['left_state'],x['right_state']):x for x in a['global']['all_nominated']['transitions']};self.assertEqual(tr[('supported','unavailable')]['coordinate_width'],'1');self.assertEqual(tr[('supported','gap')]['coordinate_width'],'0')
 def test_mapping_and_closure(self):
  base=interval(0,2,False,False);ws=[interval(1,1),interval(0,1,False,False)]
  q=wrap(context(1,[(0,1),(1,2),(0,2)],base,ws),context(2,[(1,2),(0,1),(0,2)],base,ws,('R','S')),(('A','S'),('B','R')));a=good(q)
  self.assertEqual(a['masks'][1]['all_nominated']['transitions'][0]['left_state'],'supported')
 def test_refusals(self):
  q=example()
  for fn in (lambda x:x['right'].update(stdout_sha256='0'*64),lambda x:x.update(query_correspondence=[{'left_name':'A','right_name':'A'}]),lambda x:x['query_correspondence'][1].update(right_name='A'),lambda x:x['right']['request']['base_request']['interval'].update(lower='-1'),lambda x:x.update(right=copy.deepcopy(x['left']))):
   z=copy.deepcopy(q);fn(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for raw in (b'{"x":1,"x":2}',b'\xff',b'{"x":0}'):
   r=call(CLI,raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_singleton_and_empty_hull(self):
  base=interval(1,1);ws=[base]
  a=good(wrap(context(1,[(0,1),(1,2),(0,2)],base,ws),context(2,[(2,3),(2,3),(2,3)],base,ws)))
  tr={(x['left_state'],x['right_state']):x for x in a['global']['all_nominated']['transitions']};self.assertEqual(tr[('supported','unavailable')]['singleton_count'],1);self.assertEqual(tr[('supported','unavailable')]['coordinate_width'],'0')
 def test_eight_queries_four_windows(self):
  names=tuple('q'+str(i) for i in range(8));base=interval(0,4);ws=[interval(0,2),interval(1,3),interval(2,4),interval(1,1)]
  l=context(1,[(str(i%4),str(i%4+1)) for i in range(8)],base,ws,names);r=context(2,[(str((i+1)%4),str((i+1)%4+1)) for i in range(8)],base,ws,names)
  a=good(wrap(l,r,tuple((x,x) for x in names)));self.assertEqual((a['query_count'],len(a['masks'])),(8,16))
 def test_valid_different_unit_refuses(self):
  l=context(1,[(0,1),(0,1),(0,2)]);r=context(2,[(1,2),(1,2),(0,2)],unit='different')
  z=call(CLI,wrap(l,r));self.assertEqual((z.returncode,z.stdout),(2,b''))
 def test_all_literal_pins(self):
  q=example();relatives=['named-window-partition/partition.py','named-pair-support/named.py','paired-group-survival/paired_group_survival.py','version-frontier-delta/version_frontier_delta.py','dependence-frontier/group_frontier.py','frontier/frontier.py','intervals/bounds_audit.py','reconcile.py','named-query-coexistence/coexistence.py','named-interval-containment/containment.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)/'portable_lattice/l18';cli=root/P.name/CLI.name;cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for rel in relatives:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(L/rel,p)
   (root/'unrelated.py').write_text('# inert unrelated source\n');a=call(cli,q);self.assertEqual((a.returncode,a.stdout),(0,call(CLI,q).stdout))
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
    p.unlink();r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
if __name__=='__main__':unittest.main()
