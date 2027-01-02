import hashlib,json,sys,subprocess,unittest,copy,itertools,random,collections,tempfile,shutil
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];L=ROOT/'portable_lattice/l18'
CLI=Path(__file__).with_name('containment.py')
H=L/'named-pair-support/named.py';I=L/'named-query-coexistence/coexistence.py';P=L/'paired-group-survival/paired_group_survival.py';E=L/'version-frontier-delta/version_frontier_delta.py';C=L/'dependence-frontier/group_frontier.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=120)
def get(p,q):
 x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return x.stdout
def canonpin(p,q):return sha(get(p,q).rstrip(b'\n'))
def make(old,new,names=None):
 req={}
 for side,rows in [('old',old),('new',new)]:
  claims=[];groups=[]
  for j,(g,lo,hi) in enumerate(rows):
   sid=f's{j}';claims.append(dict(source_id=sid,revision_id=side,measurement_id='m',unit='u',window_start='2026-01-01T00:00:00Z',window_end='2026-01-01T00:01:00Z',lower=str(lo),upper=str(hi)))
   groups.append(dict(source_id=sid,dependence_group_id=g))
  q=dict(group_id=side,claims=claims,source_groups=groups)
  req[side]=dict(scenario_revision_id=side,frontier_request=q,receipt_sha256=canonpin(C,q))
 req['target_k']='2'
 ids=sorted(set(g for g,_,_ in old)&set(g for g,_,_ in new))
 pairs=[dict(old_group_id=x,new_group_id=x) for x in ids]
 paired=dict(version_request=req,version_receipt_sha256=canonpin(E,req),group_pairs=pairs)
 h=dict(paired=paired,paired_sha256=canonpin(P,paired),queries=[dict(name=x,pairs=[p]) for x,p in zip(ids,pairs) if names is None or x in names])
 return dict(named_request=h,named_receipt_sha256=canonpin(H,h),query_names=names or ids)
def fixture():
 rows=[('A',0,0),('A',1,1),('B',1,1),('B',2,2),('C',0,0),('C',2,2)]
 return make(rows,rows,['A','B'])
def bind(i,a,b,lc=True,uc=True):return dict(coexistence_request=i,coexistence_stdout_sha256=sha(get(I,i)),interval=dict(lower=str(a),upper=str(b),lower_closed=lc,upper_closed=uc))
# Independent interval-union/intersection algebra, not regridded sample masks.
def valid(x):return x[0]<x[1] or x[0]==x[1] and x[2] and x[3]
def meet(a,b):
 lo=max(a[0],b[0]);hi=min(a[1],b[1])
 x=(lo,hi,(lo!=a[0] or a[2]) and (lo!=b[0] or b[2]),(hi!=a[1] or a[3]) and (hi!=b[1] or b[3]))
 return x if valid(x) else None
def union(xs):
 out=[]
 for x in sorted(xs,key=lambda z:(z[0],not z[2],z[1])):
  if not out or x[0]>out[-1][1] or x[0]==out[-1][1] and not(x[2] or out[-1][3]):out.append(x);continue
  a,b,lc,uc=out[-1]
  if x[1]>b:out[-1]=(a,x[1],lc,x[3])
  elif x[1]==b:out[-1]=(a,b,lc,uc or x[3])
 return out
def inter(a,b):return union([x for p in a for q in b if (x:=meet(p,q)) is not None])
def minus(base,regions):
 left=[base]
 for r in regions:
  out=[]
  for a in left:
   x=meet(a,r)
   if x is None:out.append(a);continue
   for y in ((a[0],x[0],a[2],not x[2]),(x[1],a[1],not x[3],a[3])):
    z=meet(a,y)
    if z is not None:out.append(z)
  left=out
 return union(left)
def stats(rs):return dict(coordinate_width=str(sum((b-a for a,b,_,_ in rs),F(0))),component_count=len(rs),singleton_count=sum(a==b for a,b,_,_ in rs))
def oracle(q):
 i=q['coexistence_request'];h=i['named_request'];p=h['paired'];xs=[];sides=[]
 for side in ('old','new'):
  d=p['version_request'][side]['frontier_request'];m={x['source_id']:x['dependence_group_id'] for x in d['source_groups']};gs=collections.defaultdict(list)
  for r in d['claims']:
   a,b=F(r['lower']),F(r['upper']);xs.extend([a,b]);gs[m[r['source_id']]].append((a,b,True,True))
  sides.append({k:union(v) for k,v in gs.items()})
 hull=(min(xs),max(xs),True,True);v=q['interval'];w=(F(v['lower']),F(v['upper']),v['lower_closed'],v['upper_closed']);clip=meet(w,hull)
 whole=hull[0]<=w[0] and w[1]<=hull[1];names=sorted(i['query_names']);supports={}
 for x in h['queries']:
  rs=[hull]
  for t in x['pairs']:rs=inter(rs,inter(sides[0][t['old_group_id']],sides[1][t['new_group_id']]))
  supports[x['name']]=rs
 allrs=[hull]
 for n in names:allrs=inter(allrs,supports[n])
 def summarize(rs):
  if clip is None:return dict(in_hull_support_nonempty=None,in_hull_contained=None,whole_interval_contained=None,support=None,gap=None)
  s=inter(rs,[clip]);g=minus(clip,s)
  return dict(in_hull_support_nonempty=bool(s),in_hull_contained=not g,whole_interval_contained=not g if whole else None,support=stats(s),gap=stats(g))
 return dict(hull_status='inside' if whole else 'partial' if clip else 'outside',in_hull_nonempty=clip is not None,requested_coordinate_width=str(w[1]-w[0]),in_hull_coordinate_width=str(clip[1]-clip[0]) if clip else None,
     queries=[dict(query_ordinal=j,**summarize(supports[n])) for j,n in enumerate(names)],all_nominated=summarize(allrs),global_coexistence=bool(allrs))
