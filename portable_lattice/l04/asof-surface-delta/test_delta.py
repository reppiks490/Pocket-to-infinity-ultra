"""Independent dense bitemporal identity oracle and exact CLI controls."""
import collections
import copy
import datetime as dt
import hashlib
import importlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

delta=importlib.import_module("portable_lattice.l04.asof-surface-delta.surface_delta")
surface=delta._SURFACE
EPOCH=dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)

def stamp(s):return (EPOCH+dt.timedelta(seconds=s)).isoformat(timespec="seconds").replace("+00:00","Z")
def sec(s):return int((dt.datetime.fromisoformat(s[:-1]+"+00:00")-EPOCH).total_seconds())
def row(entity,rid,e,k,payload=None):
    return {"entity_id":entity,"revision_id":rid,"effective_at":stamp(e),"recorded_at":stamp(k),"payload":payload or {"value":"synthetic-private"}}
def spec(rows,es=0,ee=5,ks=0,ke=5):
    return {"revisions":rows,"effective_start":stamp(es),"effective_end":stamp(ee),"known_start":stamp(ks),"known_end":stamp(ke)}
def sha(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")).hexdigest()
def request(before,after):
    return {"before":before,"after":after,"before_surface_sha256":sha(surface.surface(before)),"after_surface_sha256":sha(surface.surface(after))}
def cli(q,raw=False,cwd=None):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l04.asof-surface-delta.surface_delta"],input=q if raw else json.dumps(q).encode(),capture_output=True,cwd=cwd)
def select(rows,e,k):
    candidates=collections.defaultdict(list)
    for r in rows:
        if sec(r["effective_at"])<=e and sec(r["recorded_at"])<=k:candidates[r["entity_id"]].append(r)
    return {entity:max(rs,key=lambda r:(r["effective_at"],r["recorded_at"]))["revision_id"] for entity,rs in candidates.items()}
def cat(a,b):
    if a is None:return "unchanged_absent" if b is None else "gained"
    if b is None:return "lost"
    return "unchanged_selected" if a==b else "changed"

class DeltaTests(unittest.TestCase):
    def check(self,q):
        r=delta.audit(q)
        self.assertEqual(r["before_surface_sha256"],q["before_surface_sha256"])
        self.assertEqual(r["after_surface_sha256"],q["after_surface_sha256"])
        b,a=q["before"],q["after"]
        es,ee,ks,ke=(sec(b[x]) for x in ("effective_start","effective_end","known_start","known_end"))
        points={(e,k):(select(b["revisions"],e,k),select(a["revisions"],e,k)) for e in range(es,ee) for k in range(ks,ke)}
        universe=sorted({entity for left,right in points.values() for entity in left.keys()|right.keys()})
        self.assertEqual([x["entity_id"] for x in r["entities"]],universe)
        self.assertEqual(r["area_seconds_squared"],len(points))
        self.assertEqual(sum(x["area_seconds_squared"] for x in r["cells"]),len(points))
        expected={entity:collections.Counter(cat(left.get(entity),right.get(entity)) for left,right in points.values()) for entity in universe}
        for entity in r["entities"]:
            self.assertEqual(entity["areas"],{k:expected[entity["entity_id"]][k] for k in delta.CATEGORIES})
        for (e,k),(left,right) in points.items():
            cells=[c for c in r["cells"] if sec(c["effective_start"])<=e<sec(c["effective_end"]) and sec(c["known_start"])<=k<sec(c["known_end"])]
            self.assertEqual(len(cells),1)
            observed={t["entity_id"]:(t["before_revision_id"],t["after_revision_id"],t["category"]) for t in cells[0]["transitions"]}
            self.assertEqual(observed,{entity:(left.get(entity),right.get(entity),cat(left.get(entity),right.get(entity))) for entity in left.keys()|right.keys()})
        self.assertTrue(all(r["conservation"].values()))
        return r

    def test_late_revision_changed_gained_lost_equal_payload(self):
        before=spec([row("e","base",0,0),row("e","new",2,1),row("lost","old",1,2)])
        after=spec([row("e","base",0,0),row("e","new2",2,1),row("e","late",1,3),row("gained","g",0,2),
                    row("future-entity","FUTURE-ID",5,5)])
        q=request(before,after);r=self.check(q)
        em={x["entity_id"]:x["areas"] for x in r["entities"]}
        self.assertGreater(em["e"]["changed"],0)
        self.assertGreater(em["e"]["unchanged_selected"],0)
        self.assertGreater(em["gained"]["gained"],0)
        self.assertGreater(em["lost"]["lost"],0)
        self.assertNotIn("FUTURE-ID",json.dumps(r))
        self.assertNotIn("future-entity",json.dumps(r))
        self.assertNotIn("synthetic-private",json.dumps(r))
        # Same revision ID with changed raw payload is an unchanged identity,
        # not a content-equality promise.
        x=spec([row("x","same",0,0,{"v":1})])
        y=spec([row("x","same",0,0,{"v":2})])
        rr=self.check(request(x,y))
        self.assertEqual(rr["entities"][0]["areas"]["unchanged_selected"],25)
        # Revision IDs are compared WITH their selected entity. Moving the
        # same literal ID between entities is a loss and gain, not continuity.
        rr=self.check(request(spec([row("old-entity","same-id",0,0)]),spec([row("new-entity","same-id",0,0)])))
        counts={x["entity_id"]:x["areas"] for x in rr["entities"]}
        self.assertEqual(counts["old-entity"]["lost"],25)
        self.assertEqual(counts["new-entity"]["gained"],25)

    def test_zero_area_and_no_selection(self):
        for b,a in [(spec([],0,0,0,5),spec([row("future","f",0,0)],0,0,0,5)),
                    (spec([],0,5,2,2),spec([],0,5,2,2)),
                    (spec([row("f","f",5,5)]),spec([]))]:
            r=self.check(request(b,a));self.assertEqual(r["entities"],[])
            if not r["area_seconds_squared"]:self.assertEqual(r["cells"],[])
        r=self.check(request(spec([]),spec([])))
        self.assertEqual(len(r["cells"]),1);self.assertEqual(r["cells"][0]["transitions"],[])

    def test_seeded_independent_dense_oracle(self):
        rng=random.Random(404)
        for i in range(80):
            def make(side):
                coords=set();rows=[]
                for j in range(rng.randrange(9)):
                    c=(rng.choice(["a","b","𝄞"]),rng.randrange(-1,7),rng.randrange(-1,7))
                    if c in coords:continue
                    coords.add(c);rows.append(row(c[0],side+str(j),c[1],c[2],{"v":1}))
                return rows
            q=request(spec(make("b")),spec(make("a")))
            self.check(q)

    def test_permutation_and_area_large(self):
        q=request(spec([row("e","b",0,1),row("e","a",2,2)]),spec([row("e","c",0,1)]))
        r=self.check(q)
        q["before"]["revisions"].reverse()
        # Exact surface report does not depend on original row order.
        q["before_surface_sha256"]=sha(surface.surface(q["before"]))
        p=delta.audit(q)
        self.assertEqual(r["cells"],p["cells"]);self.assertEqual(r["entities"],p["entities"])
        huge={"revisions":[],"effective_start":"0001-01-01T00:00:00Z","effective_end":"9999-12-31T23:59:59Z",
              "known_start":"0001-01-01T00:00:00Z","known_end":"9999-12-31T23:59:59Z"}
        r=delta.audit(request(huge,huge))
        span=(dt.datetime(9999,12,31,23,59,59,tzinfo=dt.timezone.utc)-dt.datetime(1,1,1,tzinfo=dt.timezone.utc))
        n=span.days*86400+span.seconds
        self.assertEqual(r["area_seconds_squared"],n*n)
        self.assertGreater(r["area_seconds_squared"],2**53)

    def test_actual_cli_and_original_lookup(self):
        q=request(spec([row("e","a",0,0)]),spec([row("e","b",2,1)]))
        r=self.check(q);p=cli(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        for side in ("before","after"):
            for e,k in ((0,0),(2,1),(4,4)):
                cmd=[sys.executable,"-B","portable_lattice/l04/asof-surface/surface.py","--lookup",stamp(e),stamp(k)]
                old=subprocess.run(cmd,input=json.dumps(q[side]).encode(),capture_output=True)
                self.assertEqual(old.returncode,0,old.stderr)
                observed={x["entity_id"]:x["revision_id"] for x in json.loads(old.stdout)["selected"]}
                expected=select(q[side]["revisions"],e,k)
                self.assertEqual(observed,expected)

    def test_tamper_invalid_windows_and_revisions(self):
        base=request(spec([row("e","a",0,0)]),spec([row("e","b",1,1)]))
        mutations=[
            lambda q:q.update(before_surface_sha256="0"*64),
            lambda q:q.update(after_surface_sha256="0"*64),
            lambda q:q["after"].update(effective_end=stamp(6)),
            lambda q:q["after"].update(known_start=stamp(6)),
            lambda q:q["before"]["revisions"].append(q["before"]["revisions"][0]),
            lambda q:q["before"]["revisions"].append(row("e","different",0,0)),
            lambda q:q["after"]["revisions"].append(row("future","bad",20,20,{"nested":[1]})),
            lambda q:q["after"]["revisions"][0].update(recorded_at="invalid"),
            lambda q:q.update(extra=True),
            lambda q:q.pop("before"),
        ]
        for mutate in mutations:
            q=copy.deepcopy(base);mutate(q);p=cli(q)
            self.assertEqual(p.returncode,2,p.stdout[:1000]);self.assertEqual(p.stdout,b"")
            self.assertEqual(set(json.loads(p.stderr)),{"error"})
        for raw in (b'{"before":null,"before":null}',b'\xff',b'{"x":NaN}',b'{"x":1e999}',b" "*(delta.MAX_INPUT_BYTES+1)):
            p=cli(raw,raw=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")

    def test_refinement_caps_and_exact_wire(self):
        b=spec([row("e","b"+str(i),i*2,0) for i in range(1,51)],0,105,0,1)
        a=spec([row("e","a"+str(i),i*2-1,0) for i in range(1,51)],0,105,0,1)
        p=cli(request(b,a));self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        q=request(spec([row("x","x",1,1)]),spec([row("x","y",2,2)]))
        for cap in ("MAX_REFINED_CELLS","MAX_LOOKUP_WORK","MAX_TRANSITION_ENTRIES","MAX_OUTPUT_BYTES"):
            with patch.object(delta,cap,1):
                with self.assertRaises(delta.Refused):delta.audit(q)
        wire=json.dumps(q).encode()
        p=cli(wire+b" "*(delta.MAX_INPUT_BYTES-len(wire)),raw=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),delta.audit(q))

    def test_dependency_pre_activation_gate(self):
        q=request(spec([]),spec([]));base=Path(delta.__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp);own=target/"portable_lattice/l04/asof-surface-delta";own.mkdir(parents=True)
            (own/"surface_delta.py").write_bytes(Path(delta.__file__).read_bytes())
            for name,size,pin in delta.SOURCE_PINS:
                p=target/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((base/name).read_bytes())
            # The root has no future import; replacing docstring with a same-length benign marker stays valid Python.
            p=target/"portable_lattice/l04/bitemporal.py";src=p.read_bytes()
            first,rest=src.split(b"\n",1);marker=b'print("UNREVIEWED_MARKER")'
            changed=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(changed),len(src))
            for data in (changed,src+b'\nprint("UNREVIEWED_MARKER")\n',None):
                if data is None:p.unlink()
                else:p.write_bytes(data)
                out=cli(q,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
                self.assertEqual(json.loads(out.stderr),{"error":"pinned_dependency_mismatch"})
            p.write_bytes(src);out=cli(q,cwd=tmp);self.assertEqual(out.returncode,0,out.stderr)
            p=target/"portable_lattice/l04/asof-surface/surface.py";src=p.read_bytes()
            first,rest=src.split(b"\n",1)
            changed=b"#"+b" "*(len(first)-1)+b"\n"+rest
            self.assertEqual(len(changed),len(src))
            p.write_bytes(changed)
            out=cli(q,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
            self.assertEqual(json.loads(out.stderr),{"error":"pinned_dependency_mismatch"})
            p.unlink()
            out=cli(q,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
            self.assertEqual(json.loads(out.stderr),{"error":"pinned_dependency_mismatch"})
            p.write_bytes(src);out=cli(q,cwd=tmp);self.assertEqual(out.returncode,0,out.stderr)

if __name__=="__main__":unittest.main()
