import itertools
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from portable_lattice.l08.compose.crosswalk_compose import (
    compose,decode,stable,verify_source_pin,SOURCE_SHA256,MAX_CATEGORIES,MAX_EDGES,MAX_INPUT_BYTES)
from portable_lattice.l08.crosswalk import audit

ROOT=Path(__file__).resolve().parents[3]

def spec(src,dst,mapping,mode="many_to_one",version="v1"):
    return {"source_vocab":src,"target_vocab":dst,"selected_version":version,"cardinality":mode,
            "edges":[{"source":a,"target":b,"version":version} for a,b in mapping]}

def typed(v):
    return {"type":{bool:"boolean",int:"integer",float:"real",str:"string"}[type(v)],
            "value":0.0 if type(v) is float and v==0 else v}

class ComposeTests(unittest.TestCase):
    def test_typed_bijective_witness_and_inverse(self):
        a=[True,1,1.0,"1"];b=[False,0,0.0,"0"];c=["b","i","r","s"]
        first=spec(a,b,list(zip(a,b)),"one_to_one","old")
        second=spec(list(reversed(b)),c,list(zip(b,c)),"one_to_one","new")
        r=compose(first,second)
        self.assertEqual(r["witnesses"],[{"source":typed(x),"middle":typed(y),"target":typed(z)} for x,y,z in zip(a,b,c)])
        self.assertEqual(r["final_mappings"],[{"source":typed(x),"target":typed(z)} for x,z in zip(a,c)])
        self.assertEqual(r["inverse"],[{"target":typed(z),"source":typed(x)} for x,z in zip(a,c)])
        self.assertEqual(r["cardinality"]["a_to_c_actual"],"one_to_one")
        self.assertEqual(r["loss_groups"],{"a_to_b":[],"b_to_c":[],"a_to_c":[]})

    def test_signed_real_zero_middle_normalization(self):
        first=spec(["zero"],[-0.0],[("zero",-0.0)])
        second=spec([0.0],["z"],[(-0.0,"z")])
        r=compose(first,second)
        mid=r["witnesses"][0]["middle"]
        self.assertEqual(mid,{"type":"real","value":0.0})
        self.assertEqual(math.copysign(1,mid["value"]),1)
        dup=spec(["a","b"],[-0.0,0.0],[("a",0.0),("b",-0.0)])
        with self.assertRaises(ValueError):compose(dup,second)

    def test_many_to_one_stage_and_final_loss_groups(self):
        first=spec(["a","b","c"],["x","y"],[("a","x"),("b","x"),("c","y")])
        second=spec(["x","y"],["z"],[("x","z"),("y","z")])
        r=compose(first,second)
        self.assertEqual(r["category_reductions"],{"a_to_b":1,"b_to_c":1,"a_to_c":2})
        self.assertEqual(r["loss_groups"]["a_to_b"],[{"target":typed("x"),"sources":[typed("a"),typed("b")],"source_count":2}])
        self.assertEqual(r["loss_groups"]["b_to_c"],[{"target":typed("z"),"sources":[typed("x"),typed("y")],"source_count":2}])
        self.assertEqual(r["loss_groups"]["a_to_c"][0]["source_count"],3)
        self.assertIsNone(r["inverse"])
        self.assertEqual(r["cardinality"]["a_to_c_actual"],"many_to_one")

    def test_declared_many_to_one_but_actual_bijection(self):
        first=spec(["a"],["m"],[("a","m")])
        second=spec(["m"],["c"],[("m","c")])
        r=compose(first,second)
        self.assertEqual(r["cardinality"]["a_to_b_declared"],"many_to_one")
        self.assertEqual(r["cardinality"]["a_to_b_actual"],"one_to_one")
        self.assertEqual(r["inverse"],[{"target":typed("c"),"source":typed("a")}])

    def test_exact_middle_vocab_not_python_equality(self):
        for x,y in ((True,1),(1,1.0),("1",1),("é","e\u0301")):
            with self.subTest(x=x,y=y),self.assertRaises(ValueError):
                compose(spec(["a"],[x],[("a",x)]),spec([y],["z"],[(y,"z")]))

    def test_selected_invalid_refusal_both_stages(self):
        first=spec(["a"],["m"],[("a","m")]);second=spec(["m"],["z"],[("m","z")])
        bads=[spec(["a"],["m"],[]),spec(["a"],["m"],[("a","m"),("a","m")]),
              spec(["a"],["m"],[("a","unknown")]),spec(["a","b"],["m"],[("a","m")]),
              spec(["a"],["m","n"],[("a","m"),("a","n")]),
              spec(["a","b"],["m"],[("a","m"),("b","m")],"one_to_one"),
              spec([],[],[]),dict(first,selected_version="absent")]
        for bad in bads:
            with self.subTest(bad=repr(bad)),self.assertRaises(ValueError):compose(bad,second)
            with self.assertRaises(ValueError):compose(first,bad)

    def test_unselected_invalid_does_not_fallback_or_block_valid_selected(self):
        first=spec(["a"],["m"],[("a","m")])
        first["edges"].append({"source":"unknown","target":"wrong","version":"other"})
        second=spec(["m"],["z"],[("m","z")])
        r=compose(first,second)
        stage=r["stage_audits"]["a_to_b"]
        self.assertTrue(stage["valid"]);self.assertEqual(stage["selected_version"],"v1")
        self.assertEqual(stage["other_version_count"],1)
        first["selected_version"]="other"
        with self.assertRaises(ValueError):compose(first,second)

    def test_permutation_deterministic(self):
        a=spec(["b","a"],["y","x"],[("b","y"),("a","x")])
        b=spec(["x","y"],["z"],[("x","z"),("y","z")])
        reorder=lambda x:{**x,"source_vocab":list(reversed(x["source_vocab"])),"target_vocab":list(reversed(x["target_vocab"])),"edges":list(reversed(x["edges"]))}
        self.assertEqual(compose(a,b),compose(reorder(a),reorder(b)))

    def test_exhaustive_small_independent_surjective_oracle(self):
        cases=0
        for a,b,c in ((["a","b","c"],[True,1],[0.0]),(["a","b","c"],[True,1],["u","v"]),
                      ([True,1],["x","y"],[0,0.0])):
            for f in itertools.product(range(len(b)),repeat=len(a)):
                if set(f)!=set(range(len(b))):continue
                for g in itertools.product(range(len(c)),repeat=len(b)):
                    if set(g)!=set(range(len(c))):continue
                    r=compose(spec(a,b,[(x,b[i]) for x,i in zip(a,f)]),spec(b,c,[(x,c[i]) for x,i in zip(b,g)]))
                    expected=[{"source":typed(a[i]),"middle":typed(b[f[i]]),"target":typed(c[g[f[i]]])} for i in range(len(a))]
                    self.assertEqual(r["witnesses"],expected)
                    self.assertEqual(r["final_mappings"],[{"source":x["source"],"target":x["target"]} for x in expected])
                    for j,z in enumerate(c):
                        group=[typed(a[i]) for i in range(len(a)) if g[f[i]]==j]
                        found=[x for x in r["loss_groups"]["a_to_c"] if x["target"]==typed(z)]
                        self.assertEqual(found,[{"target":typed(z),"sources":group,"source_count":len(group)}] if len(group)>1 else [])
                    self.assertEqual(r["inverse"] is not None,len(a)==len(c))
                    cases+=1
        self.assertEqual(cases,22)

    def test_bounds_categories_edges_and_input(self):
        first=spec(["a"],["m"],[("a","m")]);second=spec(["m"],["z"],[("m","z")])
        with self.assertRaises(ValueError):compose(spec([str(i) for i in range(MAX_CATEGORIES+1)],["m"],[]),second)
        with self.assertRaises(ValueError):compose(dict(first,edges=first["edges"]*(MAX_EDGES+1)),second)
        with self.assertRaises(ValueError):decode(b" "*(MAX_INPUT_BYTES+1))

    def test_maximum_category_bijection_and_integer_boundary(self):
        a=list(range(MAX_CATEGORIES))
        b=[f"m{i}" for i in a]
        c=[i+1000 for i in a]
        r=compose(spec(a,b,list(zip(a,b))),spec(b,c,list(zip(b,c))))
        self.assertEqual(r["counts"]["witnesses"],MAX_CATEGORIES)
        self.assertEqual(len(r["inverse"]),MAX_CATEGORIES)
        largest=(1<<2048)-1
        r=compose(spec([largest],["m"],[(largest,"m")]),spec(["m"],["z"],[("m","z")]))
        self.assertEqual(r["witnesses"][0]["source"],typed(largest))

    def test_direct_aggregate_input_bound(self):
        source="a"*512;middle="b"*512
        first=spec([source],[middle],[(source,middle)])
        first["edges"] += [{"source":source,"target":middle,"version":"old"}]*1100
        second=spec([middle],["z"],[(middle,"z")])
        with self.assertRaisesRegex(ValueError,"canonical composition input"):compose(first,second)

    def test_invalid_values_and_transport(self):
        good=spec(["m"],["z"],[("m","z")])
        for v in (None,[],{},float("nan"),float("inf"),"\ud800",1<<2048):
            with self.subTest(value=repr(v)[:80]),self.assertRaises(ValueError):compose(spec([v],["m"],[(v,"m")]),good)
        for raw in (b'{"a_to_b":{},"a_to_b":{},"b_to_c":{}}',b'{"a_to_b":{"source_vocab":[NaN]},"b_to_c":{}}',
                    b'{"a_to_b":{},"b_to_c":{},"extra":true}',b'{',b'\xff'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):decode(raw)

    def test_fixed_actual_cli_and_refusal(self):
        good={"a_to_b":spec(["a"],["m"],[("a","m")]),"b_to_c":spec(["m"],["z"],[("m","z")])}
        cmd=[sys.executable,"-B","-m","portable_lattice.l08.compose.crosswalk_compose"]
        p=subprocess.run(cmd,cwd=ROOT,input=stable(good),capture_output=True,timeout=10,check=True)
        self.assertEqual(p.stdout,stable(compose(**good))+b"\n");self.assertEqual(p.stderr,b"")
        good["b_to_c"]["selected_version"]="MISSING"
        p=subprocess.run(cmd,cwd=ROOT,input=stable(good),capture_output=True,timeout=10)
        self.assertEqual((p.returncode,p.stdout),(2,b""));self.assertNotIn(b"MISSING",p.stderr)

    def test_source_pin_and_injected_audit_discrepancy(self):
        self.assertEqual(verify_source_pin(),SOURCE_SHA256)
        first=spec(["a"],["m"],[("a","m")]);second=spec(["m"],["z"],[("m","z")])
        def bad(s):
            r=audit(s);r["selected"]["counts"]["mapped_sources"]+=1;return r
        with patch("portable_lattice.l08.crosswalk.audit",side_effect=bad):
            with self.assertRaises(RuntimeError):compose(first,second)

if __name__=="__main__":unittest.main()
