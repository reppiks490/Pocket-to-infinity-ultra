import copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;A=P.parent/'asof-surface'/'surface.py';C=P.parent/'query-rectangle'/'query_rectangle.py';G=P/'fixed_lag_availability.py'
STATES=('allowed_selected','disallowed_selected','no_selection','outside_domain')
ENTITY='private-entity'
def stamp(t):return f'2026-01-01T00:00:{t:02d}Z'
def sec(s):return int(s[17:19])
def row(r,e,k,p=None,entity=ENTITY):return dict(revision_id=r,entity_id=entity,effective_at=stamp(e),recorded_at=stamp(k),payload={'x':p})
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def digest(x):return hashlib.sha256(enc(x)).hexdigest()
def run(p,q,ok=True):
    r=subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else enc(q),capture_output=True,timeout=30)
    if ok:
        assert r.returncode==0,r.stderr;return json.loads(r.stdout)
    assert r.returncode==2 and not r.stdout,(r.returncode,r.stderr)
def query(rows,ids,e=(0,4),k=(0,4)):
    a=dict(revisions=rows,effective_start=stamp(e[0]),effective_end=stamp(e[1]),known_start=stamp(k[0]),known_end=stamp(k[1]))
    return dict(surface=a,surface_sha256=digest(run(A,a)),entity_id=ENTITY,allowed_revision_ids=ids)
def request(q,lags,e=(0,4)):
    return dict(query_request=q,query_receipt_sha256=digest(run(C,q)),effective_start=stamp(e[0]),effective_end=stamp(e[1]),lags_seconds=lags)
def oracle(q,r):
    cq=q['query_request'];s=cq['surface'];ls=q['lags_seconds'];t0,t1=sec(q['effective_start']),sec(q['effective_end'])
    expected=[]
    for t in range(t0,t1):
        status=[]
        for lag in ls:
            k=t+lag
            if not (sec(s['effective_start'])<=t<sec(s['effective_end']) and sec(s['known_start'])<=k<sec(s['known_end'])):status.append('outside_domain');continue
            rows=[x for x in s['revisions'] if x['entity_id']==ENTITY and sec(x['effective_at'])<=t and sec(x['recorded_at'])<=k]
            if not rows:status.append('no_selection');continue
            x=max(rows,key=lambda z:(sec(z['effective_at']),sec(z['recorded_at'])))
            status.append('allowed_selected' if x['revision_id'] in cq['allowed_revision_ids'] else 'disallowed_selected')
        expected.append(status)
    actual=[]
    for seg in r['segments']:
        actual.extend([seg['statuses']]*seg['duration_seconds'])
    assert actual==expected,(actual,expected)
    for i,v in enumerate(r['per_lag']):
        assert v['durations']=={k:sum(x[i]==k for x in expected) for k in STATES}
    masks={}
    for x in expected:
        k=("".join("0" if s=="outside_domain" else "1" for s in x),"".join("1" if s=="allowed_selected" else "0" for s in x))
        masks[k]=masks.get(k,0)+1
    assert masks=={(z["available_mask"],z["allowed_mask"]):z["duration_seconds"] for z in r["mask_durations"]}
    common=[x for x in expected if 'outside_domain' not in x]
    assert r['common_domain_duration_seconds']==len(common)
    assert r['common_all_allowed_duration_seconds']==sum(all(s=='allowed_selected' for s in x) for x in common)
    assert r['common_any_allowed_duration_seconds']==sum('allowed_selected' in x for x in common)
class Tests(unittest.TestCase):
    def test_falsifier(self):
        q=request(query([row('private-r',0,2)],['private-r']),[0,2])
        r=run(G,q);oracle(q,r)
        self.assertEqual([x['durations']['allowed_selected'] for x in r['per_lag']],[2,2])
        self.assertEqual(r['per_lag'][0]['durations']['no_selection'],2)
        self.assertEqual(r['per_lag'][1]['durations']['outside_domain'],2)
        self.assertEqual(r['common_all_allowed_duration_seconds'],0)
        self.assertNotIn(ENTITY,str(r));self.assertNotIn('private-r',str(r))
    def test_cutoff_and_late(self):
        q=request(query([row('a',0,0),row('b',1,2),row('late',0,3),row('future',6,0)],['a','b']),[0,1,3],(0,6))
        r=run(G,q);oracle(q,r)
        self.assertTrue(r['partial_domain_duration_seconds']>0)
    def test_seeded(self):
        rng=random.Random(1704)
        for _ in range(16):
            coords=rng.sample([(i,j) for i in range(7) for j in range(7)],6)
            rows=[row('r'+str(i),a,b,i) for i,(a,b) in enumerate(coords)]
            rows.append(row('other',1,1,0,entity='other-entity'))
            q=request(query(rows,['r0','r2','r4'],(1,7),(0,7)),rng.sample(range(6),3),(0,8))
            oracle(q,run(G,q))
    def test_zero_and_unavailable(self):
        q=request(query([],[],(0,0),(0,4)),[0],(0,4));r=run(G,q);oracle(q,r)
        self.assertEqual(r['availability'],'unavailable_no_common_domain')
        q=request(query([],[]),[0],(2,2));r=run(G,q);oracle(q,r)
        self.assertEqual(r['availability'],'unavailable_zero_duration')
    def test_invalid(self):
        q=request(query([],[]),[0])
        for f in [lambda x:x.update(query_receipt_sha256='0'*64),lambda x:x.update(lags_seconds=[]),lambda x:x.update(lags_seconds=[0,0]),lambda x:x.update(lags_seconds=[True]),lambda x:x.update(lags_seconds=[-1]),lambda x:x.update(lags_seconds=[315537897600]),lambda x:x.update(effective_end='0001-01-01T00:00:00Z')]:
            z=copy.deepcopy(q);f(z);run(G,z,False)
        for raw in [b'{"x":1,"x":2}',b'\xff',b' '*(2*1024*1024+1)]:run(G,raw,False)
    def test_actual_max_lag_calendar(self):
        lo='0001-01-01T00:00:00Z';hi='9999-12-31T23:59:59Z'
        a=dict(revisions=[],effective_start=lo,effective_end=hi,known_start=lo,known_end=hi)
        q=dict(surface=a,surface_sha256=digest(run(A,a)),entity_id=ENTITY,allowed_revision_ids=[])
        z=dict(query_request=q,query_receipt_sha256=digest(run(C,q)),effective_start=lo,effective_end=hi,lags_seconds=[0,315537897599])
        r=run(G,z);self.assertEqual(r['duration_seconds'],315537897599)
        self.assertEqual(r['per_lag'][0]['durations']['no_selection'],315537897599)
        self.assertEqual(r['per_lag'][1]['durations']['outside_domain'],315537897599)
        self.assertEqual(r['partial_domain_duration_seconds'],315537897599)
    def test_eight_lags_and_wire(self):
        q=request(query([row('r',0,2)],['r'],(0,8),(0,8)),list(range(8)),(0,8));r=run(G,q);oracle(q,r)
        raw=enc(q);self.assertEqual(run(G,raw+b' '*(2*1024*1024-len(raw))),r)
        z=copy.deepcopy(q);z['lags_seconds'].append(8);run(G,z,False)
    def test_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'portable_lattice'/'l04';shutil.copytree(P.parent,d)
            marker=Path(tmp)/'marker';p=d/'query-rectangle'/'query_rectangle.py'
            p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+",'w').close()\n").encode())
            run(d/P.name/G.name,{},False);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