class Test(unittest.TestCase):
 def verify(self,q):
  r=json.loads(get(CLI,q));want=oracle(q)
  for k,v in want.items():self.assertEqual(r[k],v,k)
  self.assertFalse(r['source_truth_verified']);self.assertFalse(r['coordinate_selected']);return r
 def test_singleton_open_and_closed(self):
  i=fixture()
  a=self.verify(bind(i,1,1));b=self.verify(bind(i,0,1));c=self.verify(bind(i,0,1,True,False))
  self.assertTrue(a['all_nominated']['whole_interval_contained']);self.assertFalse(b['all_nominated']['whole_interval_contained']);self.assertTrue(b['all_nominated']['in_hull_support_nonempty']);self.assertFalse(c['all_nominated']['in_hull_support_nonempty'])
 def test_partial_outside_and_touch(self):
  i=fixture()
  for a,b,l,u in [(-1,1,True,True),(-1,0,True,True),(-1,0,True,False),(3,4,True,True)]:self.verify(bind(i,a,b,l,u))
 def test_nonzero_support_and_partial_gap(self):
  rows=[('A',0,3),('B',1,2)];i=make(rows,rows)
  a=self.verify(bind(i,'0.5','2.5'));self.assertEqual(a['all_nominated']['support']['coordinate_width'],'1');self.assertEqual(a['all_nominated']['gap']['coordinate_width'],'1')
 def test_seeded(self):
  rng=random.Random(52)
  for _ in range(5):
   rows=[(g,*sorted((rng.randrange(-2,4),rng.randrange(-2,4)))) for g in 'AB'];i=make(rows,rows)
   a,b=sorted(rng.sample(range(-3,5),2));self.verify(bind(i,a,b,bool(rng.randrange(2)),bool(rng.randrange(2))))
 def test_no_global(self):
  rows=[('A',0,0),('B',1,1)];i=make(rows,rows);r=self.verify(bind(i,0,1));self.assertFalse(r['global_coexistence'])
 def test_full_511_atoms(self):
  a=[(f'A{i}',4*i,4*i+1) for i in range(64)];b=[(f'A{i}',4*i+2,4*i+3) for i in range(64)]
  i=make(a,b,['A0','A1']);r=self.verify(bind(i,0,255))
  self.assertEqual(r['in_hull_coordinate_width'],'255');self.assertFalse(r['all_nominated']['in_hull_support_nonempty'])
 def test_precise_decimal_cut_and_full(self):
  i=make([('A',0,2),('B',0,2)],[('A',0,2),('B',0,2)])
  a=self.verify(bind(i,'0.00000000000000000000000000000001','2',False,True))
  self.assertTrue(a['all_nominated']['whole_interval_contained'])
 def test_benign_source_drift(self):
  q=bind(fixture(),1,1)
  rels=['named-pair-support/named.py','named-query-coexistence/coexistence.py','paired-group-survival/paired_group_survival.py','version-frontier-delta/version_frontier_delta.py','dependence-frontier/group_frontier.py','frontier/frontier.py','intervals/bounds_audit.py','reconcile.py']
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)
   for src in [CLI]+[L/x for x in rels]:
    p=d/src.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
   p=d/H.relative_to(ROOT);p.write_bytes(p.read_bytes()+b'\n# benign marker\n')
   x=run(d/CLI.relative_to(ROOT),q);self.assertEqual(x.returncode,2);self.assertFalse(x.stdout)
 def test_refusals(self):
  q=bind(fixture(),0,1)
  a=copy.deepcopy(q);a['coexistence_stdout_sha256']='0'*64
  b=copy.deepcopy(q);b['interval'].update(lower='1',lower_closed=False)
  c=copy.deepcopy(q);c['interval']['lower']='1/2'
  for x in (a,b,c,b'{"x":1,"x":2}',b'{"x":1}',b' '*4196353):
   r=run(CLI,x);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
if __name__=='__main__':unittest.main()
