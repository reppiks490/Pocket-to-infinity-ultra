"""Independent typed-path parent occurrence and contract-condition controls."""
import copy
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

from portable_lattice.l15 import nested_shape as old
context=importlib.import_module("portable_lattice.l15.parent-context.parent_context")

def child(key,kind="integer",required=True,nullable=False,card=None):
    return {"key":key,"allowed_kind":kind,"required":required,"nullable":nullable,"cardinality":card}

def req(before,after,path=None,contracts=None,pair=None,kind="object",card=None):
    return {"before":before,"after":after,"parent_path":path if path is not None else [{"key":"items"},{"any_index":True}],
            "parent_kind":kind,"child_contracts":contracts if contracts is not None else [child("a"),child("b")],
            "parent_cardinality":card,"co_occurrence":pair}

def h(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")).hexdigest()

def cli(request,raw=False,cwd=None):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l15.parent-context.parent_context"],
                          input=request if raw else json.dumps(request).encode(),capture_output=True,cwd=cwd)

def enumerate_parents(value,path):
    if not path:return [value]
    s=path[0];tail=path[1:]
    if "key" in s:
        return enumerate_parents(value[s["key"]],tail) if type(value) is dict and s["key"] in value else []
    if "index" in s:
        return enumerate_parents(value[s["index"]],tail) if type(value) is list and s["index"]<len(value) else []
    return [x for item in value for x in enumerate_parents(item,tail)] if type(value) is list else []

def independent_error(v,c):
    key=c["key"]
    if key not in v:return "required_missing" if c["required"] else None
    x=v[key]
    if x is None:return "forbidden_null" if not c["nullable"] else None
    kinds={bool:"boolean",int:"integer",float:"real",str:"string",list:"array",dict:"object"}
    if kinds[type(x)]!=c["allowed_kind"]:return "wrong_kind"
    card=c["cardinality"]
    if card is not None:
        if len(x)<card["min"]:return "cardinality_low"
        if len(x)>card["max"]:return "cardinality_high"
    return None

def independent_side(docs,p):
    groups=[enumerate_parents(d,p["parent_path"]) for d in docs]
    expected_type=dict(object=dict,array=list)[p["parent_kind"]]
    eligible=[[v for v in g if type(v) is expected_type] for g in groups]
    flat=[v for g in eligible for v in g]
    return groups,eligible,flat

