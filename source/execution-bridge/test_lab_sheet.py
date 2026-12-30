"""Offline formula interpreter checks using closed-form and fresh-run oracles."""
import math
import random
import unittest

from pocket_executor import Executor, canonical
from lab_core import Refused, TOOLS


def run(route, **kwargs):
    op = TOOLS["sheet."+route]
    return op.execute(op.validate(kwargs), None)


def subset(test, actual, expected):
    if type(expected) is dict:
        for k, v in expected.items():
            subset(test, actual[k], v)
    elif type(expected) is list:
        test.assertEqual(len(actual), len(expected))
        for a, b in zip(actual, expected):
            subset(test, a, b)
    elif type(expected) in (float, int):
        test.assertIn(type(actual), (float, int))
        test.assertAlmostEqual(actual, expected)
    else:
        test.assertIs(type(actual), type(expected))
        test.assertEqual(actual, expected)


class SheetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Executor()
        import lab_sheet
        cls.sheet = lab_sheet

    def test_route_contracts(self):
        for name, op in TOOLS.items():
            if not name.startswith("sheet."):
                continue
            with self.subTest(name=name):
                result = run(name[6:], **op.example)
                subset(self, result, op.expected)
                self.assertEqual(canonical(result), canonical(run(name[6:], **op.example)))
                with self.assertRaises(Refused):
                    op.validate(dict(op.example, unexpected=True))

    def test_expressions(self):
        cells = {
            "a1": "=2+3*4", "a2": "=(2+3)*4", "a3": "=-2^2", "a4": "=2^3^2", "a5": "=2^-2",
            "A6": "=12.5%*200", "A7": "=1E-3+.5", "A8": "=1+-2", "A9": "=$a$1*$A2+A$3",
            "B1": '=IF(AND(1<=2,TRUE,NOT(FALSE())), "a""b" & A1, 0)',
            "B2": '=OR(FALSE,1<>1,"a"="A")', "B3": "'=not a formula", "B4": "=(-7)%", "B5": "=TRUE()+2",
            "C1": '=UPPER(TRIM("    Tiny   fox "))', "C2": '=LOWER("HELLO")', "C3": "=LEN(C1)",
            "C4": '=CONCAT(C2," ",A1,TRUE,AB1)', "C5": "=ABS(-2)+INT(-1.8)+MOD(-5,3)+POWER(2,3)+SQRT(9)",
        }
        result = run("calculate", cells=cells)
        self.assertEqual(result["errors"], {})
        subset(self, result["values"], {
            "A1": 14, "A2": 20, "A3": 4, "A4": 64, "A5": .25, "A6": 25, "A7": .501, "A8": -1, "A9": 284,
            "B1": 'a"b14', "B2": True, "B3": "=not a formula", "B4": -.07, "B5": 3, "C1": "TINY FOX",
            "C2": "hello", "C3": 8, "C4": "hello 14TRUE", "C5": 12,
        })
        self.assertEqual(result["blank_reads"], ["AB1"])

    def test_decimal_rounding(self):
        formulas = ["ROUND(2.675,2)", "ROUND(-1.005,2)", "ROUNDDOWN(-2.69,1)", "ROUNDUP(-2.61,1)",
                    "ROUND(-25,-1)", "ROUND(0,12)", "ROUNDUP(9.001,0)"]
        values = run("calculate", cells={f"A{i+1}": "="+f for i, f in enumerate(formulas)})["values"]
        self.assertEqual(list(values.values()), [2.68, -1.01, -2.6, -2.7, -30, 0, 10])

    def test_aggregates(self):
        cells = {"A1": 1, "A2": True, "A3": 4, "A4": "5", "A5": None, "A6": "", "A7": 10,
                 "B1": "=SUM(A1:A7,2)", "B2": "=COUNT(A7:A1)", "B3": "=COUNTA(A1:A7)",
                 "B4": "=COUNTBLANK(A1:A8)", "B5": "=MIN(A1:A7)", "B6": "=MAX(A1:A7)",
                 "B7": "=AVERAGE(A1:A7)", "B8": "=MEDIAN(A1:A7)", "B9": "=PRODUCT(A1:A7)",
                 "B10": "=SUMPRODUCT(A1:A7,A1:A7)", "B11": "=SUM(1E12,.0001,-1E12)"}
        got = run("calculate", cells=cells)
        self.assertEqual(got["errors"], {})
        # Empty text is present for COUNTA and also blank for COUNTBLANK.
        self.assertEqual([got["values"][f"B{i}"] for i in range(1, 12)],
                         [17, 3, 6, 3, 1, 10, 5, 4, 40, 117, .0001])

    def test_conditional_totals(self):
        cells = {"A1": "Open", "A2": "OPEN", "A3": "Closed", "A4": "Open", "A5": "*",
                 "B1": 2, "B2": 4, "B3": 8, "B4": 10, "B5": 12,
                 "C1": '=SUMIF(A1:A5,"open",B1:B5)', "C2": '=AVERAGEIF(B1:B5,">=8")',
                 "C3": '=COUNTIF(A1:A5,"*")', "C4": '=SUMIFS(B1:B5,A1:A5,"Open",B1:B5,">"&B1)',
                 "C5": '=COUNTIFS(A1:A5,"<>Closed",B1:B5,"<=10")',
                 "C6": '=AVERAGEIFS(B1:B5,A1:A5,"open",B1:B5,">2")',
                 "C7": '=COUNTIF(A1:A6,"")', "C8": '=COUNTIF(B1:B5,"<0")'}
        got = run("calculate", cells=cells)
        self.assertEqual(got["errors"], {})
        self.assertEqual([got["values"][f"C{i}"] for i in range(1, 9)], [16, 10, 1, 14, 3, 7, 1, 0])

    def test_lookup_and_lazy_fallback(self):
        cells = {"A1": "North", "A2": "South", "B1": 30, "B2": 40,
                 "C1": '=XLOOKUP("north",A1:A2,B1:B2,1/0)', "C2": '=XLOOKUP("west",A1:A2,B1:B2,"none")',
                 "C3": "=INDEX(A1:B2,2,2)", "C4": "=INDEX(A1:A2,1)", "C5": "=INDEX(A1:B2,0,2)",
                 "C6": '=XLOOKUP("east",A1:A2,B1:B2)', "C7": "=INDEX(C7:D7,1,2)", "D7": 8}
        result = run("calculate", cells=cells)
        subset(self, result["values"], {"C1": 30, "C2": "none", "C3": 40, "C4": "North", "C7": 8})
        self.assertEqual({k: e["code"] for k, e in result["errors"].items()}, {"C5": "#REF!", "C6": "#N/A"})

    def test_finance(self):
        model = {"A1": "=PMT(5%/12,360,300000)", "A2": "=PMT(5%/12,360,300000,0,1)",
                 "A3": "=PMT(0,12,120,24)", "A4": "=NPV(10%,110,121,133.1)-260",
                 "A5": "=PMT(1E-14,12,120)", "A6": "=NPV(0,10,20,-30)"}
        got = run("calculate", cells=model)["values"]
        # Independent monthly recurrence leaves a zero balance in both modes.
        for key, due in (("A1", False), ("A2", True)):
            remaining = 300000
            for _ in range(360):
                if due:
                    remaining += got[key]
                remaining *= 1+.05/12
                if not due:
                    remaining += got[key]
            self.assertAlmostEqual(remaining, 0, delta=1e-6)
        self.assertAlmostEqual(got["A1"], -1610.4648690364)
        self.assertAlmostEqual(got["A3"], -12)
        self.assertAlmostEqual(got["A4"], 40)
        self.assertAlmostEqual(got["A5"], -10)
        self.assertEqual(got["A6"], 0)

    def test_cell_errors(self):
        cells = {"A1": "=1/0", "B1": "=A1+1", "B2": "=IFERROR(B1,7)", "C1": "=IF(FALSE,1/0,4)",
                 "D1": "=SQRT(-1)", "D2": "=10^1000", "D3": '=1+"3"', "D4": "=0^-1",
                 "D5": "=ROUND(1,13)", "D6": "=IFERROR(10^1000,12)", "D7": "=AVERAGE(Y1:Y2)",
                 "D8": "=NPV(-1,1)", "D9": "=PMT(.1,0,1)", "D10": "=X1+7", "D11": "=IF(FALSE,XX1)"}
        got = run("calculate", cells=cells)
        self.assertEqual(got["errors"]["B1"], {"code": "#DIV/0!", "origin": "A1"})
        self.assertEqual([got["errors"][f"D{i}"]["code"] for i in (1, 2, 3, 4, 5, 7, 8, 9)],
                         ["#NUM!", "#NUM!", "#VALUE!", "#DIV/0!", "#NUM!", "#DIV/0!", "#NUM!", "#NUM!"])
        subset(self, got["values"], {"B2": 7, "C1": 4, "D1": None, "D6": 12, "D10": 7, "D11": False})
        self.assertEqual(got["blank_reads"], ["X1", "Y1", "Y2"])

    def test_cycle_components_and_selected_branch(self):
        cells = {"A1": 0, "B1": "=IF(A1,C1,7)", "C1": "=B1", "D1": "=C1+1",
                 "E1": "=IFERROR(E1,10)", "F1": "=SUM(A1:A3)", "F2": "=F1+1", "F3": "=IFERROR(D1,99)"}
        graph = run("dependencies", cells=cells, focus="D1")
        self.assertEqual(graph["cycles"], [["B1", "C1"], ["E1"]])
        self.assertEqual(graph["blocked"], ["D1", "F3"])
        self.assertEqual(graph["missing"], ["A2", "A3"])
        self.assertEqual(graph["order"], ["F1", "F2"])
        self.assertEqual(graph["upstream"], ["A1", "B1", "C1"])
        base = run("calculate", cells=cells)
        self.assertEqual(base["errors"], {"E1": {"code": "#CYCLE!", "origin": "E1"}})
        self.assertEqual(base["values"]["D1"], 8)
        updated = run("recalculate", cells=cells, changes={"A1": 1})
        self.assertEqual(updated["errors"]["F3"], {"code": "#CYCLE!", "origin": "B1"})
        self.assertEqual(updated["values"]["F2"], 2)

    def test_long_reference_chain(self):
        cells = {f"A{i}": f"=A{i+1}+1" for i in range(1, 512)}
        cells["A512"] = 1
        result = run("calculate", cells=cells)
        self.assertEqual(result["values"]["A1"], 512)
        self.assertEqual(result["calculated"][0], "A511")
        self.assertEqual(result["calculated"][-1], "A1")


    def test_edit_recomputation_against_fresh_run(self):
        rng = random.Random(2809)
        for _ in range(36):
            cells = {"A1": 2, "A2": 3, "A3": 4, "D1": "=IF(A1,B10,C10)", "D2": "=E1+1"}
            for column in "BC":
                for i in range(1, 11):
                    a = f"A{rng.randint(1, 3)}"
                    b = f"{column}{rng.randint(1, i-1)}" if i > 1 else "A1"
                    cells[f"{column}{i}"] = f"={a}{rng.choice('+-*/')}{b}"
            changes = {rng.choice(["A1", "A2", "B7", "C3", "E1"]): rng.choice([7, 0, None, "=A3*2", "=B9"])}
            result = run("recalculate", cells=cells, changes=changes)
            full = run("calculate", cells={**cells, **changes})
            self.assertEqual(result["values"], full["values"])
            self.assertEqual(result["errors"], full["errors"])
            self.assertFalse(set(result["recomputed"]) & set(result["reused"]))
            self.assertEqual(set(result["recomputed"]) | set(result["reused"]), set(full["calculated"]))

    def test_copy_relative_absolute_mixed_ranges(self):
        formula = '=IF(A2>0, SUM($A2:B$8)*$D$1, "A2=""none""")'
        r = run("fill", formula=formula, origin="B2", destination="B2:C4")
        self.assertEqual(r["count"], 6)
        self.assertEqual(r["cells"]["B2"], formula)
        self.assertEqual(r["cells"]["C4"], '=IF(B4>0, SUM($A4:C$8)*$D$1, "A2=""none""")')
        r = run("fill", formula="=Y1+$z$2", origin="Z1", destination="AA2:AB2")
        self.assertEqual(r["cells"], {"AA2": "=Z2+$Z$2", "AB2": "=AA2+$Z$2"})
        values = run("calculate", cells={**r["cells"], "Z2": 10})["values"]
        self.assertEqual(values["AB2"], 30)

    def test_independent_scenarios(self):
        cells = {"A1": 10, "A2": 5, "A3": 2, "B1": "=A1*A2", "B2": "=B1/A3", "B3": '=IF(B2>25,"yes","no")'}
        cases = [{"A2": 6}, {"A1": 11}, {"A3": 0}]
        data = run("scenarios", cells=cells, outputs=["B1", "B2", "B3"], scenarios=cases)
        self.assertEqual(data["baseline"]["values"], {"B1": 50, "B2": 25, "B3": "no"})
        self.assertEqual(data["cases"][0]["deltas"], {"B1": 10, "B2": 5})
        self.assertEqual(data["cases"][1]["values"]["B2"], 27.5)
        self.assertEqual(data["cases"][2]["errors"]["B3"]["origin"], "B2")
        self.assertEqual(data["cases"][2]["recalculated"], 2)
        for patch, case in zip(cases, data["cases"]):
            fresh = run("calculate", cells={**cells, **patch})
            self.assertEqual(case["values"], {k: fresh["values"][k] for k in case["values"]})

    def test_sensitivities(self):
        model = {"A1": 20, "A2": 3, "A3": 2, "B1": "=(A1-A2)*A3"}
        r = run("sensitivity", cells=model, output="B1", steps={"A1": .5, "A2": 1, "A3": .25})
        self.assertEqual(r["baseline"], 34)
        self.assertEqual([row["slope"] for row in r["effects"].values()], [2, -2, 17])
        self.assertAlmostEqual(r["effects"]["A1"]["elasticity"], 40/34)
        result = run("sensitivity", cells={**model, "A3": 0}, output="B1", steps={"A3": 1})
        self.assertIsNone(result["effects"]["A3"]["elasticity"])

    def test_goal_seek_success_and_no_solution_claim(self):
        def solve(formula, target, lower=0, upper=10, **options):
            return run("goal_seek", cells={"A1": 1, "B1": formula}, variable="A1", output="B1",
                       target=target, lower=lower, upper=upper, **options)

        r = solve("=A1^2", 2, tolerance=1e-11)
        self.assertTrue(r["converged"])
        self.assertAlmostEqual(r["input"], math.sqrt(2), places=10)
        self.assertLessEqual(abs(r["residual"]), 1e-11)
        self.assertEqual(solve("=10-2*A1", 0)["input"], 5)
        self.assertEqual(solve("=A1^2", 100)["input"], 10)
        r = solve("=IF(A1<5,0,10)", 5)
        self.assertFalse(r["converged"])
        self.assertIn(r["reason"], ("precision_limit", "iteration_limit"))
        self.assertLessEqual(r["evaluations"], 82)
        r = solve("=A1^2", 1, lower=-3, upper=3)
        self.assertFalse(r["converged"])
        self.assertEqual(r["reason"], "target_not_bracketed")
        with self.assertRaises(Refused):
            solve("=1/A1", 0, lower=-1, upper=1)

    def test_untrusted_or_malformed_formulas(self):
        for literal in [
            "=", "=1+2 trailing", "=1;2", "=1**2", "=A0", "=A01", "=XFE1", "=A1048577",
            "=A1:B2", "=A1:B2+3", "=SUM(A1:)", "=SUM(A1:A513)", "=SUM(A1:XFD1048576)",
            "=SUM(A1,)", "=SUM(", "=IF(1)", "=3(1)", '=IF(FALSE,UNKNOWN("A1"),2)',
            "=Sheet2!A1", "=[book]Sheet1!A1", "=A:A", "=A1.field", "=@A1", "=NAME",
            '=INDIRECT("B1")', '=HYPERLINK("x")', '=WEBSERVICE("x")', '=SUM("unterminated)',
            "=SUMIF(A1:A3,2,B1:B2)", "=SUMIFS(A1:A2,B1:B2)", "=COUNTIFS(A1:A2,2,B1:B2)",
            "=XLOOKUP(2,A1:B2,C1:D2)", "=IF(TRUE,A1:B1,0)", "=1e999", "=1e-800", "=1000000000001",
            "="+"("*41+"1"+")"*41, "="+"-"*42+"3", "="+"+".join(["1"]*41), "="+"1+"*128+"1",
            '="'+"x"*1024+'"', "=SUM("+",".join(["A1:A512"]*9)+")",
        ]:
            with self.subTest(formula=literal), self.assertRaises(Refused):
                run("calculate", cells={"C1": literal})
        # Text remains inert, including a leading equals sign when explicitly escaped.
        self.assertEqual(run("calculate", cells={"A1": "'=OTHER(A1)"})["values"]["A1"], "=OTHER(A1)")

    def test_invalid_inputs(self):
        model = {"A1": 2, "B1": "=A1*2", "C1": 5}
        for cells in ({}, {"a1": 2, "$A$1": 3}, {"A": 4}, {"1": 5}, {"A1": []},
                      {"A1": {}}, {"A1": float("nan")}, {"A1": "x"*2049}):
            with self.assertRaises(Refused):
                run("calculate", cells=cells)
        for name, options in [
            ("dependencies", dict(focus="Z1")), ("recalculate", dict(changes={})),
            ("scenarios", dict(outputs=["B1"], scenarios=[{"A1": "=3"}])),
            ("scenarios", dict(outputs=["B1"], scenarios=[{"A1": True}])),
            ("scenarios", dict(outputs=["B1"], scenarios=[{"B1": 3}])),
            ("scenarios", dict(outputs=["B1"], scenarios=[{"C1": 3}])),
            ("scenarios", dict(outputs=["B1", "b1"], scenarios=[{"A1": 4}])),
            ("sensitivity", dict(output="B1", steps={"A1": 1e-30})),
            ("sensitivity", dict(output="B1", steps={"A1": -1})),
            ("goal_seek", dict(variable="A1", output="B1", target=1, lower=3, upper=2)),
            ("goal_seek", dict(variable="A1", output="B1", target=1, lower=1, upper=2, tolerance=0)),
        ]:
            with self.subTest(route=name), self.assertRaises(Refused):
                run(name, cells=model, **options)
        for formula, origin, dest in (("=A1", "B2", "A1"), ("=XFD1", "B1", "C1"),
                                      ("=SUM(A1:A512)", "B1", "B1:B9"), ("=A1", "C3", "C1:XFD20")):
            with self.assertRaises(Refused):
                run("fill", formula=formula, origin=origin, destination=dest)
