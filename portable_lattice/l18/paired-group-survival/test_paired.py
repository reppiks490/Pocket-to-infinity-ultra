import copy, hashlib, json, random, subprocess, sys, unittest, tempfile, shutil
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent
E=P.parent/'version-frontier-delta'/'version_frontier_delta.py'
C=P.parent/'dependence-frontier'/'group_frontier.py'
F=P/'paired_group_survival.py'
def run(p,v,ok=True):
    raw=v if isinstance(v,bytes) else json.dumps(v).encode()
    r=subprocess.run([sys.executable,'-I','-B',str(p)],input=raw,capture_output=True,timeout=20)
    if ok:
        assert r.returncode==0,r.stderr
        return json.loads(r.stdout)
    assert r.returncode==2 and not r.stdout,(r.returncode,r.stdout,r.stderr)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
def make(old,new,pairs,k=2):
    req={}
    for side,rows in [('old',old),('new',new)]:
        claims=[];groups=[]
        for i,(g,lo,hi) in enumerate(rows):
            s=f's{i}'
            claims.append(dict(source_id=s,revision_id=side,measurement_id='m',unit='u',window_start='2026-01-01T00:00:00Z',window_end='2026-01-01T00:01:00Z',lower=str(lo),upper=str(hi)))
            groups.append(dict(source_id=s,dependence_group_id=g))
        q=dict(group_id=side,claims=claims,source_groups=groups)
        req[side]=dict(scenario_revision_id=side,frontier_request=q,receipt_sha256=digest(run(C,q)))
    req['target_k']=str(k)
    return dict(version_request=req,version_receipt_sha256=digest(run(E,req)),group_pairs=[dict(old_group_id=a,new_group_id=b) for a,b in pairs])
def direct(old,new,pairs,k,r):
    xs=sorted({Fraction(x) for _,a,b in old+new for x in (a,b)})
    cells=[(x,x,x) for x in xs]+[(a,b,(a+b)/2) for a,b in zip(xs,xs[1:])]
    cells.sort(key=lambda z:(z[0],z[1]))
    assert len(cells)==len(r['atoms'])
    for (a,b,x),actual in zip(cells,r['atoms']):
        o={g for g,l,h in old if Fraction(l)<=x<=Fraction(h)}
        n={g for g,l,h in new if Fraction(l)<=x<=Fraction(h)}
        z=[(u in o,v in n) for u,v in sorted(pairs)]
        counts=dict(both=z.count((True,True)),old_only=z.count((True,False)),new_only=z.count((False,True)),neither=z.count((False,False)))
        assert actual['pair_counts']==counts
        assert actual['unmatched_old_active']==len(o-{u for u,v in pairs})
        assert actual['unmatched_new_active']==len(n-{v for u,v in pairs})
        assert actual['classification']==('both_paired_target' if counts['both']>=k else 'both_without_paired_target' if len(o)>=k and len(n)>=k else 'old_only' if len(o)>=k else 'new_only' if len(n)>=k else 'neither')
        assert (Fraction(actual['lower']),Fraction(actual['upper']))==(a,b)
class Tests(unittest.TestCase):
    def test_falsifier(self):
        old=[('A',0,1),('B',0,1),('C',3,4),('D',3,4)]
        swapped=[('A',3,4),('B',3,4),('C',0,1),('D',0,1)]
        pairs=[(g,g) for g,_,_ in old]
        a=run(F,make(old,old,pairs));b=run(F,make(old,swapped,pairs))
        self.assertEqual(a['original_both_regions'],b['original_both_regions'])
        self.assertEqual(len(a['class_regions']['both_paired_target']),2)
        self.assertEqual(b['class_regions']['both_paired_target'],[])
        direct(old,swapped,pairs,2,b)
    def test_partial_and_touch(self):
        a=[('a',0,1),('b',1,2)];b=[('x',1,3),('y',0,1)]
        q=make(a,b,[('a','x')],1);r=run(F,q)
        self.assertEqual(r['class_regions']['both_paired_target'],[dict(lower='1',upper='1',lower_closed=True,upper_closed=True)])
        direct(a,b,[('a','x')],1,r)
    def test_target_above_pairs(self):
        a=[('a',0,1),('b',0,1)];q=make(a,a,[('a','a')],2)
        self.assertEqual(run(F,q)['class_regions']['both_paired_target'],[])
    def test_seeded(self):
        rng=random.Random(41)
        for _ in range(16):
            def rows(prefix):
                return [(prefix+str(i%3),*sorted([rng.randint(-3,3),rng.randint(-3,3)])) for i in range(4)]
            a,b=rows('o'),rows('n');pairs=[('o0','n2'),('o1','n0'),('o2','n1')]
            direct(a,b,pairs,2,run(F,make(a,b,pairs)))
    def test_refusal(self):
        a=[('a',0,1),('b',0,1)];q=make(a,a,[('a','a')])
        for change in ['stale','duplicate','unknown','empty','extra']:
            v=copy.deepcopy(q)
            if change=='stale':v['version_receipt_sha256']='0'*64
            elif change=='duplicate':v['group_pairs']*=2
            elif change=='unknown':v['group_pairs'][0]['new_group_id']='z'
            elif change=='empty':v['group_pairs']=[]
            else:v['extra']=True
            run(F,v,False)
    def test_lexical(self):
        for x in [b'{"x":1}',b'{"x":"a","x":"b"}',b'\xff',b' '* (4*1024*1024+1)]:run(F,x,False)
    def test_dependency_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'portable_lattice'/'l18'
            shutil.copytree(P.parent,dest)
            marker=Path(tmp)/'marker'
            dep=dest/'version-frontier-delta'/'version_frontier_delta.py'
            dep.write_bytes(dep.read_bytes()+("\nopen("+repr(str(marker))+",'w').close()\n").encode())
            run(dest/P.name/F.name,{},False)
            self.assertFalse(marker.exists())
    def test_pair_permutation(self):
        a=[('a',0,1),('b',0,1)];p=[('b','a'),('a','b')]
        q=make(a,a,p);r=run(F,q);q['group_pairs'].reverse();s=run(F,q)
        self.assertEqual(r['atoms'],s['atoms'])
        self.assertEqual(r['class_regions'],s['class_regions'])
if __name__=='__main__':unittest.main()
