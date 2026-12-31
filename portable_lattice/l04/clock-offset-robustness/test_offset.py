import copy,hashlib,json,pathlib,random,subprocess,sys,unittest
from collections import Counter
HERE=pathlib.Path(__file__).resolve().parent
CLI=HERE/'offset_robustness.py'; C=HERE.parent/'query-rectangle'/'query_rectangle.py'; A=HERE.parent/'asof-surface'/'surface.py'
STATES=('allowed_selected','disallowed_selected','no_selection')
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(enc(x)).hexdigest()
def proc(path,x):return subprocess.run([sys.executable,'-I','-B',str(path)],input=x if type(x) is bytes else enc(x),capture_output=True)
def actual(path,x):
    r=proc(path,x)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)
def stamp(i):return f'2026-01-01T00:00:{i:02d}Z'
def row(r,e,k):return dict(entity_id='ENTITY_SECRET',revision_id=r,effective_at=stamp(e),recorded_at=stamp(k),payload={'hidden_payload':'DO_NOT_ECHO'})
def surface(rows,n,m):return dict(revisions=rows,effective_start=stamp(0),effective_end=stamp(n),known_start=stamp(0),known_end=stamp(m))
def build(s,ids,e,k):
    q=dict(surface=s,surface_sha256=sha(actual(A,s)),entity_id='ENTITY_SECRET',allowed_revision_ids=ids)
    return dict(query_request=q,query_receipt_sha256=sha(actual(C,q)),effective_offset_seconds=e,known_offset_seconds=k)
def fixture(overlap=False):
    return build(surface([row(f'R{i}',0,i) for i in range(5)],1,5),['R1','R2' if overlap else 'R3'],0,1)
def oracle(q,n,m):
    r=q['query_request'];de=q['effective_offset_seconds'];dk=q['known_offset_seconds'];points={};matrix=Counter();full=Counter()
    def status(e,k):
        valid=[z for z in r['surface']['revisions'] if z['effective_at']<=stamp(e) and z['recorded_at']<=stamp(k) and z['entity_id']==r['entity_id']]
        s=max(valid,key=lambda z:(z['effective_at'],z['recorded_at'])) if valid else None
        return 'no_selection' if s is None else 'allowed_selected' if s['revision_id'] in r['allowed_revision_ids'] else 'disallowed_selected'
    for k in range(m):
        for e in range(n):
            a=status(e,k);full[a]+=1
            if not (0<=e+de<n and 0<=k+dk<m):continue
            b=status(e+de,k+dk);points[e,k]=(a,b);matrix[a,b]+=1
    pending={p for p,v in points.items() if v==('allowed_selected',)*2};groups=[]
    while pending:
        seed=min(pending,key=lambda p:(p[1],p[0]));pending.remove(seed);todo=[seed];group={seed}
        while todo:
            e,k=todo.pop()
            for t in ((e-1,k),(e+1,k),(e,k-1),(e,k+1)):
                if t in pending:pending.remove(t);group.add(t);todo.append(t)
        groups.append((seed,len(group)))
    return matrix,full,groups,points
