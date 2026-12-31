import json,random,subprocess,sys,unittest
from pathlib import Path
from fractions import Fraction
from collections import Counter
P=Path(__file__).parent;ROOT=P.parents[2]
def run(raw):
    return [subprocess.run(c,input=raw,capture_output=True,cwd=ROOT,timeout=25) for c in [['node',str(P/'cli.mjs')],[sys.executable,'-B','-m','portable_lattice.l01.schema_drift']]]
EMPTY='uncomparable_empty_snapshot'
def oracle(q):
    b,a=q['before'],q['after'];bn,an=len(b),len(a);both=bool(bn and an)
    typ={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
    def stat(rows,k):
        c=Counter(typ[type(r[k])] for r in rows if k in r);p=sum(c.values());n=len(rows)
        return dict(present=p,absent=n-p,null=c.pop('null',0),types=dict(c),required_observed=p==n if n else None)
    def change(x,y):
        if not both:return EMPTY
        d=Fraction(y,an)-Fraction(x,bn);return 'increased' if d>0 else 'decreased' if d<0 else 'unchanged'
    fields=[]
    for k in sorted({k for r in b+a for k in r}):
        x,y=stat(b,k),stat(a,k);bx,ay=set(x['types']),set(y['types'])
        fields.append(dict(field=k,before=x,after=y,presence_change=EMPTY if not both else 'introduced' if not x['present'] else 'removed' if not y['present'] else 'observed_on_both_sides',
          types_added=sorted(ay-bx) if both else [],types_removed=sorted(bx-ay) if both else [],absent_rate_change=change(x['absent'],y['absent']),null_rate_change=change(x['null'],y['null'])))
    return dict(schema='pocket.lattice.l01.observed_schema_drift.v1',observation_only=True,rows_before=bn,rows_after=an,comparison_available=both,fields=fields)
class Schema(unittest.TestCase):
    def compare(self,raw):
        a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(0,0),(a.stderr,b.stderr));x=json.loads(a.stdout);self.assertEqual(x,json.loads(b.stdout));self.assertEqual(x,oracle(json.loads(raw)))
    def test_generated(self):
        rng=random.Random(319);vals=[None,False,True,0,1,1.0,0.0,-0.0,1e-300,2**53-1,'秘密😀','foo']
        for _ in range(110):
            def rows():return [{k:rng.choice(vals) for k in ['','a','z','é','😀','\ue000'] if rng.randrange(3)} for _ in range(rng.randrange(12))]
            self.compare(json.dumps(dict(before=rows(),after=rows()),ensure_ascii=True).encode())
    def test_boundaries(self):
        for q in [dict(before=[],after=[]),dict(before=[],after=[{'x':1}]),dict(before=[{'x':None}],after=[]),dict(before=[{'😀'*32:'😀'*1024}],after=[{}]),dict(before=[{'x':2**53-1}]*1000,after=[{'x':-2**53+1}]),dict(before=[{str(i):True for i in range(128)}],after=[{}]),dict(before=[{'__proto__':True,'constructor':1}],after=[{'__proto__':None}]),dict(before=[{}, {'x':None}],after=[{'x':None},{'x':1},{},{ }])]:
            self.compare(json.dumps(q,ensure_ascii=True).encode())
    def test_lexemes(self):
        for n in ['1.0','1e0','-0.0','-0','0e-99999','1e-99999','1.7976931348623157e308','4.9406564584124654e-324','0.'+'0'*4096+'1','1e+'+'0'*4096+'1','0.'+'9'*25000]:
            self.compare(('{"before":[{"x":'+n+'}],"after":[{"x":1}]}').encode())
    def test_invalid(self):
        bad=[dict(before=[{'x':2**53}],after=[]),dict(before=[{'x':[]}],after=[]),dict(before=[{'x':'\ud800'}],after=[]),dict(before=[{'😀'*33:1}],after=[]),dict(before=[{'x':'😀'*1025}],after=[]),dict(before=[{}]*1001,after=[]),dict(before=[{str(i):None for i in range(129)}],after=[]),dict(before=[{str(i):None for i in range(128)}],after=[{'new':1}]),dict(before=[[]],after=[]),dict(before=[],after=[],extra=1)]
        for raw in [json.dumps(q).encode() for q in bad]+[b'\xff',b'{}',b'{"before":[{"x":1,"\\u0078":2}],"after":[]}',b'{"before":[{"x":1e9999}],"after":[]}',b'{"before":[{"x":NaN}],"after":[]}',b' '*1048577]:
            a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(2,2))
    def test_exact_cap_and_no_values(self):
        raw=b'{"before":[{"field":"SYNTHETIC_VALUE_NOT_RETURNED"}],"after":[]}'
        padded=raw+b' '*(1048576-len(raw));self.compare(padded)
        self.assertNotIn(b'SYNTHETIC_VALUE_NOT_RETURNED',run(padded)[0].stdout)
        for p in run(padded+b' '):self.assertEqual(p.returncode,2)
    def test_fixture(self):
        raw=(P/'example.json').read_bytes();self.compare(raw);self.assertEqual(run(raw)[0].stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
