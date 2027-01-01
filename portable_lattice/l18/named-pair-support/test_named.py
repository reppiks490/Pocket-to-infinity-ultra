import copy,itertools,json,pathlib,random,sys,subprocess,tempfile,shutil,unittest,importlib.util
from fractions import Fraction
from collections import Counter
P=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('named',P/'named.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
def make(old,new,pairs,k=2):
 req={}
 for side,rows in [('old',old),('new',new)]:
  claims=[];groups=[]
  for i,(g,lo,hi) in enumerate(rows):
   sid=f's{i}';claims.append(dict(source_id=sid,revision_id=side,measurement_id='m',unit='u',window_start='2026-01-01T00:00:00Z',window_end='2026-01-01T00:01:00Z',lower=str(lo),upper=str(hi)))
   groups.append(dict(source_id=sid,dependence_group_id=g))
  q=dict(group_id=side,claims=claims,source_groups=groups)
  req[side]=dict(scenario_revision_id=side,frontier_request=q,receipt_sha256=M.F.sha(M.F.E.C.audit(q)))
 req['target_k']=str(k)
 return dict(version_request=req,version_receipt_sha256=M.F.sha(M.F.E.audit(req)),group_pairs=[dict(old_group_id=a,new_group_id=b) for a,b in pairs])
def query(name,pairs):return dict(name=name,pairs=[dict(old_group_id=a,new_group_id=b) for a,b in pairs])
def bind(f,queries):return dict(paired=f,paired_sha256=M.F.sha(M.F.audit(f)),queries=queries)
def fixture(swap=False):
 a=[('A',0,0),('B',2 if swap else 0,2 if swap else 0),('C',0 if swap else 2,0 if swap else 2),('D',2,2)]
 pairs=[(g,g) for g,_,_ in a];return bind(make(a,a,pairs),[query('AB',[('A','A'),('B','B')]),query('CD',[('C','C'),('D','D')])])
def cli(q):return subprocess.run([sys.executable,'-I','-B',str(P/'named.py')],input=M.F.canon(q),capture_output=True)
class Tests(unittest.TestCase):
 def test_falsifier(self):
  a,b=M.audit(fixture()),M.audit(fixture(True))
  self.assertEqual(a['paired_cardinality_histogram'],b['paired_cardinality_histogram'])
  self.assertEqual(a['query_profiles'][0]['singleton_count'],1);self.assertEqual(b['query_profiles'][0]['singleton_count'],0)
  self.assertEqual(a['all_queries']['regions'],[]);self.assertEqual(b['all_queries']['regions'],[])
 def test_seeded_oracle(self):
  rng=random.Random(20270101)
  for _ in range(40):
   a=[(f'o{i}',*sorted([rng.randint(-3,3),rng.randint(-3,3)])) for i in range(4)]
   b=[(f'n{i}',*sorted([rng.randint(-3,3),rng.randint(-3,3)])) for i in range(4)]
   pairs=[(f'o{i}',f'n{i}') for i in range(4)]
   subs=[pairs[:2],pairs[1:3],pairs[2:]]
   q=bind(make(a,b,pairs),[query(chr(97+i),x) for i,x in enumerate(subs)])
   r=M.audit(q);xs=sorted({Fraction(x) for _,l,h in a+b for x in (l,h)})
   segments=[(x,x,x) for x in xs]+[(l,h,(l+h)/2) for l,h in zip(xs,xs[1:])]
   hist=Counter();widths=Counter();points=Counter()
   for l,h,x in segments:
    o={g for g,p,z in a if p<=x<=z};n={g for g,p,z in b if p<=x<=z}
    mask=sum(1<<i for i,ss in enumerate(subs) if all(g in o and j in n for g,j in ss))
    hist[mask]+=1;widths[mask]+=h-l;points[mask]+=l==h
   self.assertEqual({v['mask']:v['point_atoms']+v['open_span_atoms'] for v in r['occupied_masks']},hist)
   for v in r['occupied_masks']:self.assertEqual(Fraction(v['coordinate_width']),widths[v['mask']])
   # Independent literal interval intersection for nominated pair groups.
   aa={g:(Fraction(l),Fraction(h)) for g,l,h in a};bb={g:(Fraction(l),Fraction(h)) for g,l,h in b}
   for v,ss in zip(r['query_profiles'],subs):
    l=max(max(aa[g][0],bb[j][0]) for g,j in ss);h=min(min(aa[g][1],bb[j][1]) for g,j in ss)
    expect=[dict(lower=str(l),upper=str(h),lower_closed=True,upper_closed=True)] if l<=h else []
    self.assertEqual(v['regions'],expect)
 def test_multi_source_disjoint(self):
  a=[('A',0,1),('A',3,4),('B',0,4)];b=[('X',0,4),('Y',0,4)]
  r=M.audit(bind(make(a,b,[('A','X'),('B','Y')]),[query('both',[('A','X'),('B','Y')])]))
  self.assertEqual(r['query_profiles'][0]['regions'],[dict(lower='0',upper='1',lower_closed=True,upper_closed=True),dict(lower='3',upper='4',lower_closed=True,upper_closed=True)])
 def test_bad(self):
  for mut in (lambda q:q.update(paired_sha256='0'*64),lambda q:q['queries'][0]['pairs'][0].update(old_group_id='unknown'),lambda q:q['queries'][0]['pairs'].append(q['queries'][0]['pairs'][0]),lambda q:q['queries'].append(q['queries'][0]),lambda q:q['queries'][1].update(pairs=q['queries'][0]['pairs']),lambda q:q['queries'][0].update(pairs=[])):
   q=fixture();mut(q);p=cli(q);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
 def test_order(self):
  q=fixture();a=M.audit(q);q['queries'].reverse();q['queries'][0]['pairs'].reverse()
  b=M.audit(q);self.assertEqual(a['query_profiles'],b['query_profiles']);self.assertEqual(a['occupied_masks'],b['occupied_masks'])
 def test_markers(self):
  for rel,_,_ in M.PINS:
   with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice');mark=root/'marker'
    (root/rel).write_text("from pathlib import Path\nPath("+repr(str(mark))+").write_text('bad')\n")
    r=subprocess.run([sys.executable,'-I','-B',str(root/'portable_lattice/l18/named-pair-support/named.py')],input=b'{}',capture_output=True)
    self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'');self.assertFalse(mark.exists())
 def test_cli(self):
  q=fixture();r=cli(q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,M.F.canon(M.audit(q))+b'\n')
 def test_all_queries_singleton(self):
  a=[('A',0,1),('B',1,2),('C',1,3)]
  pairs=[(g,g) for g,_,_ in a];r=M.audit(bind(make(a,a,pairs),[query('AB',pairs[:2]),query('BC',pairs[1:])]))
  self.assertEqual(r['all_queries']['regions'],[dict(lower='1',upper='1',lower_closed=True,upper_closed=True)])
  self.assertEqual(r['all_queries']['singleton_count'],1);self.assertEqual(r['all_queries']['coordinate_width'],'0')
 def test_caps(self):
  a=[(f'A{i}',0,1) for i in range(8)];pairs=[(g,g) for g,_,_ in a]
  qs=[query(f'q{i}',pairs[:i+1]) for i in range(8)]
  q=bind(make(a,a,pairs),qs);r=M.audit(q);self.assertEqual(r['query_count'],8);self.assertEqual(r['occupied_masks'][0]['mask'],255)
  q['queries'].append(query('extra',pairs[-1:]));self.assertEqual(cli(q).returncode,2)
 def test_511_atoms_and_transport(self):
  a=[(f'a{i}',4*i,4*i+1) for i in range(64)];b=[(f'b{i}',4*i+2,4*i+3) for i in range(64)]
  pairs=[(f'a{i}',f'b{i}') for i in range(64)];r=M.audit(bind(make(a,b,pairs),[query('q',pairs[:8])]))
  self.assertEqual(r['atom_count'],511);self.assertEqual(r['query_profiles'][0]['regions'],[])
  for raw in (b'{"x":1}',b'{"x":"a","x":"b"}',b'\xff',b'{}',b' '*(M.MAX_BYTES+1)):
   p=subprocess.run([sys.executable,'-I','-B',str(P/'named.py')],input=raw,capture_output=True)
   self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
if __name__=='__main__':unittest.main()
