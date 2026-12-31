import json,random,subprocess,sys,unittest
from pathlib import Path
from collections import Counter
P=Path(__file__).parent;ROOT=P.parents[2]
def run(raw):
    return [subprocess.run(c,input=raw,capture_output=True,cwd=ROOT,timeout=25) for c in [['node',str(P/'cli.mjs')],[sys.executable,'-B','-m','portable_lattice.l08.crosswalk']]]
def canonical(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def typed(x):return ({bool:'boolean',int:'integer',float:'real',str:'string'}[type(x)],0.0 if type(x) is float and x==0 else x)
def spec(src,tgt,edges,selected='v1',mode='one_to_one'):return dict(source_vocab=src,target_vocab=tgt,selected_version=selected,cardinality=mode,edges=edges)
def edge(a,b,v='v1'):return dict(source=a,target=b,version=v)
def oracle(q):
    src={typed(x) for x in q['source_vocab']};tgt={typed(x) for x in q['target_vocab']};sel=q['selected_version'];mode=q['cardinality']
    versions=sorted({sel}|{x['version'] for x in q['edges']});maps={};receipts={}
    for v in versions:
        cnt=Counter((typed(e['source']),typed(e['target'])) for e in q['edges'] if e['version']==v)
        f={a:{b for a2,b in cnt if a2==a and b in tgt} for a in src};f={a:b for a,b in f.items() if b}
        rev={b:{a for a,bs in f.items() if b in bs} for b in tgt};rev={b:a for b,a in rev.items() if a}
        duplicates=[dict(source=a[1],target=b[1],count=n) for (a,b),n in sorted(cnt.items()) if n>1]
        unknown=[dict(source=a[1],target=b[1],count=n,unknown_source=a not in src,unknown_target=b not in tgt) for (a,b),n in sorted(cnt.items()) if a not in src or b not in tgt]
        conflict=[dict(source=a[1],targets=[b[1] for b in sorted(bs)]) for a,bs in sorted(f.items()) if len(bs)>1]
        cardinality=[dict(target=b[1],sources=[a[1] for a in sorted(aa)]) for b,aa in sorted(rev.items()) if len(aa)>1 and mode=='one_to_one']
        missing=[a[1] for a in sorted(src-set(f))];uncovered=[b[1] for b in sorted(tgt-set(rev))]
        receipts[v]=dict(counts=dict(edges=sum(cnt.values()),unique_valid_edges=sum(map(len,f.values())),mapped_sources=len(f),covered_targets=len(rev)),unmapped_sources=missing,uncovered_targets=uncovered,duplicate_edges=duplicates,unknown_edges=unknown,conflicting_sources=conflict,cardinality_violations=cardinality,valid=not any((missing,uncovered,duplicates,unknown,conflict,cardinality)))
        maps[v]=f
    diffs=[dict(version=v,source=a[1],other_targets=[b[1] for b in sorted(maps[v][a])],selected_targets=[b[1] for b in sorted(maps[sel][a])]) for v in versions if v!=sel for a in sorted(set(maps[sel])&set(maps[v])) if maps[sel][a]!=maps[v][a]]
    present=bool(receipts[sel]['counts']['edges'])
    return dict(selected_version=sel,selected_version_present=present,cardinality=mode,valid=present and receipts[sel]['valid'],selected=receipts[sel],other_versions=[dict(version=v,audit=receipts[v]) for v in versions if v!=sel],version_differences=diffs)
class Crosswalk(unittest.TestCase):
    def compare(self,raw):
        a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(0,0),(a.stderr,b.stderr));x,y=json.loads(a.stdout),json.loads(b.stdout)
        self.assertEqual(canonical(x),canonical(y));self.assertEqual(canonical(x),canonical(oracle(json.loads(raw))))
    def test_generated(self):
        rng=random.Random(385);v=[False,True,0,1,-3,0.0,1.0,2.5,'0','é','😀','\ue000','',2**100]
        for _ in range(110):
            a=rng.sample(v,rng.randrange(8));b=rng.sample(v,rng.randrange(8));edges=[edge(rng.choice(v),rng.choice(v),rng.choice(['v1','v2','é'])) for i in range(rng.randrange(22))]
            self.compare(canonical(spec(a,b,edges,rng.choice(['v1','v2','absent']),rng.choice(['one_to_one','many_to_one']))).encode())
    def test_boundaries(self):
        for q in [spec([],[],[]),spec([False,0,0.0,'0'],[True,1,1.0,'1'],[edge(False,True),edge(0,1),edge(-0.0,1.0),edge('0','1')]),spec([2**2048-1,-(2**2048-1)],['a'],[edge(2**2048-1,'a')]),spec(['😀'*128],['é'*256],[edge('😀'*128,'é'*256)]),spec(list(range(1000)),[],[]),spec(['a'],['b'],[edge('a','b')]*10000),spec(['a'],['b'],[edge('a','b','v'+str(i)) for i in range(32)],selected='v0')]:
            self.compare(canonical(q).encode())
    def test_lexical(self):
        for token in ['0.'+'0'*618,'1e+'+'0'*616+'1','1e-999','-0.0','1.0','1e0','1.7976931348623157e308','4.9406564584124654e-324','1000000000000000000000.0']:
            raw=('{"source_vocab":['+token+'],"target_vocab":["x"],"selected_version":"v1","cardinality":"one_to_one","edges":[{"source":'+token+',"target":"x","version":"v1"}]}').encode()
            self.compare(raw)
    def test_invalid(self):
        bad=[spec([0.0,-0.0],[],[]),spec([True,True],[],[]),spec([None],[],[]),spec([[]],[],[]),spec([2**2048],[],[]),spec(['😀'*129],[],[]),spec(['\ud800'],[],[]),spec([],[],[],selected=' '),spec([],[],[],mode='unknown'),spec(list(range(1001)),[],[]),spec([],[],[edge(1,2)]*10001),spec([],[],[edge(1,2,'v'+str(i)) for i in range(32)],selected='other')]
        raws=[canonical(q).encode() for q in bad]+[b'\xff',b'{}',b'{"source_vocab":[],"source_vocab":[]}',b' '*2097153]
        for n in ['0.'+'0'*619,'1e999','NaN','1'*621]:
            raws.append(('{"source_vocab":['+n+'],"target_vocab":[],"selected_version":"v1","cardinality":"one_to_one","edges":[]}').encode())
        for raw in raws:
            a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(2,2))
    def test_cap(self):
        raw=canonical(spec([],[],[])).encode();padded=raw+b' '*(2097152-len(raw))
        self.compare(padded)
        for p in run(padded+b' '):self.assertEqual(p.returncode,2)
    def test_fixture(self):
        raw=(P/'example.json').read_bytes();self.compare(raw);self.assertEqual(run(raw)[0].stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
