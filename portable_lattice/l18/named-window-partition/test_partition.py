from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
import copy,hashlib,json,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'partition.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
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
def oracle(q):
 req=q['base_request']['coexistence_request'];h=req['named_request'];f=h['paired'];b=iv(q['base_request']['interval']);ws=[iv(w['interval']) for w in q['windows']]
 xs=[];models=[]
 for side in ('old','new'):
  d=f['version_request'][side]['frontier_request'];mp={z['source_id']:z['dependence_group_id'] for z in d['source_groups']};g=defaultdict(list)
  for z in d['claims']:
   a,c=F(z['lower']),F(z['upper']);xs.extend([a,c]);g[mp[z['source_id']]].append((a,c,True,True))
  models.append({key:union(v) for key,v in g.items()})
 hull=[(min(xs),max(xs),True,True)];supports={}
 for x in h['queries']:
  support=hull
  for p in x['pairs']:support=intersect(support,intersect(models[0][p['old_group_id']],models[1][p['new_group_id']]))
  supports[x['name']]=support
 names=sorted(req['query_names']);alls=hull
 for name in names:alls=intersect(alls,supports[name])
 def summarize(z,s):
  if not z:return dict(support=None,gap=None)
  good=intersect(z,s);return dict(support=stats(good),gap=stats(minus(z,good)))
 result=[]
 for mask in range(1<<len(ws)):
  z=[b]
  for i,w in enumerate(ws):z=intersect(z,[w]) if mask&(1<<i) else minus(z,[w])
  inside=intersect(z,hull);outside=minus(z,hull)
  result.append(dict(mask=mask,geometry=stats(z),in_hull=stats(inside),outside_hull=stats(outside),queries=[dict(query_ordinal=j,**summarize(inside,supports[name])) for j,name in enumerate(names)],all_nominated=summarize(inside,alls)))
 return result
class Tests(unittest.TestCase):
 def good(self,n):
  q=load(n);p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);r=json.loads(p.stdout)
  want=oracle(q);self.assertEqual(len(r['masks']),len(want))
  for x,y in zip(r['masks'],want):
   self.assertEqual(x['mask'],y['mask'])
   for k in ('geometry','in_hull','outside_hull'):self.assertEqual(geometry(x[k]),y[k])
   for k in ('queries','all_nominated'):
    got=x[k] if k=='queries' else [x[k]];exp=y[k] if k=='queries' else [y[k]]
    for a,b in zip(got,exp):
     for g in ('support','gap'):self.assertEqual(None if a[g] is None else geometry(a[g]),b[g])
  for k in ('geometry','in_hull','outside_hull'):
   for field in ('point_atom_count','open_span_atom_count'):
    self.assertEqual(sum(x[k][field] for x in r['masks']),r['base'][k][field])
  self.assertFalse(r['source_truth_verified']);self.assertFalse(r['coordinate_selected'])
  self.assertEqual(r['base_stdout_sha256'],q['base_stdout_sha256']);self.assertEqual(r['window_stdout_sha256s'],[w['containment_stdout_sha256'] for w in q['windows']])
  return r
 def support_mask(self,n,expected):
  r=self.good(n);owned=[x['mask'] for x in r['masks'] if x['all_nominated']['support'] is not None and x['all_nominated']['support']['component_count']]
  self.assertEqual(owned,[expected]);self.assertEqual(r['masks'][expected]['all_nominated']['support']['singleton_count'],1);return r
 def test_singleton_right(self):self.support_mask('singleton-right',2)
 def test_closed_overlap_count_once(self):
  r=self.support_mask('singleton-overlap',3);self.assertEqual(r['masks'][3]['geometry']['singleton_count'],1)
 def test_open_gap_width_zero(self):
  r=self.support_mask('singleton-uncovered',0);self.assertEqual(r['masks'][0]['geometry']['coordinate_width'],'0');self.assertEqual(r['masks'][0]['geometry']['singleton_count'],1)
 def test_positive_overlap_and_partial_hull(self):
  r=self.good('positive-overlap');self.assertEqual(r['base']['outside_hull']['coordinate_width'],'2');self.assertEqual(len(r['masks']),16)
  self.assertEqual(sum(F(x['all_nominated']['support']['coordinate_width']) for x in r['masks'] if x['all_nominated']['support'] is not None),F(1))
 def test_outside_singleton_and_hull_touch(self):
  r=self.good('outside-only');self.assertTrue(all(x['all_nominated']['support'] is None for x in r['masks']));self.assertEqual(r['base']['outside_hull']['coordinate_width'],'1')
  r=self.good('base-singleton');self.assertEqual(r['base']['geometry']['singleton_count'],1);self.assertEqual(r['masks'][1]['all_nominated']['support']['singleton_count'],1)
  r=self.good('precise-hull-touch');self.assertEqual(r['base']['in_hull']['singleton_count'],1);self.assertEqual(r['masks'][1]['outside_hull']['coordinate_width'],'1');self.assertIsNone(r['masks'][1]['all_nominated']['gap'])
 def test_actual_531_atoms(self):
  r=self.good('max-grid');self.assertEqual(r['base']['geometry']['point_atom_count'],266);self.assertEqual(r['base']['geometry']['open_span_atom_count'],265);self.assertFalse(r['global_coexistence']);self.assertEqual(r['base']['outside_hull']['coordinate_width'],'2')
 def test_stale_geometry_and_caps(self):
  q=load('singleton-right')
  for fn in (lambda z:z.update(base_stdout_sha256='0'*64),lambda z:z['windows'][0].update(containment_stdout_sha256='0'*64),lambda z:z['windows'][0]['interval'].update(lower='-1'),lambda z:z['windows'][0]['interval'].update(upper='0',upper_closed=False),lambda z:z.update(windows=z['windows']*3)):
   y=copy.deepcopy(q);fn(y);r=call(CLI,y);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for v in (b'{"base_request":{},"base_request":{}}',b'\xff',b' '*4202497,b'{}'):
   r=call(CLI,v);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_literal_dependency_gate(self):
  q=load('singleton-right');pins=json.loads((P/'SOURCE_PINS.json').read_bytes());self.assertEqual(len(pins),9);self.assertEqual(len({x['path'] for x in pins}),9)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in pins:
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   self.assertEqual(call(entry,q).returncode,0)
   for d in pins:
    x=root/d['path'];b=x.read_bytes();m=('open('+repr(str(marker))+').close()\n').encode();x.write_bytes(m+b' '*(len(b)-len(m)));r=call(entry,q)
    self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());x.unlink()
    r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main()
