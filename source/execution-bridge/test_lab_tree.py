"""Tree operations must remain reversible across the actual JSON boundary."""
import json
import random
import unittest

from pocket_executor import Executor, canonical
from lab_core import TOOLS, Refused


def call(name, **kwargs):
    op = TOOLS["tree."+name]
    return json.loads(canonical(op.execute(op.validate(kwargs), None)))


class TreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Executor()
        import lab_tree
        cls.t = lab_tree

    def test_contracts(self):
        for name, op in TOOLS.items():
            if not name.startswith("tree."):
                continue
            with self.subTest(name=name):
                result = call(name[5:], **op.example)
                self.assertEqual(canonical(result), canonical(call(name[5:], **op.example)))
                self.assertEqual(canonical(op.expected), canonical({key: result[key] for key in op.expected}))
                with self.assertRaises(Refused):
                    op.validate(dict(op.example, unexpected=True))

    def test_shuffled_round_trips(self):
        rng = random.Random(2026)
        keys = ["", "0", "01", "~1", "/", "~/", "a.b", "café", "x\ny", "😀", "*", "\0"]
        leaves = [None, True, False, 0, 1, 1.0, -0.0, 1e-300, -10**12, 1e12, "", "e\u0301", [], {}]

        def value(depth):
            if depth == 0 or rng.random() < .45:
                return rng.choice(leaves)
            if rng.random() < .5:
                return [value(depth-1) for _ in range(rng.randrange(4))]
            return {key: value(depth-1) for key in rng.sample(keys, rng.randrange(4))}

        for original in leaves + [value(5) for _ in range(160)]:
            out = call("flatten", document={"~/": original}, pointer="/~0~1")
            rng.shuffle(out["nodes"])
            restored = call("unflatten", nodes=out["nodes"])
            self.assertEqual(canonical(restored["document"]), canonical(original))
            self.assertEqual(restored["root_type"], out["root_type"])
        document = {key: leaves[i] for i, key in enumerate(keys)}
        table = call("flatten", document=document)["nodes"]
        self.assertIn(["/~01", "integer", 0], table)
        self.assertEqual(canonical(call("unflatten", nodes=table)["document"]), canonical(document))

    def test_damaged_tables(self):
        root = ["", "object", 1]
        arr = ["", "array", 1]
        for rows in [
            [], [["/x", "integer", 5]], [["", "object", 0], ["", "array", 0]],
            [root, ["/x", "integer", 5], ["/x", "integer", 7]], [root, ["/x/missing", "null", None]],
            [["", "object", 2], ["/a", "null", None], ["/a/x", "integer", 1]],
            [["", "object", 1], ["/a", "array", 1], ["/b", "integer", 1]],
            [arr, ["/1", "integer", 1]], [arr, ["/00", "integer", 1]], [arr, ["/٠", "integer", 1]],
            [root, ["/~2", "null", None]], [root, ["no-leading-slash", "number", 0.0]],
            [root, ["/~", "object", 0]], [root, ["/"*15, "array", 0]],
            [["", "array", True]], [["", "object", -1]], [["", "array", 513]], [["", "unknown", None]],
            [["", "boolean", 1]], [["", "integer", 1.0]], [["", "number", 1]], [["", "number", 1e13]],
            [["", "number", float("inf")]], [["", "string", []]], [["", "null", False]], [[[], "array", 0]],
        ]:
            with self.subTest(rows=rows), self.assertRaises(Refused):
                call("unflatten", nodes=rows)
        for reserved in ("constructor", "prototype", "__proto__", "$ref"):
            with self.assertRaises(Refused):
                call("unflatten", nodes=[root, ["/"+reserved, "null", None]])
            with self.assertRaises(Refused):
                call("relocate", document={"x": 5}, moves=[["/x", "/"+reserved]])
            with self.assertRaises(Refused):
                call("apply_changes", document={}, changes=[dict(path="/"+reserved, before=[], after=[1])])

    def test_flatten_budget(self):
        key = "k"*900
        with self.assertRaises(Refused):
            call("flatten", document={key: list(range(42))})
        result = call("flatten", document={key: list(range(42))}, pointer="/"+key)
        self.assertEqual(call("unflatten", nodes=result["nodes"])["document"], list(range(42)))
        with self.assertRaises(Refused):
            call("flatten", document={"x": []}, pointer="/x/0")
        with self.assertRaises(Refused):
            call("flatten", document={str(i): i for i in range(512)})

    def test_two_way_edits(self):
        a = {"n": 1, "a": [-0.0, True, 1, None], "": {"~/a": 5}, "removed": None, "x": []}
        b = {"n": 1.0, "a": [0.0, 1, True, None], "": {"~/a": 4}, "new": None, "x": [0]}
        edits = call("diff", before=a, after=b)["changes"]
        self.assertEqual(len(edits), 8)
        self.assertIn(dict(path="//~0~1a", before=[5], after=[4]), edits)
        self.assertEqual(canonical(call("apply_changes", document=a, changes=edits[::-1])["document"]), canonical(b))
        self.assertEqual(canonical(call("apply_changes", document=b, changes=edits, reverse=True)["document"]), canonical(a))
        self.assertEqual(call("diff", before=b, after=b)["count"], 0)
        self.assertEqual(call("apply_changes", document=a, changes=[])["document"], a)
        rng = random.Random(445)
        values = [{}, [], 1.0, 1, True, -0.0, None, {"": [1, True, None]}]
        for _ in range(80):
            a, b = ({"x/y": rng.choices(values, k=rng.randrange(8)), "~": rng.choice(values)} for i in range(2))
            edits = call("diff", before=a, after=b)["changes"]
            forward = call("apply_changes", document=a, changes=edits)["document"]
            back = call("apply_changes", document=forward, changes=edits, reverse=True)["document"]
            self.assertEqual(canonical(forward), canonical(b))
            self.assertEqual(canonical(back), canonical(a))

    def test_reject_conflicting_writes(self):
        doc = {"a": {"b": 1}, "flag": True, "nums": [2]}
        original = canonical(doc)
        valid = dict(path="/a/b", before=[1], after=[2])
        for bad in [
            valid, dict(path="/a", before=[{"b": 1}], after=[{}]),
            dict(path="/flag", before=[1], after=[]), dict(path="/flag", before=[], after=[0]),
            dict(path="/nums/0", before=[2], after=[]), dict(path="/nums/1", before=[], after=[2]),
            dict(path="/q", before=[], after=[]), dict(path="/q", before=[], after=[1, 2]),
            dict(path="/missing/x", before=[], after=[3]), dict(path="/q", before=[]),
        ]:
            with self.subTest(bad=bad), self.assertRaises(Refused):
                self.t.apply_changes(doc, [valid, bad])
            self.assertEqual(canonical(doc), original)
        self.assertEqual(self.t.apply_changes(doc, [valid])["document"]["a"]["b"], 2)
        self.assertEqual(canonical(doc), original)

    def test_three_way_conflict_evidence(self):
        base = {"a": {"~": None}, "b": [1, 2], "c": True}
        left = {"a": {}, "b": [0, 2], "c": 1}
        right = {"a": {"~": 3}, "b": [1, 0], "c": 1.0}
        r = call("merge_three_way", base=base, left=left, right=right)
        self.assertFalse(r["clean"])
        self.assertNotIn("document", r)
        self.assertEqual([item["path"] for item in r["conflicts"]], ["/a/~0", "/b", "/c"])
        self.assertEqual(r["conflicts"][0], dict(path="/a/~0", base=[None], left=[], right=[3]))
        r = call("merge_three_way", base={"remove": 4}, left={"new": {"a": 2}},
                 right={"new": {"b": 3}, "remove": 4})
        self.assertEqual(r["document"], {"new": {"a": 2, "b": 3}})

    def test_member_cycles_and_refusals(self):
        doc = {"a": 1, "b": 2, "nest": [{"~": 3}]}
        moves = [["/a", "/b"], ["/b", "/nest/0/~0"], ["/nest/0/~0", "/a"]]
        result = call("relocate", document=doc, moves=moves)
        self.assertEqual(result["document"], {"a": 3, "b": 1, "nest": [{"~": 2}]})
        for pairs in [
            [["/a", "/b"]], [["/a", "/c"], ["/b", "/c"]], [["/a", "/c"], ["/a", "/d"]],
            [["/nest", "/nest/0/new"]], [["/nest/0", "/b"]], [["/a", "/missing/x"]], [["/q", "/d"]],
        ]:
            with self.subTest(pairs=pairs), self.assertRaises(Refused):
                call("relocate", document=doc, moves=pairs)

    def test_array_object_projection(self):
        doc = {"b": {"*": [{"x": None}, {"x": 2}]}, "a/b": {"*": [{}]}}
        args = dict(document=doc, path=[None, "*", None], columns={"v": "/x", "raw": ""})
        result = call("extract", **args)
        self.assertEqual(result["pointers"], ["/a~1b/*/0", "/b/*/0", "/b/*/1"])
        self.assertEqual(result["missing"], {"v": [0]})
        self.assertEqual(result["rows"], [{"raw": {}}, {"v": None, "raw": {"x": None}}, {"v": 2, "raw": {"x": 2}}])
        with self.assertRaises(Refused):
            call("extract", strict=True, **args)
        self.assertEqual(call("extract", document={"items": []}, path=["items", None], columns={"v": ""})["rows"], [])
        with self.assertRaises(Refused):
            call("extract", document={}, path=[1], columns={"v": ""})

    def test_redaction_scope(self):
        doc = {"rows": [{"a/b": "private"}, {"a/b": {"nested": "private"}}], "ok": 3}
        r = call("redact", document=doc, paths=[["rows", None, "a/b"]], replacement="*")
        self.assertNotIn(b"private", canonical(r))
        self.assertEqual(r["document"], {"rows": [{"a/b": "*"}, {"a/b": "*"}], "ok": 3})
        for paths in [
            [["rows", None, "typo"]], [["rows"], ["rows", "0"]], [["rows", None], ["rows", "0"]],
            [["rows", "01"]], [["ok", None]], [[], ["ok"]],
        ]:
            with self.subTest(paths=paths), self.assertRaises(Refused):
                call("redact", document=doc, paths=paths)
        with self.assertRaises(Refused):
            call("redact", document={"x": []}, paths=[["x", None]])
