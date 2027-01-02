import json,random,subprocess,sys,unittest
from pathlib import Path
P=Path(__file__).parent;ROOT=P.parents[2]
def run(raw):
    return [subprocess.run(c,input=raw,capture_output=True,cwd=ROOT,timeout=20) for c in [['node',str(P/'cli.mjs')],[sys.executable,'-B','-m','portable_lattice.l04.bitemporal']]]
T=['0001-01-01T00:00:00Z','1900-02-28T23:59:59Z','2000-02-29T12:00:00Z','2026-12-31T23:59:59Z','9999-12-31T23:59:59Z']
def row(i,e,a,b,p):return dict(entity_id=e,revision_id=str(i),effective_at=a,recorded_at=b,payload=p)
def spec(rows,a=T[2],b=T[2]):return dict(revisions=rows,effective_at=a,known_at=b)
def oracle(q):
    a,b=q['effective_at'],q['known_at'];eligible=[];c=dict(input=len(q['revisions']),selected=0,rejected=0,excluded=0,excluded_effective=0,excluded_recorded=0,excluded_both=0,superseded=0)
    for r in q['revisions']:
        x,y=r['effective_at']>a,r['recorded_at']>b
        if x or y:c['excluded']+=1;c['excluded_both' if x and y else 'excluded_effective' if x else 'excluded_recorded']+=1
        else:eligible.append(r)
    selected=[max([r for r in eligible if r['entity_id']==e],key=lambda r:(r['effective_at'],r['recorded_at'])) for e in sorted({r['entity_id'] for r in eligible})]
    c['selected']=len(selected);c['superseded']=len(eligible)-len(selected)
    return dict(effective_at=a,known_at=b,selected=selected,counts=c)
class TestAsof(unittest.TestCase):
    def compare(self,q):
        a,b=run(json.dumps(q,ensure_ascii=True).encode());self.assertEqual((a.returncode,b.returncode),(0,0),(a.stderr,b.stderr))
        self.assertEqual(json.loads(a.stdout),json.loads(b.stdout));self.assertEqual(json.loads(a.stdout),oracle(q))
    def test_generated(self):
        rng=random.Random(205);values=[True,False,0,1,-1,None,'é','😀','',2**53-1]
        for _ in range(110):
            coords=[(e,a,b) for e in ['A','a','😀','\ue000','é'] for a in T for b in T];rng.shuffle(coords)
            rows=[row(i,e,a,b,{'value':rng.choice(values),'other':rng.choice(values)}) for i,(e,a,b) in enumerate(coords[:rng.randrange(30)])]
            self.compare(spec(rows,rng.choice(T),rng.choice(T)))
    def test_boundaries(self):
        for q in [spec([]),spec([row(1,'a',T[0],T[0],{}),row(2,'a',T[0],T[2],{'v':1}),row(3,'a',T[2],T[0],{'v':2})]),spec([row(1,'😀',T[-1],T[-1],{'x':'😀'*4096})],T[-1],T[-1]),spec([row(i,str(i),T[0],T[0],{}) for i in range(10000)]),spec([row(1,'__proto__',T[0],T[0],{'__proto__':True,'constructor':None})]),spec([row(1,'a',T[0],T[0],{'x':-(2**53-1)})],T[0],T[0]),spec([row(1,'a',T[2],T[3],{}),row(2,'b',T[3],T[2],{}),row(3,'c',T[3],T[3],{})])]:
            self.compare(q)
    def test_refused(self):
        v=row(1,'a',T[0],T[0],{});bad=[spec([v,v]),spec([v,dict(v,revision_id='2')]),spec([v,dict(v,entity_id='b')]),spec([dict(v,effective_at='1900-02-29T00:00:00Z')]),spec([dict(v,effective_at='0000-01-01T00:00:00Z')]),spec([dict(v,recorded_at='2026-01-01T00:00:60Z')]),spec([dict(v,entity_id='\ud800')]),spec([dict(v,entity_id=' ')]),spec([dict(v,payload={'x':2**53})]),spec([dict(v,recorded_at=T[-1],payload={'x':[]})]),spec([dict(v,payload={'x':'x'*4097})]),spec([v]*10001),dict(spec([]),extra=True)]
        for raw in [json.dumps(q).encode() for q in bad]+[b'\xff',b'{}',b'{"revisions":[],"revisions":[],"effective_at":"2026-01-01T00:00:00Z","known_at":"2026-01-01T00:00:00Z"}',b' '*4194305]:
            a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(2,2))
        for s in ('1.0','1e0','0.25','1e-5'):
            q=spec([dict(v,payload={'x':'TOKEN'},recorded_at=T[-1])])
            raw=json.dumps(q).replace('"TOKEN"',s).encode()
            a,b=run(raw);self.assertEqual(a.returncode,2);self.assertEqual(b.returncode,0)
    def test_fixture(self):
        raw=(P/'example.json').read_bytes();self.compare(json.loads(raw));self.assertEqual(run(raw)[0].stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
