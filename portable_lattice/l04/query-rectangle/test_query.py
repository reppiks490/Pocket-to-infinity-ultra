"""Independent dense oracle and actual fixed CLI for query rectangle."""
import copy, hashlib, importlib, json, pathlib, random, shutil, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
MOD="portable_lattice.l04.query-rectangle.query_rectangle"
A="portable_lattice.l04.asof-surface.surface"
BASE="2026-01-01T00:00:"
def st(n): return f"{BASE}{n:02}Z"
def row(i,e,k,entity="E"): return dict(entity_id=entity,revision_id=i,effective_at=st(e),recorded_at=st(k),payload={"hidden":"DO_NOT_ECHO"})
def enc(v): return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def sha(v): return hashlib.sha256(enc(v)).hexdigest()
def execute(root,mod,request):
    return subprocess.run([sys.executable,"-B","-m",mod],cwd=root,input=enc(request),capture_output=True,timeout=30)
def a_request(rows,w=4,h=4):
    return dict(revisions=rows,effective_start=st(0),effective_end=st(w),known_start=st(0),known_end=st(h))
def get_api():
    return importlib.import_module(MOD)
def envelope(api,rows,allowed,w=4,h=4,entity="E"):
    s=a_request(rows,w,h)
    return dict(surface=s,surface_sha256=sha(api._SURFACE.surface(s)),entity_id=entity,allowed_revision_ids=allowed)
def dense(rows,allowed,w,h,entity="E"):
    points={}
    for k in range(h):
        for e in range(w):
            valid=[r for r in rows if r["entity_id"]==entity and r["effective_at"]<=st(e) and r["recorded_at"]<=st(k)]
            rev=max(valid,key=lambda r:(r["effective_at"],r["recorded_at"]))["revision_id"] if valid else None
            status="no_selection" if rev is None else "allowed_selected" if rev in allowed else "disallowed_selected"
            points[(e,k)]=(status,rev)
    return points
def bfs(points,identity):
    pending=set(points); result=[]
    while pending:
        e,k=min(pending,key=lambda p:(p[1],p[0])); pending.remove((e,k))
        target=points[e,k] if identity else points[e,k][0]; group={(e,k)}; todo=[(e,k)]
        while todo:
            x,y=todo.pop()
            for p in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
                if p in pending and (points[p] if identity else points[p][0])==target:
                    pending.remove(p);group.add(p);todo.append(p)
        result.append((target,group))
    return result
def projection(report,identity):
    result=[]
    byid={c["cell_id"]:c for c in report["cells"]}
    for x in report["identity_components" if identity else "status_components"]:
        points=set()
        for cid in x["cell_ids"]:
            c=byid[cid]
            e0,e1,k0,k1=[int(c[k][-3:-1]) for k in ("effective_start","effective_end","known_start","known_end")]
            p={(e,k) for e in range(e0,e1) for k in range(k0,k1)}
            assert not points&p
            points|=p
        assert len(points)==x["area_seconds_squared"]
        e,k=min(points,key=lambda p:(p[1],p[0]))
        assert x["minimum_witness"]==dict(effective_at=st(e),known_at=st(k),cell_id=min(x["cell_ids"]))
        result.append(((x["status"],x["revision_id"]) if identity else x["status"],points))
    return result
