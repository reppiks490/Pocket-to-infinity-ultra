import datetime as dt,hashlib,json,random,subprocess,sys,unittest
from pathlib import Path
P=Path(__file__).parent;ROOT=P.parents[2]
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def run(cmd,raw):return subprocess.run(cmd,input=raw,capture_output=True,cwd=ROOT,timeout=30)
def js(raw):return run(['node',str(P/'cli.mjs')],raw)
def py(mod,req):
    p=run([sys.executable,'-B','-m',mod],canon(req));assert p.returncode==0,p.stderr+p.stdout;return json.loads(p.stdout)
def stamp(n):return (dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)+dt.timedelta(seconds=n)).strftime('%Y-%m-%dT%H:%M:%SZ')
def row(i,e,a,b):return dict(revision_id=i,entity_id=e,effective_at=stamp(a),recorded_at=stamp(b),payload={'secret':'SYNTHETIC_RAW_PAYLOAD_NOT_RETURNED','v':True})
def spec(sources,e=8,k=8,lo=0,hi=12,step=2):
    return dict(effective_at=stamp(e),known_at=stamp(k),grid=dict(start=stamp(lo),end=stamp(hi),step_seconds=step),sources=sources)
def src(i,r):return dict(source_id=i,revisions=r)
def independent(q):
    e,k=q['effective_at'],q['known_at'];selected={}
    for s in q['sources']:
        ids={r['entity_id'] for r in s['revisions']};wins=[]
        for i in ids:
            ok=[r for r in s['revisions'] if r['entity_id']==i and r['effective_at']<=e and r['recorded_at']<=k]
            if ok:wins.append(max(ok,key=lambda r:(r['effective_at'],r['recorded_at']))['effective_at'])
        selected[s['source_id']]=wins
    g=q['grid'];start=dt.datetime.fromisoformat(g['start'].replace('Z','+00:00'));end=dt.datetime.fromisoformat(g['end'].replace('Z','+00:00'));pts={}
    t=start
    while t<end:
        stamp=t.strftime('%Y-%m-%dT%H:%M:%SZ');pts[stamp]=sorted(s for s,o in selected.items() if stamp in o);t+=dt.timedelta(seconds=g['step_seconds'])
    return selected,pts
class Workflow(unittest.TestCase):
    def compare(self,q):
        p=js(canon(q));self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout);self.assertNotIn(b'SYNTHETIC_RAW_PAYLOAD_NOT_RETURNED',p.stdout)
        selected,pts=independent(q);obs=[];sources=[]
        for s in sorted(q['sources'],key=lambda a:a['source_id']):
            z=dict(revisions=s['revisions'],effective_at=q['effective_at'],known_at=q['known_at']);a=py('portable_lattice.l04.bitemporal',z)
            values=[x['effective_at'] for x in a['selected']];self.assertEqual(sorted(values),sorted(selected[s['source_id']]))
            obs.append(dict(source_id=s['source_id'],observations=values))
            sources.append(dict(source_id=s['source_id'],input_sha256=sha(z),selection_sha256=sha(a),selected_count=len(values),counts=a['counts']))
        g=py('portable_lattice.l03.multi.multi_coverage',dict(q['grid'],sources=obs))
        g['schema']='pocket-lattice-l03-js-math-v1';g.pop('reviewed_l03_sha256');g.pop('parent_zip_sha256')
        for x in g['sources']:
            s=next(y for y in sources if y['source_id']==x['source_id']);s['grid_receipt_sha256']=x.pop('receipt_sha256')
        self.assertEqual(r['coverage'],g);self.assertEqual(r['coverage_sha256'],sha(g));self.assertEqual(r['source_receipts'],sources);self.assertEqual(r['request_canonical_sha256'],sha(q))
        actual={p['timestamp']:p['source_ids'] for p in r['coverage']['observed_membership']};self.assertEqual(actual,{p:s for p,s in pts.items() if s})
    def test_generated(self):
        rng=random.Random(325)
        for j in range(80):
            sources=[]
            for s in ['α','B','😀'][:rng.randrange(1,4)]:
                co=[(e,a,b) for e in ['e1','e2','e3'] for a in range(-2,13) for b in range(-2,13)];rng.shuffle(co)
                sources.append(src(s,[row('private-rev-'+str(i),e,a,b) for i,(e,a,b) in enumerate(co[:rng.randrange(10)])]))
            self.compare(spec(sources,rng.randrange(13),rng.randrange(13),step=rng.randrange(1,5)))
    def test_boundaries(self):
        for q in [spec([src('x',[])]),spec([src('x',[row('private-a','x',2,2),row('private-b','x',4,9),row('private-c','y',10,2),row('private-d','z',6,9)])]),spec([src('x',[row('private-a','x',2,2),row('private-b','y',2,3)]),src('y',[row('private-z','x',2,2)])]),spec([src('x',[row('private-a','x',0,0)])],lo=0,hi=0),spec([src(str(i),[]) for i in range(16)]),spec([src('x',[row('private-a','x',-1,0),row('private-b','y',3,0)])])]:
            self.compare(q)
    def test_refused(self):
        q=spec([src('x',[row('r','x',2,2)])]);bad=[dict(q,extra=True),dict(q,sources=[]),dict(q,sources=q['sources']*2),dict(q,sources=[src(str(i),[]) for i in range(17)]),dict(q,sources=[src(' ',[])]),dict(q,grid=dict(q['grid'],step_seconds=0)),dict(q,grid=dict(q['grid'],end=stamp(-1))),dict(q,sources=[src('x',[row('r','x',2,2)]*2)]),dict(q,sources=[src('x',[dict(row('r','x',12,12),payload={'invalid':[]})])]),dict(q,sources=[src('x',[dict(row('r','x',12,12),payload={'invalid':2**53})])])]
        for raw in [canon(x) for x in bad]+[b'\xff',b'{}',b'{"effective_at":"x","effective_at":"y"}',b' '*1048577,canon(q).replace(b'"v":true',b'"v":1.0')]:
            p=js(raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
    def test_transport_limits(self):
        q=spec([src('x',[])]);raw=canon(q);pad=raw+b' '*(1048576-len(raw))
        self.assertEqual(js(pad).returncode,0);self.assertEqual(js(pad+b' ').returncode,2)
        q=spec([src('x',[dict(row(str(i),str(i),2,2),payload={'v':'😀'*1024}) for i in range(100)])])
        compact=json.dumps(q,ensure_ascii=False,separators=(',',':')).encode()
        self.assertLess(len(compact),1048576);self.assertGreater(len(canon(q)),1048576)
        self.assertEqual(js(compact).returncode,2)
    def test_fixture(self):
        raw=(P/'example.json').read_bytes();self.compare(json.loads(raw));r=js(raw);self.assertEqual(r.stdout,(P/'example.expected.json').read_bytes());self.assertNotIn(b'private-',r.stdout)
if __name__=='__main__':unittest.main()
