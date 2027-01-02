"""Independent integer-grid witnesses and CLI controls (synthetic only)."""
import copy, datetime as dt, itertools, json, pathlib, random, subprocess, sys, tempfile, unittest
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import bitemporal
def ts(i):
    return (dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)+dt.timedelta(seconds=i)).isoformat().replace('+00:00','Z')
def row(r,e,k,entity='A',value=1):
    return dict(entity_id=entity,revision_id=r,effective_at=ts(e),recorded_at=ts(k),payload={'v':value})
def spec(rows=(),es=0,ee=5,ks=0,ke=5):
    return dict(revisions=list(rows),effective_start=ts(es),effective_end=ts(ee),known_start=ts(ks),known_end=ts(ke))
def witness(rows,e,k):
    out={}
    for r in rows:
        if r['effective_at']<=ts(e) and r['recorded_at']<=ts(k):
            ent=r['entity_id']; coord=(r['effective_at'],r['recorded_at'])
            if ent not in out or coord>out[ent][0]:
                out[ent]=(coord,r['revision_id'])
    return [dict(entity_id=e,revision_id=out[e][1]) for e in sorted(out)]
class SurfaceTests(unittest.TestCase):
    def setUp(self):
        import surface
        self.s=surface
    def verify_grid(self,request,es,ee,ks,ke):
        result=self.s.surface(request)
        seen=0
        for e,k in itertools.product(range(es,ee),range(ks,ke)):
            expected=witness(request['revisions'],e,k)
            p=bitemporal.retrieve(request['revisions'],ts(e),ts(k))
            self.assertEqual(expected,[{x:r[x] for x in ('entity_id','revision_id')} for r in p['selected']])
            matches=[c for c in result['cells'] if c['effective_start']<=ts(e)<c['effective_end'] and c['known_start']<=ts(k)<c['known_end']]
            self.assertEqual(len(matches),1)
            self.assertEqual(matches[0]['selected'],expected)
            self.assertEqual(self.s.lookup(result,ts(e),ts(k)),expected)
            seen+=1
        self.assertEqual(result['area_seconds_squared'],seen)
        self.assertEqual(sum(c['area_seconds_squared'] for c in result['cells']),seen)
        self.assertEqual(result['empty_area_seconds_squared'],sum(not witness(request['revisions'],e,k) for e,k in itertools.product(range(es,ee),range(ks,ke))))
        return result
    def test_falsifier(self):
        # Equal payload cannot collapse distinct revisions; late old never
        # replaces a newer effective row, but is visible to an earlier cutoff.
        rows=[row('old',1,1),row('future-effective',4,0),row('new',2,2),row('late-old',1,3),row('same-payload',2,4),row('other',1,2,'B'),row('future',0,5)]
        o=self.verify_grid(spec(rows),0,5,0,5)
        self.assertEqual(self.s.lookup(o,ts(2),ts(3)),[dict(entity_id='A',revision_id='new'),dict(entity_id='B',revision_id='other')])
        self.assertEqual(self.s.lookup(o,ts(1),ts(3)),[dict(entity_id='A',revision_id='late-old'),dict(entity_id='B',revision_id='other')])
        self.assertNotIn('future"',json.dumps(o))
    def test_compress_uniform_and_strips(self):
        result=self.verify_grid(spec([row('future',20,2),row('old',-2,-2)]),0,5,0,5)
        self.assertEqual(len(result['cells']),1)
        self.assertEqual(result['cells'][0]['area_seconds_squared'],25)
        result=self.verify_grid(spec([row('a',2,2)]),0,5,0,5)
        self.assertLess(len(result['cells']),4)
    def test_no_selection_and_zero_width(self):
        o=self.verify_grid(spec(),0,5,0,5)
        self.assertEqual(o['empty_area_seconds_squared'],25)
        self.assertEqual(len(o['cells']),1)
        for args in [(0,0,0,5),(0,5,0,0),(0,0,0,0)]:
            self.assertEqual(self.verify_grid(spec((),*args),*args)['cells'],[])
    def test_exhaustive_subsets(self):
        choices=[row('a',0,0),row('b',0,1),row('c',1,0),row('d',1,1),row('e',2,2,'B'),row('f',-1,2,'B')]
        for mask in range(64):
            rows=[r for i,r in enumerate(choices) if mask>>i&1]
            self.verify_grid(spec(rows,0,3,0,3),0,3,0,3)
    def test_seeded_oracles(self):
        rng=random.Random(772)
        for _ in range(100):
            coords=rng.sample(list(itertools.product(range(-1,5),range(-1,5),'AB')),rng.randrange(15))
            rows=[row(str(i),e,k,entity) for i,(e,k,entity) in enumerate(coords)]
            result=self.verify_grid(spec(rows),0,5,0,5)
            self.assertEqual(result,self.s.surface(spec(list(reversed(rows)))))
    def test_invalid_and_excluded_validation(self):
        for rows in [[row('same',1,1),row('same',3,3)], [row('a',99,99),row('b',99,99)], [dict(row('bad',99,99),payload={'x':[]})], [dict(row('bad',99,99),effective_at='2026-02-30T00:00:00Z')]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError): self.s.surface(spec(rows))
        for change in [dict(effective_end=ts(-1)),dict(known_end=ts(-1)),dict(extra=True),dict(known_start='2026-01-01T00:00:00+00:00')]:
            with self.assertRaises(ValueError): self.s.surface(dict(spec(),**change))
    def test_bounds_and_lookup(self):
        with self.assertRaises(ValueError): self.s.surface(spec([row(str(i),i,i) for i in range(self.s.MAX_ROWS+1)],0,999,0,999))
        with self.assertRaises(ValueError): self.s.surface(spec([row(str(i),i,i) for i in range(65)],0,999,0,999))
        o=self.s.surface(spec())
        for e,k in [(-1,0),(5,0),(0,5),(0,-1)]:
            with self.assertRaises(ValueError): self.s.lookup(o,ts(e),ts(k))
    def test_calendar_and_large_area(self):
        req=dict(revisions=[],effective_start='0001-01-01T00:00:00Z',effective_end='9999-12-31T23:59:59Z',known_start='0001-01-01T00:00:00Z',known_end='9999-12-31T23:59:59Z')
        r=self.s.surface(req); self.assertGreater(r['area_seconds_squared'],2**53);self.assertEqual(len(r['cells']),1)
        self.assertEqual(self.s.lookup(r,'2000-02-29T00:00:00Z','1900-03-01T00:00:00Z'),[])
    def test_dependency_mismatch_refused_before_loading(self):
        # Deliberately authored harmless marker in disposable synthetic copy.
        # No unknown code, external access, or original source modification.
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);child=root/'asof-surface';child.mkdir()
            (child/'surface.py').write_bytes((HERE/'surface.py').read_bytes())
            dep=root/'bitemporal.py'
            dep.write_bytes((HERE.parent/'bitemporal.py').read_bytes()+b'\nimport pathlib\npathlib.Path(__file__).with_name("marker").write_text("synthetic")\n')
            proc=subprocess.run([sys.executable,'-B',str(child/'surface.py')],input=self.s.encode(spec()),capture_output=True)
            self.assertEqual((proc.returncode,proc.stdout),(2,b''))
            self.assertEqual(proc.stderr,b'{"error":{"code":"INVALID_INPUT"}}\n')
            self.assertFalse((root/'marker').exists(),"mismatched dependency executed")
    def test_cli_lookup(self):
        req=spec([row('r',2,2)])
        cmd=[sys.executable,'-B',str(HERE/'surface.py'),'--lookup']
        good=subprocess.run(cmd+[ts(2),ts(2)],input=self.s.encode(req),capture_output=True)
        self.assertEqual(good.returncode,0)
        self.assertEqual(json.loads(good.stdout),{'effective_at':ts(2),'known_at':ts(2),'selected':[dict(entity_id='A',revision_id='r')]})
        bad=subprocess.run(cmd+[ts(5),ts(0)],input=self.s.encode(req),capture_output=True)
        self.assertEqual((bad.returncode,bad.stdout),(2,b''))
    def test_work_and_state_caps(self):
        # 62 independent cuts on each axis, 256 rows: bounded work refusal.
        rows=[row(str(i),i%62+1,i%62+1,'E'+str(i)) for i in range(256)]
        with self.assertRaisesRegex(ValueError,'work cap'): self.s.surface(spec(rows,0,64,0,64))
        # 20x20 cuts and 256 identities visible early: state-entry cap.
        rows=[row(str(i),i%20,i%20,'E'+str(i)) for i in range(256)]
        with self.assertRaisesRegex(ValueError,'state budget'): self.s.surface(spec(rows,0,21,0,21))
    def test_cli(self):
        req=spec([row('r',2,2)])
        command=[sys.executable,'-B',str(HERE/'surface.py')]
        expected=self.s.encode(self.s.surface(req))+b'\n'
        good=subprocess.run(command,input=self.s.encode(req),capture_output=True)
        self.assertEqual(good.returncode,0); self.assertEqual(good.stdout,expected); self.assertEqual(good.stderr,b'')
        for b in [b'{"revisions":[],"revisions":[]}',b'\xff',b'{"x":NaN}',b'[]',b' '* (self.s.MAX_INPUT_BYTES+1)]:
            p=subprocess.run(command,input=b,capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b'')); self.assertEqual(p.stderr,b'{"error":{"code":"INVALID_INPUT"}}\n')
if __name__=='__main__': unittest.main()