class QueryTests(unittest.TestCase):
    def test_single_small_hole_and_identity_connectivity(self):
        api=get_api()
        rows=[row("bad",0,0),row("late",0,1),row("new",1,0)]
        r=api.audit(envelope(api,rows,["late","new"],2,2))
        self.assertEqual(r["acceptance"],"partial")
        self.assertEqual(r["areas"],dict(allowed_selected=3,disallowed_selected=1,no_selection=0))
        self.assertEqual(len([c for c in r["status_components"] if c["status"]=="allowed_selected"]),1)
        self.assertEqual(len([c for c in r["identity_components"] if c["status"]=="allowed_selected"]),2)
    def test_equal_area_and_corner_only_contact(self):
        api=get_api()
        a=[row("x",0,0),row("y",0,1),row("z",1,0),row("w",1,1)]
        diagonal=api.audit(envelope(api,a,["x","w"],2,2))
        side=api.audit(envelope(api,a,["x","y"],2,2))
        self.assertEqual(diagonal["areas"],side["areas"])
        self.assertEqual([len([c for c in r["status_components"] if c["status"]=="allowed_selected"]) for r in (diagonal,side)],[2,1])
    def test_seeded_dense_status_and_identity_bfs(self):
        api=get_api();rng=random.Random(147923)
        for j in range(100):
            w,h=rng.randrange(1,6),rng.randrange(1,6);coords=rng.sample([(e,k) for e in range(6) for k in range(6)],rng.randrange(0,10))
            rows=[row(f"r{i}",e,k) for i,(e,k) in enumerate(coords)]+[row("other",0,0,"N")]
            allowed=[r["revision_id"] for r in rows if rng.randrange(2)]
            req=envelope(api,rows,allowed,w,h);report=api.audit(req);points=dense(rows,allowed,w,h)
            for status in report["areas"]:
                self.assertEqual(report["areas"][status],sum(x[0]==status for x in points.values()))
            for identity in (False,True):
                self.assertEqual(projection(report,identity),bfs(points,identity))
            self.assertNotIn("DO_NOT_ECHO",json.dumps(report))
            rng.shuffle(rows);rng.shuffle(allowed)
            other=api.audit(envelope(api,rows,allowed,w,h))
            for key in ("areas","cells","identity_components","status_components","acceptance"):self.assertEqual(report[key],other[key])
    def test_zero_unknown_empty_and_future(self):
        api=get_api()
        r=api.audit(envelope(api,[row("future_ONLY",6,6)],["future_ONLY"],3,3))
        self.assertEqual(r["acceptance"],"none");self.assertEqual(r["areas"]["no_selection"],9)
        self.assertNotIn("future_ONLY",json.dumps(r))
        r=api.audit(envelope(api,[row("old",0,0)],[],2,2));self.assertEqual(r["areas"]["disallowed_selected"],4)
        r=api.audit(envelope(api,[row("old",0,0)],["old"],2,2,entity="unknown"));self.assertEqual(r["areas"]["no_selection"],4)
        for w,h in [(0,4),(4,0),(0,0)]:
            r=api.audit(envelope(api,[],[],w,h));self.assertEqual(r["acceptance"],"unavailable_zero_area");self.assertEqual(r["cells"],[])
        r=api.audit(envelope(api,[row("yes",0,0)],["yes"],2,2));self.assertEqual(r["acceptance"],"all")
    def test_actual_cli_and_digest_and_mutations(self):
        api=get_api();req=envelope(api,[row("A",0,1),row("B",1,0)],["A","B"])
        p=execute(ROOT,A,req["surface"]);self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(sha(json.loads(p.stdout)),req["surface_sha256"])
        p=execute(ROOT,MOD,req);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,enc(api.audit(req))+b"\n")
        for key,value in [("surface_sha256","0"*64),("allowed_revision_ids",["A","A"]),("allowed_revision_ids",[None]),("allowed_revision_ids",[" "]),("allowed_revision_ids",["x"]*257),("entity_id",None),("entity_id"," "),("entity_id","\ud800"),("extra",1)]:
            x=copy.deepcopy(req);x[key]=value
            p=execute(ROOT,MOD,x);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        x=copy.deepcopy(req);x["surface"]["revisions"].append(row("A",59,59));p=execute(ROOT,MOD,x);self.assertEqual(p.returncode,2)
        for raw in [b'{"entity_id":"x","entity_id":"y"}',b'\xff',b'null',b'{"x":NaN}',b' '* (2*1024*1024+1)]:
            p=subprocess.run([sys.executable,"-B","-m",MOD],cwd=ROOT,input=raw,capture_output=True,timeout=15)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_exact_dependency_gate(self):
        api=get_api();req=envelope(api,[row("A",0,0)],["A"])
        with tempfile.TemporaryDirectory() as td:
            dst=pathlib.Path(td)
            paths=["portable_lattice/l04/query-rectangle/query_rectangle.py"]+[p[0] for p in api.SOURCE_PINS]
            for s in paths:
                p=dst/s;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/s,p)
            self.assertEqual(execute(dst,MOD,req).returncode,0)
            for s in paths[1:]:
                p=dst/s;raw=p.read_bytes();marker=b'print("UNEXPECTED_MARKER")\n';p.write_bytes(marker+raw[len(marker):])
                x=execute(dst,MOD,req);self.assertEqual(x.returncode,2);self.assertEqual(x.stdout,b"");self.assertNotIn(b"UNEXPECTED_MARKER",x.stderr);p.write_bytes(raw)
                p.unlink();x=execute(dst,MOD,req);self.assertEqual(x.returncode,2);p.write_bytes(raw)
    def test_real_refinement_and_allow_set_boundaries(self):
        api=get_api()
        ids=[f"id{i}" for i in range(256)]
        req=envelope(api,[row("id0",0,0)],ids,1,1)
        r=api.audit(req);self.assertEqual(r["acceptance"],"all");self.assertEqual(r["allowed_count"],256)
        req["allowed_revision_ids"].append("extra")
        self.assertEqual(execute(ROOT,MOD,req).returncode,2)
        # 45 x 45 distinct selected-boundary cuts, then 46 x 46 genuine
        # refinement exceeds 2048. Both original A surfaces are valid.
        for side in (45,46):
            req=envelope(api,[row(f"r{i}",i,i) for i in range(side)],["r0"],side,side)
            if side==45:
                r=api.audit(req);self.assertEqual(r["refined_cells"],2025)
            else:
                p=execute(ROOT,MOD,req);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_extreme_area_and_explicit_cap(self):
        api=get_api();s=dict(revisions=[],effective_start="0001-01-01T00:00:00Z",effective_end="9999-12-31T23:59:59Z",known_start="0001-01-01T00:00:00Z",known_end="9999-12-31T23:59:59Z")
        r=api.audit(dict(surface=s,surface_sha256=sha(api._SURFACE.surface(s)),entity_id="E",allowed_revision_ids=[]))
        self.assertGreater(r["areas"]["no_selection"],2**53);self.assertEqual(r["areas"]["no_selection"],315537897599**2)
        req=envelope(api,[row("A",0,0)],["A"])
        original=api.MAX_REFINED_CELLS
        try:
            api.MAX_REFINED_CELLS=0
            with self.assertRaises(ValueError):api.audit(req)
        finally:api.MAX_REFINED_CELLS=original
if __name__=="__main__":unittest.main()
