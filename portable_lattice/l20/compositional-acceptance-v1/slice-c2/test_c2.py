import base64,copy,datetime as dt,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
CLI=Path(__file__).with_name('slice_c2.py')
C=ROOT/'portable_lattice/l05/segment-custody/segment_custody.py'
A=ROOT/'portable_lattice/l05/payload-chain/payload_chain.py'
S=ROOT/'portable_lattice/l04/asof-surface/surface.py'
Q=ROOT/'portable_lattice/l04/query-rectangle/query_rectangle.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def h(v):return hashlib.sha256(v).hexdigest()
def dig(v):return h(cj(v))
def run(p,v):return subprocess.run([sys.executable,'-I','-B',str(p)],input=v if isinstance(v,bytes) else cj(v),capture_output=True,timeout=60)
def get(p,v):
    x=run(p,v);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr)
    return json.loads(x.stdout)
def stamp(i):return '2026-01-01T00:00:%02dZ'%i
def row(r,i,j,payload=None,entity='e'):
    return dict(entity_id=entity,revision_id=r,effective_at=stamp(i),recorded_at=stamp(j),payload={'x':r} if payload is None else payload)
def entry(e,seq,rid,payload,prev):
    def frame(t):
        b=t.encode('utf-8');return len(b).to_bytes(4,'big')+b
    ph=h(payload);raw=b'pocket.lattice.l05.payload-chain.v1\x00'+frame(e)+seq.to_bytes(8,'big')+frame(rid)+len(payload).to_bytes(8,'big')+bytes.fromhex(ph)+bytes.fromhex(prev)
    return dict(sequence=seq,revision_id=rid,payload_base64=base64.b64encode(payload).decode('ascii'),payload_sha256=ph,previous_entry_sha256=prev,entry_sha256=h(raw))
def seg(label,e,anchor,rows,end):
    chain=dict(entity_id=e,anchor=anchor,expected_end=end,entries=rows)
    return dict(segment_id=label,chain=chain,receipt_sha256=dig(get(A,chain)))
def sample(broken=False,overlap=False,conflict=False):
    rows=[row('r1',0,0,{'secret':'PAYLOAD_NOT_ECHOED','a':True}),row('r2',2,1,{'n':-0.0}),row('r3',3,3)]
    a=entry('e',1,'r1',cj(rows[0]),'0'*64)
    prev='1'*64 if broken else a['entry_sha256'];b=entry('e',2,'r2',cj(rows[1]),prev)
    segs=[seg('first','e',dict(sequence=0,entry_sha256='0'*64),[a],1),seg('second','e',dict(sequence=1,entry_sha256=prev),[b],2)]
    if overlap:
        bb=b if not conflict else entry('e',2,'r2',cj(row('r2',2,1,{'n':1})),prev)
        segs.append(seg('third','e',dict(sequence=1,entry_sha256=prev),[bb],2))
    c=dict(entity_id='e',anchor=dict(sequence=0,entry_sha256='0'*64),expected_end=2,segments=segs)
    s=dict(revisions=rows,effective_start=stamp(0),effective_end=stamp(5),known_start=stamp(0),known_end=stamp(5))
    return bind(c,s,['r1','r2'])
def bind(c,s,ids):
    return dict(custody=c,custody_sha256=dig(get(C,c)),surface=s,surface_sha256=dig(get(S,s)),entity_id=c['entity_id'],candidate_revision_ids=ids)
def rebind_surface(q):q['surface_sha256']=dig(get(S,q['surface']));return q
def rebind_custody(q):q['custody_sha256']=dig(get(C,q['custody']));return q
def oracle(q):
    s=q['surface'];keys=('allowed_selected','disallowed_selected','no_selection');counts=dict.fromkeys(keys,0)
    e0=int(s['effective_start'][17:19]);e1=int(s['effective_end'][17:19]);k0=int(s['known_start'][17:19]);k1=int(s['known_end'][17:19])
    for e in range(e0,e1):
        for k in range(k0,k1):
            rows=[r for r in s['revisions'] if r['entity_id']==q['entity_id'] and r['effective_at']<=stamp(e) and r['recorded_at']<=stamp(k)]
            if not rows:status='no_selection'
            else:
                rid=max(rows,key=lambda r:(r['effective_at'],r['recorded_at']))['revision_id'];status='allowed_selected' if rid in q['candidate_revision_ids'] else 'disallowed_selected'
            counts[status]+=1
    return counts
