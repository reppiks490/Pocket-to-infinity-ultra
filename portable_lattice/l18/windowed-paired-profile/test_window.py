import copy,json,random,pathlib,sys,subprocess,tempfile,shutil,unittest,importlib.util
from fractions import Fraction
from collections import Counter
P=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('window',P/'window.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
def make(old,new,pairs,k=1):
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
def win(label,l,h,lc=True,uc=True):return dict(label=label,lower=str(l),upper=str(h),lower_closed=lc,upper_closed=uc)
def bind(f,windows,ks):return dict(paired=f,paired_sha256=M.F.sha(M.F.audit(f)),windows=windows,thresholds=[str(k) for k in ks])
def fixture():
 f=make([('a',0,1),('b',1,2)],[('x',1,3),('y',0,1)],[('a','x')])
 return bind(f,[win('closed',0,1),win('open',0,1,True,False),win('point',1,1)],[1,2])
def cli(q):return subprocess.run([sys.executable,'-I','-B',str(P/'window.py')],input=M.F.canon(q),capture_output=True)
class Tests(unittest.TestCase):
 def test_singleton(self):
  r=M.audit(fixture());a,b,c=r['windows']
  self.assertEqual(a['window_width'],'1');self.assertEqual(b['window_width'],'1')
  self.assertEqual(a['thresholds'][0]['coordinate_width'],'0');self.assertEqual(b['thresholds'][0]['coordinate_width'],'0')
  self.assertEqual(a['thresholds'][0]['singleton_count'],1);self.assertEqual(b['thresholds'][0]['singleton_count'],0)
  self.assertEqual(c['thresholds'][0]['regions'],[dict(lower='1',upper='1',lower_closed=True,upper_closed=True)])
 def test_clipped_open(self):
  f=make([('a',0,2),('b',0,2)],[('a',0,2),('b',0,2)],[('a','a'),('b','b')],2)
  r=M.audit(bind(f,[win('inside','0.25','1.75',False,True)],[1,2,3]))['windows'][0]
  self.assertEqual(r['thresholds'][1]['regions'],[dict(lower='1/4',upper='7/4',lower_closed=False,upper_closed=True)])
  self.assertEqual(r['thresholds'][1]['coordinate_width'],'3/2');self.assertEqual(r['thresholds'][2]['regions'],[])
 def test_seeded_oracle(self):
  rng=random.Random(20261231)
  for _ in range(40):
   a=[(f'o{i}',*sorted([rng.randint(-4,4),rng.randint(-4,4)])) for i in range(4)]
   b=[(f'n{i}',*sorted([rng.randint(-4,4),rng.randint(-4,4)])) for i in range(4)]
   pairs=[(f'o{i}',f'n{i}') for i in range(3)]
   xs=sorted({Fraction(x) for _,l,h in a+b for x in (l,h)})
   lo,hi=sorted(rng.sample(xs,2)) if len(xs)>=2 else (xs[0],xs[0]);lc,uc=(True,True) if lo==hi else (bool(rng.randrange(2)),bool(rng.randrange(2)))
   f=make(a,b,pairs);w=win('q',lo,hi,lc,uc)
   r=M.audit(bind(f,[w],[1,2,3]))['windows'][0]
   points=[x for x in xs if lo<=x<=hi];segments=[(x,x,x) for x in points if (x!=lo or lc) and (x!=hi or uc)]+[(x,y,(x+y)/2) for x,y in zip(points,points[1:])]
   widths=Counter();pts=Counter();spans=Counter()
   for l,h,x in segments:
    o={g for g,p,z in a if p<=x<=z};n={g for g,p,z in b if p<=x<=z};k=sum(g in o and j in n for g,j in pairs)
    widths[k]+=h-l;pts[k]+=l==h;spans[k]+=l!=h
   hist={z['paired_support']:z for z in r['histogram']}
   for k in range(4):
    self.assertEqual((Fraction(hist[k]['coordinate_width']),hist[k]['point_atoms'],hist[k]['open_span_atoms']),(widths[k],pts[k],spans[k]))
   from itertools import combinations
   aa={g:(Fraction(l),Fraction(h)) for g,l,h in a};bb={g:(Fraction(l),Fraction(h)) for g,l,h in b}
   intervals=[(max(aa[g][0],bb[j][0]),min(aa[g][1],bb[j][1])) for g,j in pairs]
   for t in r['thresholds']:
    self.assertEqual(Fraction(t['coordinate_width']),sum(widths[k] for k in range(t['target_k'],4)))
    # Independent exact union of all k-subset pair-interval intersections,
    # clipped with explicit boundary closure. No atom-based reconstruction.
    parts=[]
    for combo in combinations(intervals,t['target_k']):
     l=max([lo]+[z[0] for z in combo]);h=min([hi]+[z[1] for z in combo])
     left=(l!=lo or lc);right=(h!=hi or uc)
     if l<h or l==h and left and right:parts.append((l,h,left,right))
    union=[]
    for z in sorted(parts,key=lambda x:(x[0],not x[2],x[1])):
     if not union or z[0]>union[-1][1] or z[0]==union[-1][1] and not(z[2] or union[-1][3]):union.append(list(z));continue
     cur=union[-1]
     if z[0]==cur[0]:cur[2]|=z[2]
     if z[1]>cur[1]:cur[1],cur[3]=z[1],z[3]
     elif z[1]==cur[1]:cur[3]|=z[3]
    self.assertEqual(t['regions'],[dict(lower=str(l),upper=str(h),lower_closed=cl,upper_closed=cr) for l,h,cl,cr in union])
 def test_bad(self):
  for mut in (lambda q:q.update(paired_sha256='0'*64),lambda q:q['windows'][0].update(lower='-1'),lambda q:q['windows'][0].update(lower_closed=1),lambda q:q['windows'][2].update(upper_closed=False),lambda q:q['windows'][0].update(lower='1/2'),lambda q:q['windows'].append(q['windows'][0]),lambda q:q.update(thresholds=['1','1']),lambda q:q.update(thresholds=['0'])):
   q=fixture();mut(q);r=cli(q);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
 def test_markers(self):
  for rel,_,_ in M.PINS:
   with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice');mark=root/'marker'
    (root/rel).write_text("from pathlib import Path\nPath("+repr(str(mark))+").write_text('bad')\n")
    r=subprocess.run([sys.executable,'-I','-B',str(root/'portable_lattice/l18/windowed-paired-profile/window.py')],input=b'{}',capture_output=True)
    self.assertEqual(r.returncode,2);self.assertFalse(mark.exists());self.assertEqual(r.stdout,b'')
 def test_cli(self):
  q=fixture();r=cli(q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,M.F.canon(M.audit(q))+b'\n')
 def test_cut_points(self):
  f=make([('a','0','1'),('b','0','1')],[('a','0','1'),('b','0','1')],[('a','a')])
  r=M.audit(bind(f,[win('tiny','0.00000000000000000000000000000001','0.00000000000000000000000000000002')],[1,64]))['windows'][0]
  self.assertEqual(r['thresholds'][0]['coordinate_width'],'1/100000000000000000000000000000000')
  self.assertEqual(r['thresholds'][0]['regions'][0]['lower'],'1/100000000000000000000000000000000')
  self.assertEqual(r['thresholds'][1]['regions'],[])
 def test_caps(self):
  f=make([('a',0,1),('b',0,1)],[('a',0,1),('b',0,1)],[('a','a')])
  q=bind(f,[win(f'w{i}',0,1) for i in range(8)],list(range(1,9)));r=M.audit(q)
  self.assertEqual(r['window_count'],8);self.assertFalse(r['windows_pooled'])
  q['windows'].append(win('extra',0,1));self.assertEqual(cli(q).returncode,2)
  q['windows'].pop();q['thresholds'].append('9');self.assertEqual(cli(q).returncode,2)
 def test_511_atom_boundary(self):
  a=[(f'a{i}',4*i,4*i+1) for i in range(64)];b=[(f'b{i}',4*i+2,4*i+3) for i in range(64)]
  f=make(a,b,[(f'a{i}',f'b{i}') for i in range(64)])
  r=M.audit(bind(f,[win('full',0,255),win('clipped','0.5','254.5',False,False)],[1,64]))
  self.assertEqual(r['windows'][0]['atom_count'],511);self.assertEqual(r['windows'][0]['max_paired_support'],0)
  self.assertEqual(r['windows'][1]['window_width'],'254')
 def test_transport(self):
  for raw in (b'{"a":1}',b'{"a":"x","a":"y"}',b'\xff',b'{}',b' '*(M.MAX_BYTES+1)):
   r=subprocess.run([sys.executable,'-I','-B',str(P/'window.py')],input=raw,capture_output=True)
   self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
if __name__=='__main__':unittest.main()