class Tests(unittest.TestCase):
    def test_falsifier(self):
        a=actual(CLI,fixture());b=actual(CLI,fixture(True))
        self.assertEqual(a['base_areas'],b['base_areas']);self.assertEqual(a['shifted_areas'],b['shifted_areas'])
        self.assertEqual(a['base_areas']['allowed_selected'],2);self.assertEqual(a['shifted_areas']['allowed_selected'],2)
        self.assertEqual(a['robust_allowed_area_seconds_squared'],0);self.assertEqual(b['robust_allowed_area_seconds_squared'],1)
        self.assertEqual(a['outside_domain_area_seconds_squared'],1);self.assertEqual(a['common_area_seconds_squared'],4)
        self.assertNotIn('ENTITY_SECRET',json.dumps(b));self.assertNotIn('DO_NOT_ECHO',json.dumps(b));self.assertNotIn('revision_id',json.dumps(b))
    def test_oracle(self):
        rng=random.Random(42494)
        for i in range(40):
            coords=rng.sample([(e,k) for e in range(4) for k in range(4)],rng.randint(0,9))
            rows=[row(f'R{j}',e,k) for j,(e,k) in enumerate(coords)]
            ids=[f'R{j}' for j in range(len(rows)) if rng.random()<.5]
            x=build(surface(rows,4,4),ids,rng.randint(-4,4),rng.randint(-4,4));y=actual(CLI,x)
            matrix,full,groups,points=oracle(x,4,4)
            self.assertEqual(y['joint_areas'],{a:{b:matrix[a,b] for b in STATES} for a in STATES})
            self.assertEqual(y['common_area_seconds_squared'],len(points));self.assertEqual(y['outside_domain_area_seconds_squared'],16-len(points))
            self.assertEqual(y['full_original_areas'],{a:full[a] for a in STATES})
            for a in STATES:
                self.assertEqual(y['base_areas'][a]+y['base_outside_areas'][a],full[a]);self.assertEqual(y['shifted_areas'][a]+y['shifted_outside_areas'][a],full[a])
                for b in STATES:
                    pts=[p for p,v in points.items() if v==(a,b)];w=y['minimum_joint_status_witnesses'][a][b]
                    if not pts:self.assertIsNone(w)
                    else:
                        e,k=min(pts,key=lambda p:(p[1],p[0]));self.assertEqual((w['effective_at'],w['known_at']),(stamp(e),stamp(k)))
            got=[((int(x['minimum_witness']['effective_at'][17:19]),int(x['minimum_witness']['known_at'][17:19])),x['area_seconds_squared']) for x in y['robust_allowed_components']]
            self.assertEqual(got,groups)
            for cell in y['cells']:
                for e in range(int(cell['effective_start'][17:19]),int(cell['effective_end'][17:19])):
                    for k in range(int(cell['known_start'][17:19]),int(cell['known_end'][17:19])):
                        self.assertEqual(points[e,k],(cell['base_status'],cell['shifted_status']))
    def test_zero_and_negative(self):
        q=fixture(True);same=copy.deepcopy(q);same['known_offset_seconds']=0;y=actual(CLI,same)
        self.assertEqual(y['outside_domain_area_seconds_squared'],0)
        for l in STATES:
            for r in STATES:
                self.assertEqual(y['joint_areas'][l][r],y['full_original_areas'][l] if l==r else 0)
        a=actual(CLI,q);q['known_offset_seconds']=-1;b=actual(CLI,q)
        self.assertEqual(a['joint_areas'],{l:{r:b['joint_areas'][r][l] for r in STATES} for l in STATES})
    def test_outside_zero(self):
        q=fixture();q['known_offset_seconds']=5;y=actual(CLI,q);self.assertIsNone(y['common_domain']);self.assertEqual(y['acceptance'],'unavailable_zero_common_area')
        self.assertEqual(y['outside_domain_area_seconds_squared'],5);self.assertEqual(y['cells'],[])
        q=build(surface([],0,4),[],0,0);self.assertEqual(actual(CLI,q)['acceptance'],'unavailable_zero_common_area')
    def test_refusals(self):
        q=fixture()
        for change in [lambda x:x.update(query_receipt_sha256='0'*64),lambda x:x.update(effective_offset_seconds=True),lambda x:x.update(known_offset_seconds=315537897600),lambda x:x.update(known_offset_seconds=-315537897600),lambda x:x['query_request'].update(surface_sha256='0'*64),lambda x:x['query_request']['allowed_revision_ids'].append('R1')]:
            z=copy.deepcopy(q);change(z);r=proc(CLI,z);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        for b in (b'{"a":1,"a":2}',b'\xff',b'[]',b' '*2097153):self.assertEqual(proc(CLI,b).returncode,2)
    def test_large_and_wire(self):
        s=dict(revisions=[],effective_start='0001-01-01T00:00:00Z',effective_end='9999-12-31T23:59:59Z',known_start='0001-01-01T00:00:00Z',known_end='9999-12-31T23:59:59Z')
        q=build(s,[],315537897598,-1);y=actual(CLI,q);self.assertEqual(y['common_area_seconds_squared'],315537897598);self.assertGreater(y['outside_domain_area_seconds_squared'],2**53)
        q['effective_offset_seconds']=315537897599;self.assertEqual(actual(CLI,q)['common_area_seconds_squared'],0)
        q=fixture();b=enc(q);self.assertEqual(proc(CLI,b+b' '*(2097152-len(b))).returncode,0);self.assertEqual(proc(CLI,b+b' '*(2097153-len(b))).returncode,2)
    def test_translated_refinement_cap(self):
        # Original C grid remains below its cap; offset adds interleaved cuts.
        s=surface([row(f'R{i}',2*i,2*i) for i in range(23)],46,46)
        q=build(s,['R0'],1,1);y=actual(CLI,q);self.assertEqual(y['refined_cells'],2025)
        s=surface([row(f'R{i}',2*i,2*i) for i in range(24)],48,48)
        q=build(s,['R0'],1,1);r=proc(CLI,q);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
    def test_dependency_gate(self):
        import shutil,tempfile
        q=fixture()
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)/'portable_lattice'/'l04';shutil.copytree(HERE.parent,base)
            cli=base/HERE.name/CLI.name
            for p in (base/'bitemporal.py',base/'asof-surface'/'surface.py',base/'query-rectangle'/'query_rectangle.py'):
                old=p.read_bytes();marker=base/'MARKER';p.write_bytes(("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()+old)
                r=proc(cli,q);self.assertEqual(r.returncode,2);self.assertIn(b'DEPENDENCY_MISMATCH',r.stderr);self.assertFalse(marker.exists());p.write_bytes(old)
if __name__=='__main__':unittest.main()
