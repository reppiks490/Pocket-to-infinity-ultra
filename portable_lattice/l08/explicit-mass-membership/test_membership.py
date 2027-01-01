import copy,hashlib,json,subprocess,sys,unittest,random,tempfile,shutil,itertools
from pathlib import Path
HERE=Path(__file__).resolve().parent;G=HERE.parent/'target-interval-reconciliation/interval_reconciliation.py';A=HERE.parent/'grouped-target-constraints/grouped_constraints.py';B=HERE.parent/'reverse-mass-bounds/reverse_mass_bounds.py';C=HERE.parent/'common-mass/common_mass.py';CLI=HERE/'membership.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def run(path,q,ok=True):
 p=subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=80)
 if ok:assert p.returncode==0,p.stderr;return json.loads(p.stdout),p.stdout
 assert p.returncode==2 and not p.stdout,(p.returncode,p.stderr)
def group(q=None,rules=None):
 q=json.loads((HERE/'base.json').read_bytes()) if q is None else q
 _,o=run(G,q)
 return dict(interval_request=q,interval_receipt_sha256=sha(o.rstrip(b'\n')),constraints=rules or [dict(name='named-y',side='before',categories=['y'],lower=1,upper=1)])
def bind(q,values):
 _,o=run(A,q);return dict(grouped_request=q,grouped_receipt_sha256=sha(o.rstrip(b'\n')),proposal=[dict(category=k,count=v) for k,v in values])
def direct(q,vals,y):
 g=q['interval_request'];c=g['common_request'];idn=lambda x:(type(x).__name__,x)
 v={idn(k):n for k,n in vals};ranges={idn(x['category']):(x['lower'],x['upper']) for x in c['source_bounds']}
 bv=sum(not a<=v[k]<=b for k,(a,b) in ranges.items());total=sum(v.values());tv=not g['total_mass_interval']['lower']<=total<=g['total_mass_interval']['upper']
 p={};e={};i={}
 for s in ('before','after'):
  p[s]={idn(x):0 for x in c[s]['mapping']['target_vocab']}
  for x in c[s]['mapping']['edges']:p[s][idn(x['target'])]+=v[idn(x['source'])]
  e[s]=sum(p[s][idn(x['category'])]!=x['count'] for x in c[s]['target_totals'])
  i[s]=sum(not x['lower']<=p[s][idn(x['category'])]<=x['upper'] for x in g['target_intervals'][s])
 gv=sum(not x['lower']<=sum(p[x['side']][idn(k)] for k in x['categories'])<=x['upper'] for x in q['constraints'])
 assert y['source_bound_violation_count']==bv and y['shared_total_interval_violated']==tv and y['original_target_mismatch_counts']==e and y['target_interval_violation_counts']==i and y['group_constraint_violation_count']==gv
 assert y['joint_exact_member']==(not bv and not any(e.values()))
 assert y['joint_interval_member']==(not bv and not tv and not any(i.values()))
 assert y['grouped_member']==(y['joint_interval_member'] and not gv)
class Tests(unittest.TestCase):
 def test_same_total_distinct_group(self):
  q=group()
  for vals,m in [([('a',0),('b',0),('c',1)],True),([('a',1),('b',0),('c',0)],False)]:
   y,_=run(CLI,bind(q,vals));direct(q,vals,y);self.assertTrue(y['joint_interval_member']);self.assertEqual(y['grouped_member'],m)
 def test_outside_and_shape(self):
  q=group();v=[('a',2),('b',0),('c',0)];y,_=run(CLI,bind(q,v));direct(q,v,y);self.assertFalse(y['grouped_member'])
  valid=bind(q,[('a',1),('b',0),('c',0)])
  for f in [lambda x:x.update(grouped_receipt_sha256='0'*64),lambda x:x['proposal'].pop(),lambda x:x['proposal'][0].update(category='b'),lambda x:x['proposal'][0].update(category='unknown'),lambda x:x['proposal'][0].update(count=True),lambda x:x['proposal'][0].update(count=-1)]:
   z=copy.deepcopy(valid);f(z);run(CLI,z,False)
 def test_seeded(self):
  rng=random.Random(808)
  for _ in range(16):
   rules=[]
   for j in range(rng.randint(1,4)):
    lo=rng.randrange(2);hi=rng.randrange(lo,2);rules.append(dict(name=str(j),side=rng.choice(['before','after']),categories=rng.choice([['x'],['y'],['x','y']]),lower=lo,upper=hi))
   q=group(rules=rules);v=[(k,rng.randrange(3)) for k in 'abc'];y,_=run(CLI,bind(q,v));direct(q,v,y)
 def test_empty_group_pool(self):
  q=group(rules=[dict(name='a',side='before',categories=['y'],lower=1,upper=1),dict(name='b',side='after',categories=['y'],lower=1,upper=1)])
  v=[('a',0),('b',0),('c',1)];y,_=run(CLI,bind(q,v));direct(q,v,y);self.assertEqual(y['domain_classification'],'constraints_infeasible')
 def test_base_infeasible(self):
  g=json.loads((HERE/"base.json").read_bytes())
  for s in ("before","after"):
   for x in g["target_intervals"][s]:x["lower"]=x["upper"]=int(x["category"]=="y")
  q=group(g);v=[("a",0),("b",0),("c",1)];y,_=run(CLI,bind(q,v));direct(q,v,y);self.assertEqual(y["domain_classification"],"base_infeasible");self.assertEqual(y["base_joint_vector_count"],0)
 def test_typed_full_256(self):
  src=[False,0,0.0,'0'];targets=['w','x','y','z'];bounds=[dict(category=x,lower=0,upper=3) for x in src];common=dict(source_vocab=src,source_bounds=bounds)
  for side,version,assigned in (("before","v1",targets),("after","v2",targets[::-1])):
   mapping=dict(source_vocab=src,target_vocab=targets,selected_version=version,cardinality="many_to_one",edges=[dict(source=s,target=t,version=version) for s,t in zip(src,assigned)])
   totals=[dict(category=t,count=1) for t in targets];_,o=run(B,dict(mapping=mapping,target_totals=totals,source_bounds=bounds));common[side]=dict(mapping=mapping,target_totals=totals,receipt_sha256=sha(o.rstrip(b'\n')))
  _,o=run(C,common);g=dict(common_request=common,common_receipt_sha256=sha(o.rstrip(b'\n')),target_intervals={s:[dict(category=t,lower=0,upper=3) for t in targets] for s in ("before","after")},total_mass_interval=dict(lower=0,upper=12))
  q=group(g,[dict(name='typed',side='before',categories=['w','x'],lower=2,upper=2)]);v=list(zip(src,[0,2,3,1]));y,_=run(CLI,bind(q,v));direct(q,v,y);self.assertEqual(y['candidate_vector_count'],256);self.assertTrue(y['grouped_member'])
  z=bind(q,v);z['proposal'][2]['category']=-0.0;run(CLI,z,False)
 def test_wire(self):
  q=bind(group(),[('a',1),('b',0),('c',0)]);raw=canon(q);n=524288+4096
  self.assertEqual(run(CLI,raw+b' '*(n-len(raw)))[0],run(CLI,q)[0])
  for b in [b'{"x":1,"x":2}',b'\xff',raw+b' '*(n+1-len(raw))]:run(CLI,b,False)
 def test_dependency(self):
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)/'portable_lattice'/'l08';shutil.copytree(HERE.parent,d);marker=Path(td)/'marker';p=d/'grouped-target-constraints'/'grouped_constraints.py';p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+").close()\n").encode())
   run(d/HERE.name/CLI.name,{},False);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
