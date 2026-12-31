import itertools,json,random,subprocess,sys,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).parent; ROOT=P.parents[2]
O,M,I,U='eligible_observed','eligible_missing','ineligible','unknown'
def run(raw):
    return [subprocess.run(c,input=raw,capture_output=True,cwd=ROOT,timeout=15) for c in [['node',str(P/'cli.mjs')],[sys.executable,'-B','-m','portable_lattice.l12.balanced.balanced_panel']]]
def request(ids,waves,selected,vectors):
    return dict(roster=list(ids),waves=waves,selected_waves=selected,records=[dict(id=i,wave=w,eligible=s!=I,observed=s==O) for i,v in zip(ids,vectors) for w,s in zip(waves,v) if s!=U])
def ratio(n,d):return dict(numerator=n,denominator=d,ratio=str(Fraction(n,d)) if d else None)
class TestBalanced(unittest.TestCase):
    def compare(self,q):
        a,b=run(json.dumps(q,ensure_ascii=True).encode());self.assertEqual(a.returncode,0,a.stderr);self.assertEqual(b.returncode,0,b.stderr)
        r=json.loads(b.stdout);del r['l12_source_sha256'];del r['l12_full_audit_sha256'];self.assertEqual(json.loads(a.stdout),r);return r
    def test_generated(self):
        rng=random.Random(912)
        for _ in range(110):
            ids=[str(x) for x in range(rng.randrange(9))];waves=[str(x) for x in range(1,rng.randrange(2,8))];selected=[x for x in waves if rng.randrange(2)] or waves[:1]
            vec=[[rng.choice([O,M,I,U]) for _ in waves] for _ in ids]
            q=request(ids,waves,selected,vec);rng.shuffle(q['records']);rng.shuffle(q['roster']);r=self.compare(q)
            data={i:[v[waves.index(w)] for w in selected] for i,v in zip(ids,vec)}
            known=sorted(i for i,v in data.items() if all(s in (O,M) for s in v));obs=sorted(i for i,v in data.items() if all(s==O for s in v))
            self.assertEqual(r['cohorts']['all_eligible_ids'],known);self.assertEqual(r['cohorts']['balanced_observed_ids'],obs)
            self.assertEqual(r['fractions']['balanced_of_all_eligible'],ratio(len(obs),len(known)))
            for row in r['id_states']:
                v=data[row['id']];self.assertEqual(row['states'],v);self.assertEqual(row['classification'],'ineligible' if I in v else 'unknown_eligibility' if U in v else 'known_eligible_missing' if M in v else 'balanced_observed')
            for p in r['pairs']:
                i,j=(selected.index(p[k]) for k in ('left_wave','right_wave'))
                self.assertEqual(p['eligible_both_ids'],sorted(k for k,v in data.items() if v[i] in (O,M) and v[j] in (O,M)))
                self.assertEqual(p['observed_both_ids'],sorted(k for k,v in data.items() if v[i]==v[j]==O))
    def test_boundary(self):
        for q in [request([],['w'],['w'],[]),request(['a'],['w'],['w'],[[U]]),request(['a','é','😀','\ue000','e\u0301'],['x','z'],['x','z'],[[O,M],[I,U],[U,O],[M,I],[O,O]]),
                  request([str(i) for i in range(512)],[str(i) for i in range(64)],['0','63'],[[U]*64]*512),
                  request([str(i) for i in range(512)],[str(i) for i in range(16)],[str(i) for i in range(16)],[[O]*16]*512),
                  request(['a'],['w1','w2'],['w1'],[[U,O]]),
                  request(['\ufeff'],['w'],['w'],[[O]]),request(['x'*128],['w'],['w'],[[O]])]:
            self.compare(q)
    def test_invalid(self):
        q=request(['a'],['x','y'],['x','y'],[[O,M]])
        cases=[dict(q,roster=['a','a']),dict(q,roster=['\ud800']),dict(q,roster=['\u0085']),dict(q,roster=['x'*129]),dict(q,selected_waves=['y','x']),dict(q,selected_waves=[]),dict(q,waves=['x','x']),dict(q,records=q['records']*2),dict(q,records=[dict(id='a',wave='y',eligible=False,observed=True)]),dict(q,records=[dict(id='a',wave='x',eligible=1,observed=False)]),dict(q,records=[dict(id='b',wave='x',eligible=True,observed=True)]),dict(q,records=[dict(id='a',wave='z',eligible=True,observed=True)]),dict(q,roster=[str(i) for i in range(513)]),dict(q,waves=[str(i) for i in range(65)]),dict(q,selected_waves=['x']*17),dict(q,records=q['records']*4097),dict(q,extra=True)]
        raws=[json.dumps(x).encode() for x in cases]+[b'\xff',b'{}',b'{"roster":[],"roster":[],"waves":["w"],"selected_waves":["w"],"records":[]}',b'{"roster":[1e0],"waves":["w"],"selected_waves":["w"],"records":[]}',b' '*1048577]
        for raw in raws:
            for p in run(raw):self.assertEqual((p.returncode,p.stdout),(2,b''))
    def test_example(self):
        q=json.loads((P/'example.json').read_bytes());self.compare(q)
        p=run((P/'example.json').read_bytes())[0];self.assertEqual(p.stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
