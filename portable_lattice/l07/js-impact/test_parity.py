import json,random,subprocess,sys,unittest
from pathlib import Path
P=Path(__file__).parent;ROOT=P.parents[2]
def run(raw):
    return [subprocess.run(c,input=raw,capture_output=True,cwd=ROOT,timeout=15) for c in [['node',str(P/'cli.mjs')],[sys.executable,'-B','-m','portable_lattice.l07.impact.impact_audit']]]
def spec(b,a,c,pk=['id'],ck=['fk']):return dict(parents_before=b,parents_after=a,children=c,parent_keys=pk,child_keys=ck)
def independent(rows,children,pk,ck):
    def key(r,ks):return tuple((type(r[k]).__name__,r[k]) for k in ks)
    result=[]
    for r in children:
        if any(k not in r for k in ck):result.append('absent')
        elif any(r[k] is None for k in ck):result.append('null')
        else:
            n=sum(all(k in p and p[k] is not None for k in pk) and key(p,pk)==key(r,ck) for p in rows)
            result.append('orphan' if n==0 else 'valid' if n==1 else 'ambiguous')
    return result
class Parity(unittest.TestCase):
    def compare(self,q):
        a,b=run(json.dumps(q,ensure_ascii=True).encode());self.assertEqual((a.returncode,b.returncode),(0,0),(a.stderr,b.stderr))
        x=json.loads(a.stdout);y=json.loads(b.stdout);expected=dict(before=y['before']['receipt'],after=y['after']['receipt'],matrix=y['matrix'],indices=y['indices'],changed_indices=y['changed_indices'],counts=y['counts'])
        self.assertEqual(x,expected)
        for side in ('before','after'):
            self.assertEqual([r['status'] for r in x[side]['children']],independent(q['parents_'+side],q['children'],q['parent_keys'],q['child_keys']))
    def test_generated(self):
        rng=random.Random(719)
        values=[True,False,1,0,-1,'1','',None,'é','😀']
        for _ in range(110):
            def rows(keys):return [{k:rng.choice(values) for k in keys if rng.randrange(4)} for i in range(rng.randrange(8))]
            self.compare(spec(rows(['a','b']),rows(['a','b']),rows(['x','y']),['a','b'],['x','y']))
    def test_boundaries(self):
        for q in [spec([],[],[]),spec([{'id':2**53-1},{'id':-(2**53-1)}],[],[{'fk':2**53-1},{'fk':-(2**53-1)}]),spec([{'id':True},{'id':1}],[{'id':1}],[{'fk':True},{'fk':1}]),spec([{'id':'😀'*4096}],[],[{'fk':'😀'*4096}]),spec([{'id':i} for i in range(10000)],[],[{'fk':9999}]),spec([{'__proto__':1}],[{'__proto__':2}],[{'constructor':1}],['__proto__'],['constructor'])]:
            self.compare(q)
    def test_refused(self):
        cases=[spec([{'id':2**53}],[],[]),spec([],[],[{'fk':[]}]),spec([{'id':'\ud800'}],[],[]),spec([],[],[],['id','id'],['fk','fk']),spec([],[],[],[' '],['fk']),spec([{'id':i} for i in range(10001)],[],[]),spec([{'id':1,'v':'x'*4097}],[],[]),spec([],[],[],['id'],['x','y'])]
        for raw in [json.dumps(q).encode() for q in cases]+[b'{"x":1,"x":2}',b'\xff',b'{}',b' '*4194305]:
            a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(2,2))
        for n in ['1.0','1e0','-0','1e309']:
            raw=('{"parents_before":[{"id":'+n+'}],"parents_after":[],"children":[],"parent_keys":["id"],"child_keys":["fk"]}').encode()
            self.assertEqual(run(raw)[0].returncode,2)
    def test_fixture(self):
        raw=(P/'example.json').read_bytes();self.compare(json.loads(raw));self.assertEqual(run(raw)[0].stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
