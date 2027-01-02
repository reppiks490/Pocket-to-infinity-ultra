import json
import subprocess
import sys
import unittest
from pathlib import Path
from nested_shape import InputError, compare, decode, MAX_DEPTH, MAX_NODES, MAX_PATHS, MAX_DOCUMENTS, MAX_BYTES

CLI=Path(__file__).with_name("nested_shape.py")


def get(result,path):
    return next(p for p in result["paths"] if p["path"]==path)


class NestedShapeTests(unittest.TestCase):
    def test_root_container_type_transition(self):
        r=compare({"a":1},[1],"value")
        root=get(r,[])
        self.assertEqual((root["before"]["types"],root["after"]["types"]),({"object":1},{"array":1}))
        self.assertEqual((root["types_removed"],root["types_added"]),(["object"],["array"]))
        self.assertEqual(root["presence_change"],"observed_on_both_sides")

    def test_document_counts_missing_and_null(self):
        r=compare([{"a":{"x":None}},{"a":{}},{}],[{"a":{"x":1}},{"a":{"x":None}}],"documents")
        p=get(r,[{"key":"a"},{"key":"x"}])
        self.assertEqual(p["before"],{"present":1,"absent":2,"types":{"null":1},"empty_objects":0,"empty_arrays":0})
        self.assertEqual(p["after"],{"present":2,"absent":0,"types":{"integer":1,"null":1},"empty_objects":0,"empty_arrays":0})
        self.assertEqual((p["types_added"],p["types_removed"]),(["integer"],[]))
        self.assertEqual((p["absent_rate_change"],p["null_rate_change"]),("decreased","increased"))

    def test_literal_keys_and_indices_never_collide(self):
        before=[{"a":{"0":1,"":2},"a.0":4,"a/0":5},{"a":[1]}]
        r=compare(before,[],"documents")
        expected=[[{"key":"a"},{"key":"0"}],[{"key":"a"},{"key":""}],[{"key":"a.0"}],[{"key":"a/0"}],[{"key":"a"},{"index":0}]]
        for path in expected:
            self.assertEqual(get(r,path)["before"]["present"],1)
        self.assertEqual(len(r["paths"]),7)

    def test_empty_object_and_array_recorded(self):
        r=compare([{},[],{"x":{}},{"x":[]}],[{"x":{}}],"documents")
        root=get(r,[])
        self.assertEqual(root["before"]["empty_objects"],1)
        self.assertEqual(root["before"]["empty_arrays"],1)
        x=get(r,[{"key":"x"}])
        self.assertEqual(x["before"]["types"],{"array":1,"object":1})
        self.assertEqual((x["before"]["empty_objects"],x["before"]["empty_arrays"]),(1,1))

    def test_scalar_types_are_distinct(self):
        r=compare([0,False,0.0,"",None],[],"documents")
        self.assertEqual(get(r,[])["before"]["types"],{"integer":1,"boolean":1,"real":1,"string":1,"null":1})

    def test_value_mode_root_array_keeps_indices(self):
        r=compare([{"x":1},None],[{"x":"1"}],"value")
        self.assertEqual((r["documents_before"],r["documents_after"]),(1,1))
        self.assertEqual(get(r,[{"index":1}])["presence_change"],"removed")
        self.assertEqual(get(r,[{"index":0},{"key":"x"}])["types_added"],["string"])

    def test_empty_dataset_not_comparable_root_explicit(self):
        r=compare([],[],"documents")
        self.assertEqual(len(r["paths"]),1)
        p=get(r,[])
        self.assertEqual(p["before"]["types"],{})
        self.assertEqual(p["presence_change"],"uncomparable_empty_dataset")
        self.assertFalse(r["comparison_available"])
        r=compare([], [{}, {"x":None}],"documents")
        p=get(r,[{"key":"x"}])
        self.assertEqual(p["presence_change"],"uncomparable_empty_dataset")
        self.assertEqual(p["types_added"],[])

    def test_permutation_stability_and_array_index_semantics(self):
        a=[{"x":[1,""]},{"a":None}]
        b=[{"x":[False,2.0]}, {}]
        self.assertEqual(compare(a,b,"documents"),compare(list(reversed(a)),list(reversed(b)),"documents"))
        self.assertNotEqual(compare([1,""],[],"value"),compare(["",1],[],"value"))

    def test_no_scalar_values_echo(self):
        r=json.dumps(compare({"x":"PRIVATE_LITERAL","y":12345},{"x":"OTHER","y":42},"value"))
        for value in ("PRIVATE_LITERAL","OTHER","12345"):
            self.assertNotIn(value,r)

    def test_type_refusals_and_bad_mode(self):
        for value in ({1:0},{"x":float("inf")},{"x":float("nan")},{"x":2**53},{"x":"\ud800"},{"\ud800":0},(1,),object()):
            with self.subTest(value=repr(value)),self.assertRaises(InputError):compare(value,None,"value")
        for mode in ("",None,"records",True):
            with self.assertRaises(InputError):compare([],[],mode)
        with self.assertRaises(InputError):compare({},[],"documents")

    def test_depth_bound_and_cycle(self):
        value=0
        for _ in range(MAX_DEPTH):value={"x":value}
        compare(value,None,"value")
        with self.assertRaises(InputError):compare({"x":value},None,"value")
        cycle={};cycle["x"]=cycle
        with self.assertRaises(InputError):compare(cycle,None,"value")

    def test_node_limit_including_container(self):
        a=[[0]*999 for _ in range(MAX_NODES//1000)]
        r=compare(a,[],"documents")
        self.assertEqual(r["nodes_before"],MAX_NODES)
        with self.assertRaises(InputError):compare(a+[None],[],"documents")

    def test_path_limit_exact_and_overage(self):
        a=[[0]*1000 for _ in range(4)]+[[0]*(MAX_PATHS-4006)]
        r=compare(a,[],"value")
        self.assertEqual(len(r["paths"]),MAX_PATHS)
        a[-1].append(0)
        with self.assertRaises(InputError):compare(a,[],"value")

    def test_docs_and_utf8_bounds(self):
        r=compare([None]*MAX_DOCUMENTS,[],"documents")
        self.assertEqual(r["documents_before"],MAX_DOCUMENTS)
        with self.assertRaises(InputError):compare([None]*(MAX_DOCUMENTS+1),[],"documents")
        compare({"é"*64:"é"*2048},None,"value")
        with self.assertRaises(InputError):compare({"é"*65:1},None,"value")
        with self.assertRaises(InputError):compare({"x":"é"*2049},None,"value")
        with self.assertRaises(InputError):compare(["x"*4096]*300,None,"value")

    def test_path_byte_budget_and_container_limits(self):
        value=[0]*1000
        for i in range(12):
            value={str(i)+"k"*124:value}
        with self.assertRaisesRegex(InputError,"path bytes"):
            compare(value,None,"value")
        with self.assertRaisesRegex(InputError,"array exceeds"):
            compare([0]*1001,None,"value")
        with self.assertRaisesRegex(InputError,"object exceeds"):
            compare({str(i):0 for i in range(129)},None,"value")

    def test_conservation_nested_paths_and_empty_containers(self):
        r=compare([{"a":[{},1,None]},{"a":[]}],[{},{"a":{}},None],"documents")
        for field in ("before","after"):
            total=0
            for p in r["paths"]:
                snap=p[field]
                self.assertEqual(snap["present"]+snap["absent"],r["documents_"+field])
                self.assertEqual(sum(snap["types"].values()),snap["present"])
                self.assertLessEqual(snap["empty_objects"],snap["types"].get("object",0))
                self.assertLessEqual(snap["empty_arrays"],snap["types"].get("array",0))
                total+=snap["present"]
            self.assertEqual(total,r["nodes_"+field])

    def test_exact_ratio_comparison_not_count_changes(self):
        r=compare([{"x":None},{}],[{"x":None},{},{"x":None},{}],"documents")
        p=get(r,[{"key":"x"}])
        self.assertEqual((p["absent_rate_change"],p["null_rate_change"]),("unchanged","unchanged"))

    def test_duplicate_nonfinite_transport(self):
        for raw in (b'{"before":{"x":{"y":1,"y":2}},"after":null,"mode":"value"}',
                    b'{"before":NaN,"after":null,"mode":"value"}',
                    b'{"before":1e999,"after":null,"mode":"value"}',
                    b'{"before":null,"after":null,"mode":"value","extra":true}', b'{', b'\xff',b' '*(MAX_BYTES+1)):
            with self.subTest(raw=raw[:70]),self.assertRaises(InputError):decode(raw)

    def test_actual_cli_success_and_refusal(self):
        data={"before":{"x":[0]},"after":{"x":[False]},"mode":"value"}
        p=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=json.dumps(data).encode(),capture_output=True,timeout=10,check=True)
        self.assertEqual(json.loads(p.stdout),compare(**data));self.assertEqual(p.stderr,b"")
        bad=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=b'{"before":{"PRIVATE":1,"PRIVATE":2},"after":null,"mode":"value"}',capture_output=True,timeout=10)
        self.assertEqual((bad.returncode,bad.stdout),(2,b""));self.assertNotIn(b"PRIVATE",bad.stderr)


if __name__=="__main__":
    unittest.main()