class C2(unittest.TestCase):
    def check(self,q):
        p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);self.assertTrue(p.stdout,'missing qualified rectangle receipt')
        x=json.loads(p.stdout);self.assertEqual(x['status'],'qualified')
        self.assertEqual(x['rectangle']['areas'],oracle(q))
        self.assertEqual(x['custody_sha256'],q['custody_sha256'])
        self.assertEqual(x['surface_sha256'],q['surface_sha256'])
        qr=dict(surface=q['surface'],surface_sha256=q['surface_sha256'],entity_id=q['entity_id'],allowed_revision_ids=sorted(q['candidate_revision_ids']))
        self.assertEqual(x['rectangle']['receipt_sha256'],dig(get(Q,qr)))
        self.assertEqual(x['qualified_candidate_count'],len(q['candidate_revision_ids']))
        self.assertEqual(x['families_called'],['L05-C','L04-C'])
        self.assertNotIn(b'PAYLOAD_NOT_ECHOED',p.stdout);self.assertNotIn(b'"revision_id":',p.stdout)
        return x
    def held(self,q,status):
        p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);x=json.loads(p.stdout)
        self.assertEqual(x['status'],status);self.assertIsNone(x['rectangle']);self.assertEqual(x['families_called'],['L05-C']);self.assertFalse(x['surface_verified']);self.assertEqual(x['qualified_candidate_count'],0)
        self.assertNotIn(b'PAYLOAD_NOT_ECHOED',p.stdout);return x
    def bad(self,q):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error'],'INVALID_INPUT')
    def test_complete_partial_rectangle(self):
        x=self.check(sample());self.assertEqual(x['rectangle']['acceptance'],'partial')
    def test_broken_locally_complete_held(self):
        q=sample(broken=True)
        self.assertTrue(all(r['locally_complete'] for r in get(C,q['custody'])['segments']))
        qr=dict(surface=q['surface'],surface_sha256=q['surface_sha256'],entity_id=q['entity_id'],allowed_revision_ids=q['candidate_revision_ids'])
        self.assertGreater(get(Q,qr)['areas']['allowed_selected'],0)
        self.held(q,'held_custody')
    def test_agreeing_overlap(self):self.check(sample(overlap=True))
    def test_conflicting_overlap_held(self):self.held(sample(overlap=True,conflict=True),'held_custody')
    def test_payload_or_time_tamper(self):
        for k in ('payload','effective_at','recorded_at'):
            q=sample();q['surface']['revisions'][0][k]={'secret':'changed'} if k=='payload' else stamp(1)
            self.held(rebind_surface(q),'held_binding')
    def test_wrong_entity_and_unmatched_candidate(self):
        q=sample();q['surface']['revisions'][0]['entity_id']='other';self.held(rebind_surface(q),'held_binding')
        q=sample();q['candidate_revision_ids'].append('r3');self.held(q,'held_binding')
    def test_payload_only_chain_is_not_full_row_binding(self):
        q=sample();rows=q['surface']['revisions'];a=entry('e',1,'r1',cj(rows[0]['payload']),'0'*64);b=entry('e',2,'r2',cj(rows[1]['payload']),a['entry_sha256'])
        q['custody']['segments']=[seg('a','e',dict(sequence=0,entry_sha256='0'*64),[a,b],2)]
        self.held(rebind_custody(q),'held_binding')
    def test_missing_predecessor_held(self):
        q=sample();q['custody']['segments'].pop(0);self.held(rebind_custody(q),'held_custody')
    def test_explicit_subset_no_silent_allow(self):
        q=sample();q['candidate_revision_ids']=['r1'];self.check(q)
    def test_zero_area(self):
        q=sample();q['surface']['effective_end']=q['surface']['effective_start'];x=self.check(rebind_surface(q));self.assertEqual(x['rectangle']['acceptance'],'unavailable_zero_area')
    def test_no_selection(self):
        q=sample();q['surface']['revisions'][0]['effective_at']=stamp(4)
        # Rebuild both anchored entries over modified exact rows.
        a=entry('e',1,'r1',cj(q['surface']['revisions'][0]),'0'*64);b=entry('e',2,'r2',cj(q['surface']['revisions'][1]),a['entry_sha256'])
        q['custody']['segments']=[seg('a','e',dict(sequence=0,entry_sha256='0'*64),[a],1),seg('b','e',dict(sequence=1,entry_sha256=a['entry_sha256']),[b],2)]
        self.check(rebind_surface(rebind_custody(q)))
    def test_stale_receipts(self):
        q=sample()
        for k in ('custody_sha256','surface_sha256'):
            x=copy.deepcopy(q);x[k]='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['custody']['segments'][0]['receipt_sha256']='0'*64;self.bad(x)
    def test_invalid_envelope(self):
        q=sample()
        for ids in ([],['r1','r1'],['r1',True]):
            x=copy.deepcopy(q);x['candidate_revision_ids']=ids;self.bad(x)
        x=copy.deepcopy(q);x['entity_id']='other';self.bad(x)
        x=copy.deepcopy(q);x['extra']=1;self.bad(x)
    def test_caps_and_wire(self):
        q=sample();x=copy.deepcopy(q);x['custody']['expected_end']=33;self.bad(x)
        raw=cj(q);self.assertEqual(run(CLI,raw+b' '*(524288-len(raw))).returncode,0);self.bad(raw+b' '*(524289-len(raw)))
        for x in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(x)
    def test_seeded_grid_oracle(self):
        rng=random.Random(20261231)
        for i in range(15):
            rows=[row('r1',0,0,{'n':rng.randrange(20)}),row('r2',rng.randrange(1,4),rng.randrange(4)),row('r3',4,rng.randrange(4))]
            s=dict(revisions=rows,effective_start=stamp(0),effective_end=stamp(6),known_start=stamp(0),known_end=stamp(6))
            a=entry('e',1,'r1',cj(rows[0]),'0'*64);b=entry('e',2,'r2',cj(rows[1]),a['entry_sha256'])
            c=dict(entity_id='e',anchor=dict(sequence=0,entry_sha256='0'*64),expected_end=2,segments=[seg('all','e',dict(sequence=0,entry_sha256='0'*64),[a,b],2)])
            ids=['r1','r2'] if i%2 else ['r2'];self.check(bind(c,s,ids))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='c2-test-') as d:
            t=Path(d);paths=[CLI,C,A,S,Q,ROOT/'portable_lattice/l04/bitemporal.py',ROOT/'portable_lattice/l05/revision_audit.py']
            for p in paths:
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            marker=t/'marker';p=t/Q.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),sample());self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
