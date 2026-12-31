import copy,datetime as dt,hashlib,json,pathlib,random,subprocess,sys,unittest
from collections import Counter
HERE=pathlib.Path(__file__).resolve().parent
CLI=HERE/'joint_rectangle.py'; C=HERE.parent/'query-rectangle'/'query_rectangle.py'; A=HERE.parent/'asof-surface'/'surface.py'
STATES=('allowed_selected','disallowed_selected','no_selection')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def proc(path,x):return subprocess.run([sys.executable,'-I','-B',str(path)],input=x if type(x) is bytes else canon(x),capture_output=True)
def actual(path,x):
    r=proc(path,x)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)
def stamp(i):return f'2026-01-01T00:00:{i:02d}Z'
def row(ent,rev,e,k):return dict(entity_id=ent,revision_id=rev,effective_at=stamp(e),recorded_at=stamp(k),payload={'hidden_payload':'DO_NOT_ECHO'})
def surface(rows,n=2,m=2):return dict(revisions=rows,effective_start=stamp(0),effective_end=stamp(n),known_start=stamp(0),known_end=stamp(m))
def build(s,left,right):
    h=sha(actual(A,s));result=dict(surface=s,surface_sha256=h)
    for side,(ent,allowed) in [('left',left),('right',right)]:
        q=dict(surface=s,surface_sha256=h,entity_id=ent,allowed_revision_ids=allowed)
        result[side]=dict(entity_id=ent,allowed_revision_ids=allowed,receipt_sha256=sha(actual(C,q)))
    return result
def fixture(coincident=False):
    s=surface([row('ENTITY_LEFT','L_OLD',0,0),row('ENTITY_LEFT','L_LATE',0,1),row('ENTITY_RIGHT','R_OLD',0,0),row('ENTITY_RIGHT','R_LATE',0,1)])
    return build(s,('ENTITY_LEFT',['L_OLD']),('ENTITY_RIGHT',['R_OLD' if coincident else 'R_LATE']))
def oracle(q,n,m):
    # Direct dense independent integer point selectors; no A/C helpers.
    s=q['surface'];out={};counts=Counter()
    for k in range(m):
        for e in range(n):
            pair=[]
            for side in ('left','right'):
                r=q[side];eligible=[z for z in s['revisions'] if z['entity_id']==r['entity_id'] and z['effective_at']<=stamp(e) and z['recorded_at']<=stamp(k)]
                selected=max(eligible,key=lambda z:(z['effective_at'],z['recorded_at'])) if eligible else None
                pair.append('no_selection' if selected is None else 'allowed_selected' if selected['revision_id'] in r['allowed_revision_ids'] else 'disallowed_selected')
            out[e,k]=tuple(pair);counts[tuple(pair)]+=1
    pending={p for p,v in out.items() if v==('allowed_selected',)*2};groups=[]
    while pending:
        seed=min(pending,key=lambda p:(p[1],p[0]));todo=[seed];pending.remove(seed);g={seed}
        while todo:
            e,k=todo.pop()
            for p in ((e-1,k),(e+1,k),(e,k-1),(e,k+1)):
                if p in pending:pending.remove(p);g.add(p);todo.append(p)
        groups.append((seed,len(g)))
    return counts,groups,out