class ContextTests(unittest.TestCase):
    def check(self,q):
        r=context.audit(q)
        old_result=old.compare(q["before"],q["after"],"documents")
        self.assertEqual(r["root_shape_sha256"],h(old_result))
        for side in ("before","after"):
            a=r[side];groups,eligible,flat=independent_side(q[side],q)
            counts=a["counts"]
            self.assertEqual(counts["documents"],len(groups))
            self.assertEqual(counts["documents_with_terminal"],sum(bool(g) for g in groups))
            self.assertEqual(counts["documents_with_eligible_parent"],sum(bool(g) for g in eligible))
            self.assertEqual(counts["terminal_occurrences"],sum(map(len,groups)))
            self.assertEqual(counts["eligible_parent_occurrences"],len(flat))
            self.assertEqual(counts["null_parent_occurrences"],sum(v is None for g in groups for v in g))
            self.assertEqual(counts["eligible_parent_occurrences"]+counts["null_parent_occurrences"]+counts["wrong_kind_parent_occurrences"],counts["terminal_occurrences"])
            self.assertEqual(counts["parents_with_violation"]+counts["parents_without_violation"],len(flat))
            self.assertTrue(all(a["conservation"].values()))
            contracts={c["key"]:c for c in q["child_contracts"]}
            if q["parent_kind"]=="object":
                bad=lambda v:any(independent_error(v,c) is not None for c in contracts.values())
            else:
                z=q["parent_cardinality"];bad=lambda v:not z["min"]<=len(v)<=z["max"]
            self.assertEqual(counts["parents_with_violation"],sum(bad(v) for v in flat))
            self.assertEqual(counts["documents_with_parent_violation"],sum(any(bad(v) for v in g) for g in eligible))
            for c in a["children"]:
                key=c["key"];self.assertEqual(c["absent"],sum(key not in v for v in flat))
                self.assertEqual(c["null"],sum(key in v and v[key] is None for v in flat))
                self.assertEqual(c["nonnull"],sum(key in v and v[key] is not None for v in flat))
                self.assertEqual(c["conforming"]+c["violating"],len(flat))
                errors=[independent_error(v,contracts[key]) for v in flat]
                for code in ("required_missing","forbidden_null","wrong_kind","cardinality_low","cardinality_high"):
                    self.assertEqual(c[code],errors.count(code))
                self.assertEqual(c["conforming"],errors.count(None))
            if q["co_occurrence"] is not None:
                x,y=q["co_occurrence"]
                co=a["co_occurrence"]
                self.assertEqual(co["both_present"],sum(x in v and y in v for v in flat))
                self.assertEqual(co["left_only"],sum(x in v and y not in v for v in flat))
                self.assertEqual(co["right_only"],sum(y in v and x not in v for v in flat))
                self.assertEqual(co["neither"],sum(x not in v and y not in v for v in flat))
                self.assertEqual(co["both_conforming"],sum(independent_error(v,contracts[x]) is None and independent_error(v,contracts[y]) is None for v in flat))
        return r

    def test_equal_margins_different_cooccurrence(self):
        q=req([{"items":[{"a":1,"b":2},{}]}],[{"items":[{"a":1},{"b":2}]}],pair=["a","b"])
        r=self.check(q)
        for b,a in zip(r["before"]["children"],r["after"]["children"]):
            self.assertEqual(b,a)
        self.assertEqual(r["before"]["co_occurrence"]["both_present"],1)
        self.assertEqual(r["after"]["co_occurrence"]["both_present"],0)
        self.assertEqual(r["before"]["counts"]["parents_with_violation"],1)
        self.assertEqual(r["after"]["counts"]["parents_with_violation"],2)

    def test_typed_paths_dots_astral_and_branch_failures(self):
        docs=[{"0":{"dot.𝄞":[{"x":1},None,[],{}]}},
              {"0":{"dot.𝄞":[]}}, {"0":None}, {}, {"0":{"dot.𝄞":False}}, [{"dot.𝄞":[{"x":1}]}]]
        path=[{"key":"0"},{"key":"dot.𝄞"},{"any_index":True}]
        q=req(docs,docs,path=path,contracts=[child("x")])
        r=self.check(q)["before"]
        self.assertEqual(r["counts"]["eligible_parent_occurrences"],2)
        self.assertEqual(r["counts"]["null_parent_occurrences"],1)
        self.assertEqual(r["counts"]["wrong_kind_parent_occurrences"],1)
        self.assertEqual(r["path_failures"],{"missing_key":1,"index_out_of_range":0,"empty_wildcard":1,"null_intermediate":1,"wrong_kind_intermediate":2})
        self.assertTrue(any(w["path"]==[{"key":"0"},{"key":"dot.𝄞"},{"index":3}] for w in r["witnesses"]))
        q["parent_path"]=[{"index":0},{"key":"dot.𝄞"},{"any_index":True}]
        self.assertEqual(self.check(q)["before"]["counts"]["eligible_parent_occurrences"],1)

    def test_child_rules_null_type_cardinality_and_privacy(self):
        docs=[{"items":[{},{"a":None},{"a":True},{"a":1.0},{"a":[]},{"a":[1,2,3]},{"a":[1],"b":"private-synthetic"}]}]
        q=req(docs,[],contracts=[child("a","array",True,False,{"min":1,"max":2}),child("b","string",False,True)],pair=["a","b"])
        r=self.check(q)
        a=r["before"]["children"][0]
        self.assertEqual((a["required_missing"],a["forbidden_null"],a["wrong_kind"],a["cardinality_low"],a["cardinality_high"],a["conforming"]),(1,1,2,1,1,1))
        self.assertEqual(a["cardinality_checked"],3)
        self.assertEqual(r["before"]["children"][1]["conforming"],7)
        self.assertEqual(r["before"]["co_occurrence"]["both_nonnull"],1)
        self.assertEqual(r["before"]["co_occurrence"]["both_conforming"],1)
        self.assertNotIn("private-synthetic",json.dumps(r))
        self.assertIsNone(r["after"]["parent_violation_fraction"])
        self.assertIsNone(r["comparison"]["parent_violation_rate_change"])

    def test_array_parent_cardinality_and_zero_denominators(self):
        q=req([{"items":[]},{"items":[1,2,3]},{"items":[0]},{}],[],
              path=[{"key":"items"}],kind="array",contracts=[],card={"min":1,"max":2})
        r=self.check(q);a=r["before"]["parent_cardinality"]
        self.assertEqual(a,{"checked":3,"below_min":1,"above_max":1,"within":1})
        self.assertEqual(r["before"]["counts"]["documents_without_eligible_parent"],1)
        self.assertEqual(r["before"]["counts"]["parents_with_violation"],2)
        self.assertIsNone(r["after"]["parent_violation_fraction"])

    def test_seeded_recursive_enumeration(self):
        rng=random.Random(1505)
        values=[None,False,1,1.0,[],[1],{},{"a":1},{"b":2},{"a":None,"b":2},{"a":True,"b":2}]
        for _ in range(120):
            docs=[{"items":[rng.choice(values) for j in range(rng.randrange(6))]} if rng.randrange(3) else rng.choice(values) for i in range(rng.randrange(8))]
            q=req(docs,list(reversed(docs)),pair=["a","b"])
            r=self.check(q)
            self.assertEqual(r["before"]["counts"],r["after"]["counts"])
            self.assertEqual(r["before"]["children"],r["after"]["children"])

    def test_witness_expansion_and_caps(self):
        q=req([{"items":[{} for _ in range(100)]}],[],pair=["a","b"])
        a=self.check(q)["before"]
        self.assertEqual(a["witness_counts"],{"total":200,"shown":context.MAX_WITNESSES,"omitted":200-context.MAX_WITNESSES})
        q=req([{"items":[{}]*1000},{"items":[{}]*1000},{"items":[{}]*49}],[])
        p=cli(q);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        q=req([{"items":[{}]*1000},{"items":[{}]*1000},{"items":[{}]*48}],[])
        a=self.check(q)["before"];self.assertEqual(a["counts"]["eligible_parent_occurrences"],context.MAX_TERMINALS)
        q=req([{"items":[None]*1000} for _ in range(9)],[],
              path=[{"key":"items"},{"any_index":True},{"key":"not_reached"}])
        p=cli(q);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        q=req([{"items":[None]*1000} for _ in range(8)]+[{"items":[None]*174}],[],
              path=[{"key":"items"},{"any_index":True},{"key":"not_reached"}])
        a=self.check(q)["before"]
        self.assertEqual(a["expansion_states"],context.MAX_EXPANSION_STATES)
        self.assertEqual(a["counts"]["terminal_occurrences"],0)
        q=req([{"items":[{}]}],[],contracts=[child(str(i)) for i in range(context.MAX_CONTRACTS)])
        self.assertEqual(len(self.check(q)["before"]["children"]),context.MAX_CONTRACTS)
        q["child_contracts"].append(child("overflow"))
        p=cli(q);self.assertEqual(p.returncode,2)
        q=req([{"items":[1,2]}],[])
        raw=json.dumps(q).encode()
        p=cli(raw+b" "*(context.MAX_INPUT_BYTES-len(raw)),raw=True)
        self.assertEqual(p.returncode,0,p.stderr)
        with patch.object(context,"MAX_OUTPUT_BYTES",32):
            with self.assertRaises(context.Refused):context.audit(q)

    def test_invalid_and_root_full_validation(self):
        base=req([{"items":[{"a":1}]}],[])
        bad=[]
        for mutate in (
          lambda x:x.update(parent_path=[{"key":"0","index":0}]),
          lambda x:x.update(parent_path=[{"index":True}]),
          lambda x:x.update(parent_path=[{"any_index":False}]),
          lambda x:x.update(parent_path=[{"key":"x"}]*25),
          lambda x:x.update(parent_kind="string"),
          lambda x:x.update(parent_cardinality={"min":0,"max":1}),
          lambda x:x["child_contracts"].append(x["child_contracts"][0]),
          lambda x:x["child_contracts"][0].update(required=1),
          lambda x:x["child_contracts"][0].update(allowed_kind="null"),
          lambda x:x["child_contracts"][0].update(cardinality={"min":0,"max":2}),
          lambda x:x.update(co_occurrence=["a","a"]),
          lambda x:x.update(co_occurrence=["a","absent"]),
          lambda x:x["before"].append({"outside_selected_path":"x"*4097}),
          lambda x:x["after"].append({"outside_selected_path":2**53}),
        ):
            z=copy.deepcopy(base);mutate(z);bad.append(z)
        for z in bad:
            p=cli(z);self.assertEqual(p.returncode,2,p.stdout[:1000]);self.assertEqual(p.stdout,b"")
            self.assertEqual(set(json.loads(p.stderr)),{"error"})
        for raw in (b'{"before":null,"before":null}',b'\xff',b'{"x":NaN}',b'{"x":1e999}',b" "*(context.MAX_INPUT_BYTES+1)):
            p=cli(raw,raw=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")

    def test_actual_cli_and_dependency_gate(self):
        q=req([{"items":[{"a":1,"b":2}]}],[{"items":[{"a":1.0}]}],pair=["a","b"])
        r=self.check(q);p=cli(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        old_cli=subprocess.run([sys.executable,"-B","-m","portable_lattice.l15.nested_shape"],
                               input=json.dumps({"before":q["before"],"after":q["after"],"mode":"documents"}).encode(),capture_output=True)
        self.assertEqual(old_cli.returncode,0,old_cli.stderr)
        self.assertEqual(h(json.loads(old_cli.stdout)),r["root_shape_sha256"])
        dep=Path(old.__file__).read_bytes();src=Path(context.__file__).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            own=Path(tmp)/"portable_lattice/l15/parent-context";own.mkdir(parents=True)
            (own/"parent_context.py").write_bytes(src);p=own.parent/"nested_shape.py"
            first,rest=dep.split(b"\n",1);marker=b'print("UNREVIEWED_MARKER")'
            changed=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(changed),len(dep))
            for content in (changed,dep+b'\nprint("UNREVIEWED_MARKER")\n',None):
                if content is None:p.unlink()
                else:p.write_bytes(content)
                out=cli(q,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
                self.assertEqual(json.loads(out.stderr),{"error":"pinned_dependency_mismatch"})
            p.write_bytes(dep);out=cli(q,cwd=tmp);self.assertEqual(out.returncode,0,out.stderr)

if __name__=="__main__":unittest.main()
