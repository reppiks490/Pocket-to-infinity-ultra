"""Round trips, analytical reference checks and refusal cases for table tools."""
import base64
import random
import statistics
import unittest

from lab_core import TOOLS, Refused, canonical
from pocket_executor import Executor
from workflow import run_workflow


def offline(*args):
    raise AssertionError("No network access")


def run(name, **args):
    op = TOOLS["table."+name]
    return op.execute(op.validate(args), offline)


def step(ident, route, **args):
    return dict(id=ident, route=route, arguments=args)


def ref(ident, path):
    return {"$ref": ident, "path": "/"+path}


def frame(ident):
    return dict(headers=ref(ident, "headers"), rows=ref(ident, "rows"))


class TableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executor = Executor(http=offline)

    def test_contracts(self):
        for name in ("normalize", "query", "summarize", "pivot", "unpivot", "join", "reconcile",
                     "quality", "deduplicate"):
            with self.subTest(name=name):
                op = TOOLS["table."+name]
                self.assertEqual(self.executor.routes[op.name].kind, "local_compute")
                result = run(name, **op.example)
                self.assertEqual({k: result[k] for k in op.expected}, op.expected)
                self.assertEqual(result["row_count"], len(result["rows"]))
                self.assertEqual(canonical(result), canonical(run(name, **op.example)))
                with self.assertRaises(Refused):
                    run(name, **op.example, expression="Qty*5")

    def workflow(self, steps):
        result = run_workflow(self.executor, steps, "execute")
        receipts = {r["id"]: r["receipt"] for r in result.get("steps", [])}
        self.assertEqual(result["status"], "WORKFLOW_EXECUTED", {i: r["status"] for i, r in receipts.items()})
        return {i: r["result"] for i, r in receipts.items()}

    def test_read_transform_write_and_plot(self):
        for before, after in (("xlsx", "ods"), ("ods", "xlsx")):
            result = self.workflow([
                step("write", f"doc.{before}_create", headers=["Site", "Day", "Units"],
                     rows=[["001", "Mon", "4"], ["002", "Tue", "3"], ["001", "Mon", "2"]]),
                step("read", f"doc.{before}_read", data=ref("write", "file/base64")),
                step("types", "table.normalize", **frame("read"), types={"Units": "integer"}),
                step("pivot", "table.pivot", **frame("types"), column="Day", value="Units",
                     index=["Site"], fill_zero=True),
                step("heat", "plot.heatmap", rows=ref("pivot", "labels"), columns=ref("pivot", "categories"),
                     values=ref("pivot", "values")),
                step("output", f"doc.{after}_create", **frame("pivot")),
                step("readback", f"doc.{after}_read", data=ref("output", "file/base64"))])
            self.assertEqual(result["readback"]["headers"], ["Site", "Mon", "Tue"])
            self.assertEqual(result["readback"]["rows"], [["001", 6, 0], ["002", 0, 3]])
            self.assertEqual(result["heat"]["cells"], 4)
            self.assertIn(b"<svg", base64.b64decode(result["heat"]["file"]["base64"]))

    def test_csv_records_literal_roundtrip(self):
        result = self.workflow([
            step("csv", "data.csv_parse", text="ID,Item,Qty\n001,=1+2,010\n002,'a,4\n003,B,1\n"),
            step("typed", "table.normalize", headers=ref("csv", "columns"), rows=ref("csv", "rows"),
                 types={"Qty": "integer"}),
            step("selected", "table.query", **frame("typed"), where=[["Qty", "gt", 2]], order=[["Qty", "asc"]]),
            step("write", "doc.xlsx_create", **frame("selected")),
            step("again", "doc.xlsx_read", data=ref("write", "file/base64"), formulas=True)])
        self.assertEqual(result["again"]["rows"], [["002", "'a", 4], ["001", "=1+2", 10]])
        self.assertEqual(result["again"]["formula_count"], 0)
        self.assertEqual(result["again"]["cells"]["B3"], "'=1+2")

    def test_normalization_and_calendar_boundaries(self):
        values = ["07", "3.5e1", "2024-02-29", "3/4/2025", "3/4/2025", 61, 0, "TRUE", "60%", "  ", "003"]
        names = ["id", "number", "date", "dmy", "mdy", "excel_date", "excel_1904", "boolean", "percent",
                 "text", "integer"]
        got = run("normalize", headers=names, rows=[values], trim=True, blanks=True,
                  types={k: k for k in names[1:]})
        self.assertEqual(got["rows"][0], ["07", 35, "2024-02-29", "2025-04-03", "2025-03-04", "1900-03-01",
                                           "1904-01-01", True, 0.6, None, 3])
        self.assertIs(got["rows"][0][7], True)
        args = dict(headers=["day"], rows=[[1], [59], [60], [61], [2958465]], types={"day": "excel_date"})
        got = run("normalize", **args, invalid="null")
        self.assertEqual(got["rows"], [["1900-01-01"], ["1900-02-28"], [None], ["1900-03-01"], ["9999-12-31"]])
        self.assertEqual(got["invalid_cells"], [[3, 1]])
        self.assertEqual(run("normalize", **args, invalid="keep")["rows"][2], [60])
        with self.assertRaises(Refused):
            run("normalize", **args)

    def test_normalization_refuses_invalid_values(self):
        for kind, value in (("integer", "1.5"), ("date", "2023-02-29"), ("date", "20240229"),
                            ("number", True), ("number", "NaN"), ("number", "1e999"), ("number", "1e-999"),
                            ("number", "1,500"), ("boolean", 2), ("mdy", "13/3/2025"), ("excel_date", 0)):
            with self.subTest(kind=kind, value=value), self.assertRaises(Refused):
                run("normalize", headers=["X"], rows=[[value]], types={"X": kind})

    def test_stable_sort_projection_and_filter(self):
        args = dict(headers=["ID", "group", "qty"],
                    rows=[["01", "Á", 2], ["02", "B", None], ["03", "B", 1], ["04", "B", 1],
                          ["05", "B", 8], ["06", None, 1], ["07", "A", 0]])
        result = run("query", **args, order=[["group", "asc"], ["qty", "desc"]], select=["ID"],
                     where=[["ID", "starts_with", "0"], ["group", "not_in", ["A"]]])
        self.assertEqual(result["rows"], [["05"], ["03"], ["04"], ["02"], ["01"], ["06"]])
        self.assertEqual(result["source_rows"], [5, 3, 4, 2, 1, 6])
        subset = run("query", **args, where=[["qty", "gte", 1], ["group", "not_null"]], limit=2)
        self.assertTrue(subset["truncated"])
        self.assertEqual(subset["matched_count"], 4)
        self.assertEqual(subset["source_rows"], [1, 3])
        mixed = dict(headers=["x"], rows=[[True], [1], [1.0], ["1"], [None]])
        self.assertEqual(run("query", **mixed, where=[["x", "eq", 1]])["source_rows"], [2, 3])
        self.assertEqual(run("query", **mixed, where=[["x", "is_null"]])["source_rows"], [5])
        with self.assertRaises(Refused):
            run("query", **mixed, order=[["x", "desc"]])

    def test_reshape_preserves_types_and_nulls(self):
        original = dict(headers=["Site", "ID", "A", "B", "C"],
                        rows=[["City", "07", 2, True, None], ["Bay", "07", "001", False, "=2"]])
        args = dict(index=["Site", "ID"], variable="Q", value="V")
        long = run("unpivot", **original, **args)
        self.assertEqual(long["row_count"], 6)
        self.assertEqual(run("unpivot", **original, **args, drop_null=True)["row_count"], 5)
        reverse = dict(headers=long["headers"], rows=long["rows"], index=args["index"], column="Q",
                       value="V", aggregate="unique")
        wide = run("pivot", **reverse)
        self.assertEqual(wide["headers"], original["headers"])
        self.assertEqual(canonical(wide["rows"]), canonical(original["rows"]))
        with self.assertRaises(Refused):
            run("pivot", **{**reverse, "rows": long["rows"]*2})

    def test_aggregates_against_independent_reference(self):
        rng = random.Random(1024)
        rows = [[rng.choice("abc"), rng.choice("XYZ"), rng.choice([None, rng.randrange(-9, 12)])]
                for _ in range(160)]
        args = dict(headers=["a", "b", "c"], rows=rows)
        for op, fn in [("sum", sum), ("mean", statistics.mean), ("median", statistics.median),
                       ("min", min), ("max", max), ("count", len), ("distinct", lambda a: len(set(a)))]:
            got = run("pivot", **args, index=["a"], column="b", value="c", aggregate=op)
            for i, a in enumerate(got["labels"]):
                for j, b in enumerate(got["categories"]):
                    observations = [v for x, y, v in rows if a == x and b == y and v is not None]
                    self.assertAlmostEqual(got["values"][i][j], fn(observations))
            got = run("summarize", **args, group=["a"], measures=[["c", op, "metric"]])
            for label, value in zip(got["labels"], got["values"]):
                self.assertAlmostEqual(value, fn([v for x, _, v in rows if x == label and v is not None]))
        overall = run("summarize", headers=["amount"], rows=[[0.1], [0.2], [None]], group=[],
                      measures=[["amount", "sum", "total"], ["amount", "size", "rows"],
                                ["amount", "count", "present"]])
        self.assertEqual(overall["rows"], [[0.3, 3, 2]])

    def test_join_against_nested_loops(self):
        rng = random.Random(181)
        for _ in range(12):
            left = [[rng.choice([None, "a", "b", ""]), rng.randrange(4), i] for i in range(15)]
            right = [[rng.choice([None, "a", "b", ""]), rng.randrange(4), i] for i in range(20)]
            args = dict(headers=["key", "region", "n"], rows=left, right_headers=["a", "b", "n"],
                        right_rows=right, keys=["key", "region"], right_keys=["a", "b"], cardinality="many_to_many")
            matches = [(i, j) for i, l in enumerate(left) for j, r in enumerate(right) if l[0] and l[:2] == r[:2]]
            lmiss = [(i, None) for i in range(len(left)) if not any(m[0] == i for m in matches)]
            rmiss = [(None, j) for j in range(len(right)) if not any(m[1] == j for m in matches)]
            for mode, extra in [("inner", []), ("left", lmiss), ("right", rmiss), ("full", lmiss+rmiss)]:
                result = run("join", **args, how=mode)
                self.assertEqual(result["headers"], ["key", "region", "n", "right.n"])
                self.assertCountEqual(result["source_pairs"],
                                      [[i+1 if i is not None else None, j+1 if j is not None else None]
                                       for i, j in matches+extra])
                for (l, r), row in zip(result["source_pairs"], result["rows"]):
                    self.assertEqual(row[:3], left[l-1] if l else right[r-1][:2]+[None])
                    self.assertEqual(row[3], right[r-1][2] if r else None)

    def test_join_cardinality_and_expansion(self):
        args = dict(headers=["id"], rows=[[1], [True], ["1"], [None]], keys=["id"],
                    right_headers=["id", "cost"], right_rows=[[1.0, 2], [True, 4], [None, 5]])
        result = run("join", **args)
        self.assertEqual(result["source_pairs"], [[1, 1], [2, 2], [3, None], [4, None]])
        args["right_rows"].append([1, 2])
        with self.assertRaises(Refused):
            run("join", **args)
        self.assertEqual(run("join", **args, cardinality="one_to_many")["matched_pairs"], 3)
        args.update(rows=[[1]]*25, right_rows=[[1, 3]]*22)
        with self.assertRaises(Refused):
            run("join", **args, cardinality="many_to_many")
        args.update(rows=[[1]]*5, right_rows=[[1, "z"*8000]])
        with self.assertRaises(Refused):
            run("join", **args)

    def test_reconcile_numeric_tolerance_and_composite_keys(self):
        args = dict(headers=["ID", "year", "amount", "flag"], keys=["ID", "year"],
                    rows=[["A", 1, 0.1, True], ["A", 2, 12, False], ["B", 2, None, True]],
                    right_headers=["flag", "year", "ID", "amount"],
                    right_rows=[[1, 2, "A", 10.25], [True, 1, "A", 0.11], [True, 2, "B", 0]])
        result = run("reconcile", **args, tolerance=0.01)
        self.assertEqual(result["rows"], [["A", 2, "changed", "amount", 12, 10.25, -1.75],
                                         ["A", 2, "changed", "flag", False, 1, None],
                                         ["B", 2, "changed", "amount", None, 0, None]])
        self.assertEqual(result["changed"], 2)
        self.assertEqual(result["unchanged"], 1)
        self.assertEqual(run("reconcile", **args, compare=["amount"])["row_count"], 3)
        for invalid in ({"keys": ["ID"]}, {"tolerance": -1}, {"compare": ["ID"]},
                        {"rows": [["A", None, 0, True]]}):
            with self.assertRaises(Refused):
                run("reconcile", **{**args, **invalid})

    def test_deduplication_does_not_silently_choose(self):
        args = dict(headers=["ID", "name", "n"], rows=[[1, "a", 1], [2, "b", 2], [1, "a", True]], keys=["ID"])
        for keep in ("error", "merge"):
            with self.assertRaises(Refused):
                run("deduplicate", **args, keep=keep)
        self.assertIs(run("deduplicate", **args, keep="last")["rows"][0][2], True)
        result = run("deduplicate", **args, keep="first")
        self.assertIs(type(result["rows"][0][2]), int)
        self.assertEqual(result["conflicts"], [{"rows": [1, 3], "columns": ["n"]}])
        args["rows"][-1] = [1, "a", 1]
        self.assertEqual(run("deduplicate", **args)["removed"], 1)
        args["rows"] = [[1, "East", None], [1, None, 4], [1, None, None]]
        self.assertEqual(run("deduplicate", **args, keep="merge")["rows"], [[1, "East", 4]])
        args["rows"].append([None, "missing", None])
        with self.assertRaises(Refused):
            run("deduplicate", **args, keep="first")

    def test_quality_flags_and_clean_partition(self):
        args = dict(headers=["id", "qty", "zone", "day"], keys=["id"],
                    rows=[["A", True, 1, "2025-02-29"], ["A", -1, True, "2025-02-28"], [" ", 3, True, None],
                          ["B", 0, True, "2024-02-29"], ["C", None, True, "2025-04-30"]],
                    rules={"qty": {"required": True, "type": "integer", "min": 0, "max": 3},
                           "zone": {"allowed": [True]}, "day": {"type": "date"}})
        result = run("quality", **args)
        self.assertEqual(result["clean_rows"], [args["rows"][3]])
        self.assertEqual(result["clean_headers"], args["headers"])
        self.assertEqual([r[-2] for r in result["rows"]], [1, 2, 3, 5])
        self.assertEqual(result["issue_counts"], dict(duplicate_key=2, missing_key=1,
                         required=1, type=1, range=1, allowed=1, date=1))
        for rule in ({"type": "regex"}, {"min": 2, "max": 1}, {"allowed": [None]},
                     {"type": "boolean", "min": 1}, {"required": 1}):
            with self.assertRaises(Refused):
                run("quality", **{**args, "rules": {"qty": rule}})

    def test_invalid_shapes_and_unsupported_operations(self):
        for headers, rows in [(["x", "x"], [[1, 2]]), ([" "], [[1]]), (["x"], [{"y": 1}]),
                              (["x"], [[1], {"x": 2}]), (["x"], [["\0"]]), (["x"], [[[]]]),
                              (["x"], [[1, 2]]), (["x"], [[10**12+1]])]:
            with self.assertRaises(Refused):
                run("normalize", headers=headers, rows=rows)
        args = dict(headers=["x", "y", "z"], rows=[[1, "1", "4"], [2, 1, "3"]])
        for name, opts in [("query", {"where": [["x", "python", "true"]]}),
                           ("query", {"where": [["x", "in", ["A", {}]]]}),
                           ("query", {"order": [["x", "up"]]}),
                           ("query", {"select": ["x", "x"]}),
                           ("summarize", {"group": ["y"], "measures": [["z", "sum", "total"]]}),
                           ("pivot", {"index": ["z"], "column": "y", "value": "x"}),
                           ("unpivot", {"index": ["x"], "value": "x"}),
                           ("normalize", {"types": {"ghost": "text"}})]:
            with self.subTest(name=name, opts=opts), self.assertRaises(Refused):
                run(name, **args, **opts)


if __name__ == "__main__":
    unittest.main()