class Tests(unittest.TestCase):
    def test_falsifier(self):
        a=actual(CLI,fixture());b=actual(CLI,fixture(True))
        self.assertEqual(a['left_areas'],b['left_areas']);self.assertEqual(a['right_areas'],b['right_areas'])
        self.assertEqual(a['left_areas']['allowed_selected'],2);self.assertEqual(a['right_areas']['allowed_selected'],2)
        self.assertEqual(a['jointly_allowed_area_seconds_squared'],0);self.assertEqual(b['jointly_allowed_area_seconds_squared'],2)
        self.assertEqual(b['jointly_allowed_components'][0]['area_seconds_squared'],2)
        t=json.dumps(b);self.assertNotIn('ENTITY_LEFT',t);self.assertNotIn('L_OLD',t);self.assertNotIn('DO_NOT_ECHO',t);self.assertNotIn('revision_id',t)
    def test_oracle(self):
        rng=random.Random(27915)
        for n in range(40):
            rows=[];allowed={'A':[],'B':[]}
            for ent in ('A','B'):
                coords=rng.sample([(e,k) for e in range(4) for k in range(4)],rng.randrange(1,8))
                for j,(e,k) in enumerate(coords):
                    rid=f'{ent}-{j}';rows.append(row(ent,rid,e,k))
                    if rng.random()<.5:allowed[ent].append(rid)
            q=build(surface(rows,4,4),('A',allowed['A']),('B',allowed['B']))
            y=actual(CLI,q);counts,groups,points=oracle(q,4,4)
            self.assertEqual(y['joint_areas'],{l:{r:counts[l,r] for r in STATES} for l in STATES})
            self.assertEqual(y['jointly_allowed_area_seconds_squared'],counts['allowed_selected','allowed_selected'])
            got=[((int(c['minimum_witness']['effective_at'][17:19]),int(c['minimum_witness']['known_at'][17:19])),c['area_seconds_squared']) for c in y['jointly_allowed_components']]
            self.assertEqual(got,groups)
            for l in STATES:
                for r in STATES:
                    exact=[pt for pt,v in points.items() if v==(l,r)]
                    w=y['minimum_joint_status_witnesses'][l][r]
                    if not exact:self.assertIsNone(w)
                    else:
                        e,k=min(exact,key=lambda p:(p[1],p[0]));self.assertEqual((w['effective_at'],w['known_at']),(stamp(e),stamp(k)))
            for cell in y['cells']:
                for e in range(int(cell['effective_start'][17:19]),int(cell['effective_end'][17:19])):
                    for k in range(int(cell['known_start'][17:19]),int(cell['known_end'][17:19])):
                        self.assertEqual(points[e,k],(cell['left_status'],cell['right_status']))
    def test_no_selection_and_zero(self):
        q=build(surface([row('A','r',1,1)],2,2),('A',['r']),('B',[]));y=actual(CLI,q)
        self.assertEqual(y['right_areas']['no_selection'],4);self.assertEqual(y['jointly_allowed_area_seconds_squared'],0)
        q=build(surface([],0,2),('A',[]),('B',[]));y=actual(CLI,q)
        self.assertEqual(y['acceptance'],'unavailable_zero_area');self.assertEqual(y['cells'],[]);self.assertEqual(y['jointly_allowed_components'],[])
    def test_refusals(self):
        x=fixture()
        for mutate in [lambda q:q.update(surface_sha256='0'*64),lambda q:q['left'].update(receipt_sha256='0'*64),lambda q:q['left'].update(entity_id=q['right']['entity_id']),lambda q:q['left'].update(allowed_revision_ids=['same','same']),lambda q:q['surface']['revisions'].append(q['surface']['revisions'][0]),lambda q:q['right'].update(allowed_revision_ids=[True])]:
            y=copy.deepcopy(x);mutate(y);r=proc(CLI,y);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        for b in (b'{"x":1,"x":2}',b'\xff',b'[]',b' '*2097153):self.assertEqual(proc(CLI,b).returncode,2)
    def test_order_and_allowcap(self):
        q=fixture();s=copy.deepcopy(q['surface']);s['revisions'].reverse()
        r=build(s,('ENTITY_LEFT',['L_OLD']),('ENTITY_RIGHT',['R_LATE']))
        a=actual(CLI,q);b=actual(CLI,r);self.assertEqual(a['joint_areas'],b['joint_areas']);self.assertEqual(a['cells'],b['cells'])
        q=build(surface([],1,1),('A',[str(i) for i in range(256)]),('B',[]));self.assertEqual(proc(CLI,q).returncode,0)
        q['left']['allowed_revision_ids'].append('256');self.assertEqual(proc(CLI,q).returncode,2)
        q=fixture();b=canon(q);self.assertEqual(proc(CLI,b+b' '*(2097152-len(b))).returncode,0);self.assertEqual(proc(CLI,b+b' '*(2097153-len(b))).returncode,2)
    def test_large_and_adjacent(self):
        s=dict(revisions=[],effective_start='0001-01-01T00:00:00Z',effective_end='9999-12-31T23:59:59Z',known_start='0001-01-01T00:00:00Z',known_end='9999-12-31T23:59:59Z')
        y=actual(CLI,build(s,('A',[]),('B',[])));self.assertGreater(y['area_seconds_squared'],2**53);self.assertEqual(y['joint_areas']['no_selection']['no_selection'],y['area_seconds_squared'])
        q=build(surface([row('A','a',0,0),row('B','b',0,0)]),('A',['a']),('B',['b']))
        y=actual(CLI,q);self.assertEqual(y['acceptance'],'all');self.assertEqual(y['jointly_allowed_area_seconds_squared'],4)
    def test_refined_cell_cap(self):
        s=surface([row('A',f'r{i}',i,i) for i in range(45)],45,45)
        q=build(s,('A',['r0']),('B',[]));y=actual(CLI,q);self.assertEqual(y['refined_cells'],2025)
        s=surface([row('A',f'r{i}',i,i) for i in range(46)],46,46)
        bad=dict(surface=s,surface_sha256=sha(actual(A,s)),left=dict(entity_id='A',allowed_revision_ids=['r0'],receipt_sha256='0'*64),right=dict(entity_id='B',allowed_revision_ids=[],receipt_sha256='0'*64))
        r=proc(CLI,bad);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
    def test_dependency_gate(self):
        import shutil,tempfile
        q=fixture()
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)/'portable_lattice'/'l04';shutil.copytree(HERE.parent,base)
            cli=base/HERE.name/CLI.name
            for f in (base/'bitemporal.py',base/'asof-surface'/'surface.py',base/'query-rectangle'/'query_rectangle.py'):
                data=f.read_bytes();marker=base/'MARKER';f.write_bytes(("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()+data)
                r=proc(cli,q);self.assertEqual(r.returncode,2);self.assertIn(b'DEPENDENCY_MISMATCH',r.stderr);self.assertFalse(marker.exists());f.write_bytes(data)
if __name__=='__main__':unittest.main()
