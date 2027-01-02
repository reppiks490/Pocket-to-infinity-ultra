import itertools
import json
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from portable_lattice.l15.wildcard.wildcard_shape import (
    compare,decode,stable,verify_source_pin,SOURCE_SHA256,MAX_INPUT_BYTES)
from portable_lattice.l15.nested_shape import compare as positional

ROOT=Path(__file__).resolve().parents[3]
ITEM={"any_index":True}

def get(r,path):
    return next(x for x in r["paths"] if x["path"]==path)

def k(name):return {"key":name}

class WildcardTests(unittest.TestCase):
    def test_occurrences_exceed_document_count_and_null_doc_rate(self):
        b=[{"x":[None,1,2]},{"x":[None]},{}]
        a=[{"x":[False,False]},{"x":[]}]
        p=get(compare(b,a,"documents"),[k("x"),ITEM])
        self.assertEqual(p["before"],{"occurrences":4,"documents_present":2,"documents_absent":1,
                         "documents_with_null":2,"documents_with_nonnull":1,"types":{"integer":2,"null":2},
                         "empty_objects":0,"empty_arrays":0})
        self.assertEqual(p["after"],{"occurrences":2,"documents_present":1,"documents_absent":1,
                         "documents_with_null":0,"documents_with_nonnull":1,"types":{"boolean":2},
                         "empty_objects":0,"empty_arrays":0})
        self.assertEqual((p["absent_rate_change"],p["null_document_rate_change"]),("increased","decreased"))

    def test_array_reorder_invariant_vs_positional(self):
        b={"x":[1,"a",None,{}]};a={"x":[False,[],{"v":1}]}
        br={"x":list(reversed(b["x"]))};ar={"x":list(reversed(a["x"]))}
        self.assertEqual(compare(b,a,"value"),compare(br,ar,"value"))
        self.assertNotEqual(positional(b,a,"value"),positional(br,ar,"value"))

    def test_nested_arrays_and_document_overlap(self):
        r=compare({"data":[[{"v":None},{}],[{"v":1},{"v":False}]]},{}, "value")
        p=get(r,[k("data"),ITEM,ITEM,k("v")])["before"]
        self.assertEqual((p["occurrences"],p["documents_present"],p["documents_with_null"],p["documents_with_nonnull"]),(3,1,1,1))
        self.assertEqual(p["types"],{"null":1,"integer":1,"boolean":1})

    def test_literal_wildcard_keys_collision_resistance(self):
        x={"*":[{"any_index":1}],"any_index":{"0":False},"a.b":{"a/b":None},"":"x"}
        r=compare(x,{},"value")
        for path in ([k("*"),ITEM,k("any_index")],[k("any_index"),k("0")],[k("a.b"),k("a/b")],[k("")]):
            self.assertEqual(get(r,path)["before"]["occurrences"],1)

    def test_empty_containers_root_and_nested_occurrences(self):
        r=compare([{},[],[{},[],{}]],[None],"documents")
        root=get(r,[])["before"]
        self.assertEqual(root["types"],{"object":1,"array":2})
        self.assertEqual((root["empty_objects"],root["empty_arrays"]),(1,1))
        item=get(r,[ITEM])["before"]
        self.assertEqual(item["types"],{"object":2,"array":1})
        self.assertEqual((item["empty_objects"],item["empty_arrays"],item["documents_present"]),(2,1,1))

    def test_empty_root_and_noncomparable_modes(self):
        r=compare([],[],"documents")
        self.assertEqual(len(r["paths"]),1)
        self.assertEqual(get(r,[])["before"]["occurrences"],0)
        self.assertFalse(r["comparison_available"])
        self.assertEqual(get(r,[])["presence_change"],"uncomparable_empty_dataset")
        r=compare([],{"x":[1]},"value")
        self.assertEqual(get(r,[])["before"]["empty_arrays"],1)
        self.assertTrue(r["comparison_available"])
        r=compare([], [{"x":[None]}],"documents")
        p=get(r,[k("x"),ITEM])
        self.assertEqual(p["types_added"],[])
        self.assertEqual(p["null_document_rate_change"],"uncomparable_empty_dataset")

    def test_exact_document_denominator_rates(self):
        b=[{"x":[None,None]},{}];a=[{"x":[None]},{},{"x":[None,None,None]},{}]
        p=get(compare(b,a,"documents"),[k("x"),ITEM])
        self.assertEqual((p["absent_rate_change"],p["null_document_rate_change"]),("unchanged","unchanged"))

    def test_independent_recursive_oracle(self):
        samples=[None,{},[],[0,False,None],{"k":[{},[None,1]]},{"*":{"0":[1,"1"]}}]
        label={type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string",dict:"object",list:"array"}
        def expected(docs):
            by_path={}
            def visit(value,path,local):
                local.setdefault(path,[]).append(value)
                if type(value) is dict:
                    for key,v in value.items():visit(v,path+(("K",key),),local)
                elif type(value) is list:
                    for v in value:visit(v,path+(("A",),),local)
            for i,doc in enumerate(docs):
                local={};visit(doc,(),local)
                for path,values in local.items():by_path.setdefault(path,[]).append(values)
            out={}
            for path,doc_values in by_path.items():
                all_values=[v for vs in doc_values for v in vs]
                out[path]={"occurrences":len(all_values),"documents_present":len(doc_values),
                           "documents_absent":len(docs)-len(doc_values),
                           "documents_with_null":sum(any(v is None for v in vs) for vs in doc_values),
                           "documents_with_nonnull":sum(any(v is not None for v in vs) for vs in doc_values),
                           "types":dict(Counter(label[type(v)] for v in all_values)),
                           "empty_objects":sum(type(v) is dict and not v for v in all_values),
                           "empty_arrays":sum(type(v) is list and not v for v in all_values)}
            return out
        for b,a in itertools.product(samples,repeat=2):
            before=[b,a];after=[a,a]
            r=compare(before,after,"documents")
            for side,docs in (("before",before),("after",after)):
                e=expected(docs)
                for x in r["paths"]:
                    path=tuple(("K",p["key"]) if "key" in p else ("A",) for p in x["path"])
                    empty={"occurrences":0,"documents_present":0,"documents_absent":len(docs),
                           "documents_with_null":0,"documents_with_nonnull":0,"types":{},"empty_objects":0,"empty_arrays":0}
                    self.assertEqual(x[side],e.get(path,empty))
                self.assertEqual(sum(p[side]["occurrences"] for p in r["paths"]),r["nodes_"+side])

    def test_actual_positional_aggregation_conservation(self):
        b=[{"x":[0,False,{},[]]},{"x":[1]}];a=[{"x":[None,None]}]
        r=compare(b,a,"documents")
        p=positional(b,a,"documents")
        self.assertEqual((r["nodes_before"],r["nodes_after"]),(p["nodes_before"],p["nodes_after"]))
        self.assertTrue(r["positional_aggregate_verified"])
        self.assertEqual(sum(x["before"]["occurrences"] for x in r["paths"]),r["nodes_before"])

    def test_no_scalar_values_echo(self):
        report=stable(compare({"x":["PRIVATE",123456]},{"x":["OTHER"]},"value")).decode()
        for v in ("PRIVATE","OTHER","123456"):self.assertNotIn(v,report)

    def test_original_bounds_and_validation(self):
        depth=0
        for _ in range(25):depth=[depth]
        for value in (depth,[0]*1001,{"x":float("nan")},{1:0},{"x":"\ud800"},1<<53):
            with self.subTest(value=repr(value)[:50]),self.assertRaises(ValueError):compare(value,None,"value")
        with self.assertRaises(ValueError):compare([None]*1001,[],"documents")
        with self.assertRaises(ValueError):compare({},[],"documents")
        with self.assertRaises(ValueError):compare([],[],"unknown")
        with self.assertRaises(ValueError):decode(b" "*(MAX_INPUT_BYTES+1))

    def test_maximum_original_node_conservation_and_guard(self):
        docs=[[0]*999 for _ in range(20)]
        r=compare(docs,[],"documents")
        self.assertEqual(r["nodes_before"],20000)
        self.assertEqual(get(r,[ITEM])["before"]["occurrences"],19980)
        self.assertEqual(get(r,[ITEM])["before"]["documents_present"],20)
        with self.assertRaises(ValueError):compare(docs+[None],[],"documents")
        with patch("portable_lattice.l15.wildcard.wildcard_shape.MAX_WILDCARD_PATH_BYTES",4):
            with self.assertRaisesRegex(ValueError,"wildcard path bound"):compare([1],[],"value")

    def test_nested_reorder_and_duplicate_multiplicity(self):
        b={"x":[[None,0],[False,{}]]};reordered={"x":[[{},False],[0,None]]}
        self.assertEqual(compare(b,b,"value"),compare(reordered,b,"value"))
        changed={"x":[[None,0,0],[False,{}]]}
        p=get(compare(b,changed,"value"),[k("x"),ITEM,ITEM])
        self.assertEqual((p["before"]["occurrences"],p["after"]["occurrences"]),(4,5))
        self.assertEqual((p["before"]["documents_present"],p["after"]["documents_present"]),(1,1))

    def test_duplicate_nonfinite_and_transport_refusal(self):
        for raw in (b'{"before":{"x":1,"x":2},"after":null,"mode":"value"}',
                    b'{"before":[NaN],"after":null,"mode":"value"}',
                    b'{"before":1e999,"after":null,"mode":"value"}',
                    b'{"before":null,"after":null,"mode":"value","extra":true}',b'{',b'\xff'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):decode(raw)

    def test_actual_cli_and_static_refusal(self):
        q={"before":{"x":[0,False]},"after":{"x":[None]},"mode":"value"}
        cmd=[sys.executable,"-B","-m","portable_lattice.l15.wildcard.wildcard_shape"]
        p=subprocess.run(cmd,input=stable(q),cwd=ROOT,capture_output=True,timeout=10,check=True)
        self.assertEqual(p.stdout,stable(compare(**q))+b"\n");self.assertEqual(p.stderr,b"")
        p=subprocess.run(cmd,input=b'{"before":{"PRIVATE":1,"PRIVATE":2},"after":null,"mode":"value"}',cwd=ROOT,capture_output=True,timeout=10)
        self.assertEqual((p.returncode,p.stdout),(2,b""));self.assertNotIn(b"PRIVATE",p.stderr)

    def test_pin_and_injected_aggregate_discrepancy(self):
        self.assertEqual(verify_source_pin(),SOURCE_SHA256)
        def bad(*args):
            r=positional(*args);r["paths"][0]["before"]["types"]["object"]=999;return r
        with patch("portable_lattice.l15.nested_shape.compare",side_effect=bad):
            with self.assertRaises(RuntimeError):compare({"x":[1]},{},"value")

if __name__=="__main__":unittest.main()
