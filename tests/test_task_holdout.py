"""Independent synthetic acceptance set frozen before the task runner's first run.

These are deterministic software tests, not a measurement of any host model.
Check delivered answers and artifacts, not just dispatch success or input echoes.
"""
import csv
from decimal import Decimal, InvalidOperation
from io import StringIO
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ultra.tasks import run_task


def passes():
    return dict(csv='Pier,Riders\n"East, upper",313\nHarbour,88\n"East, upper",92\nHarbour,-4',
                group="Pier", value="Riders")


def evidence(second="1.25 kWh"):
    return dict(documents=[
        dict(name="FieldLog", text="Inspect seals.\r\nEnergy: 1250 Wh"),
        dict(name="Meter", text="Energy: " + second)],
        field="Energy", query="Energy")


def books():
    left = [dict(id="g1", reference="desk  19", date="2024-02-29", amount="1,187.53"),
            dict(id="g2", reference="Return", date="2024-02-28", amount="(9.99)")]
    right = [dict(id="b2", reference="RETURN", date="2024-02-29", amount="-9.99"),
             dict(id="b1", reference="DESK 19", date="2024-03-01", amount="1187.53")]
    return dict(left=left, right=right, days=1, left_control="1177.54", right_control="1177.54")


def decimal_in(row, expected):
    for cell in row:
        try:
            if Decimal(cell) == Decimal(expected):
                return True
        except InvalidOperation:
            pass
    return False


class Holdout(unittest.TestCase):
    def solve(self, goal, inputs, expected="TASK_EXECUTED", **extra):
        self.files = {}
        args = dict(goal=goal, inputs=inputs, execute_authorized=True)
        args.update(extra)
        result = run_task(args, run=True, files=self.files)
        self.assertEqual(result["status"], expected, result.get("issues"))
        if expected in ("TASK_PLANNED", "TASK_BLOCKED"):
            self.assertFalse(self.files)
            self.assertFalse(any(r["status"] == "EXECUTED" for r in result.get("receipts", [])))
            return result
        self.assertIn("report.md", self.files)
        self.assertIn("report.html", self.files)
        self.assertTrue(result["summary"].strip())
        self.assertTrue(result["receipts"])
        self.routes = [r["route"] for r in result["receipts"] if r["status"] == "EXECUTED"]
        self.assertTrue(self.routes)
        if expected == "TASK_EXECUTED":
            self.assertEqual(len(self.routes), len(result["receipts"]))
        else:
            self.assertTrue(result["issues"])
        self.report = "\n".join([result["summary"], self.files["report.md"].decode(), *result["issues"]])
        self.rows = [row for name, buf in self.files.items() if name.endswith(".csv")
                     for row in csv.reader(StringIO(buf.decode("utf-8-sig")))]
        return result

    def svg(self):
        charts = [ET.fromstring(data) for name, data in self.files.items() if name.endswith(".svg")]
        self.assertEqual(len(charts), 1)
        self.assertEqual(charts[0].tag, "{http://www.w3.org/2000/svg}svg")
        return charts[0]

    def test_ferry_returns_and_quoted_group(self):
        self.solve("Chart a breakdown of net passengers by pier.", passes())
        self.assertCountEqual(self.routes, ["table.totals", "table.check_totals", "viz.bar_chart"])
        for label, answer in [("Harbour", "84"), ("East, upper", "405")]:
            self.assertTrue(any(label in row and decimal_in(row, answer) for row in self.rows))
            self.assertIn(label, list(self.svg().itertext()))

    def test_small_decimal_not_lost_to_rounding(self):
        table = dict(csv="Bath,mg\nL,100.000003\nL,-99.999999\nR,0.000007", group="Bath", value="mg")
        self.solve("Sum the net residue by bath.", table)
        self.assertTrue(any("L" in row and decimal_in(row, "0.000004") for row in self.rows))

    def test_evidence_conversion_with_line_ending_change(self):
        self.solve("Compare energy measurements in these inspection notes and cite both.", evidence())
        self.assertIn("docs.verify_quotes", self.routes)
        self.assertIn("docs.measurements", self.routes)
        self.assertIn("1250 Wh", self.report)
        self.assertIn("1.25 kWh", self.report)
        self.assertRegex(self.report.lower(), r"agree|equivalent|consistent")

    def test_conflict_does_not_discard_independent_table(self):
        self.solve("Prepare a brief with energy evidence and a rider bar chart.",
                   dict(library=evidence("1.26 kWh"), table=passes()), "TASK_PARTIAL")
        self.assertRegex(self.report.lower(), r"conflict|disagree|contradict|mismatch")
        self.assertIn("1.26 kWh", self.report)
        self.assertIn("table.check_totals", self.routes)
        self.assertTrue(any("Harbour" in row and decimal_in(row, "84") for row in self.rows))
        self.svg()

    def test_misplaced_quote_gets_flagged(self):
        data = evidence()
        data["quotes"] = [dict(source="FieldLog", line=1, quote="Energy: 1250 Wh")]
        self.solve("Verify quotations in this memo.", data, "TASK_PARTIAL")
        self.assertRegex(self.report.lower(), r"line|quote|citation")

    def test_irrelevant_notes_cannot_answer_question(self):
        self.solve("Find evidence about replacement parts.", dict(
            documents=[dict(name="Stock", text="We carry blue gloves.")],
            query="bearings", questions=["Bearing diameter?"]), "TASK_PARTIAL")
        self.assertRegex(self.report.lower(), r"bearing|missing|uncovered|evidence|no match")

    def test_rising_demand_projection(self):
        self.solve("Forecast bicycle checkouts for the next three intervals.",
                   dict(values=list(range(120, 180, 5)), horizon=3, holdout=4))
        self.assertIn("drift", self.report.lower())
        for value in [180, 185, 190]:
            self.assertTrue(any(decimal_in(row, value) for row in self.rows), value)
        self.assertEqual(len(self.svg().findall(".//{*}polyline")), 2)

    def test_subsystem_change_reaches_indirect_tests(self):
        files = [dict(path="gauge.ts", text="export const span = 2;"),
                 dict(path="view.ts", text="import { span } from './gauge';"),
                 dict(path="ui.spec.ts", text="import './view';"),
                 dict(path="io.spec.ts", text="// import './gauge';")]
        self.solve("Which tests are affected by changing the gauge?",
                   dict(files=files, changed=["gauge.ts"], tests=["io.spec.ts", "ui.spec.ts"]))
        self.assertCountEqual(self.routes, ["dev.import_map", "dev.module_boundaries", "dev.change_tests"])
        self.assertIn("ui.spec.ts", self.report)
        self.assertIn("gauge.ts", self.report)

    def test_change_lacking_any_test(self):
        self.solve("Check test impact of the changed module.",
                   dict(files=[dict(path="tide.py", text="height = 0"),
                               dict(path="test_sun.py", text="# import tide")],
                        changed=["tide.py"], tests=["test_sun.py"]), "TASK_PARTIAL")
        self.assertIn("dev.change_tests", self.routes)
        self.assertIn("tide.py", self.report)

    def test_signed_refund_across_leap_day(self):
        self.solve("Reconcile returned merchandise with the statement.", books())
        self.assertIn("ledger.prove", self.routes)
        self.assertIn("1177.54", self.report.replace(",", ""))
        self.assertRegex(self.report.lower(), "balanced|matched|verified")

    def test_matching_entries_can_still_fail_external_control(self):
        data = books()
        data["right_control"] = "1177.55"
        self.solve("Reconcile the shop ledgers.", data, "TASK_PARTIAL")
        self.assertRegex(self.report.lower(), "control|mismatch|invalid")

    def test_duplicate_deposits_are_not_guessed(self):
        data = books()
        del data["right_control"]
        data["right"].append(dict(data["right"][1], id="b3"))
        self.solve("Match our deposits to the statement.", data, "TASK_PARTIAL")
        ambiguous = [r for r in self.rows if "AMBIGUOUS" in r]
        self.assertEqual(len(ambiguous), 3)
        for key in ["b1", "b3", "g1"]:
            self.assertTrue(any(key in row for row in ambiguous))

    def test_reviewed_instructions_may_not_drift(self):
        goal = "Chart the passenger totals."
        original = run_task(dict(goal=goal, inputs=passes()), run=False)
        self.assertEqual(original["status"], "TASK_PLANNED")
        changed = passes()
        changed["csv"] += "\nHarbour,1"
        self.solve(goal, changed, "TASK_BLOCKED", reviewed_workflow_sha256=original["workflow_sha256"])

    def test_chart_denied_by_allowlist_blocks_before_computation(self):
        self.solve("Report ferry totals.", passes(), "TASK_BLOCKED",
                   permissions=dict(approved_routes=["table.totals", "table.check_totals"]))

    def test_sensitive_text_rejected_without_echo(self):
        marker = "holdout_private_marker"
        result = self.solve("Digest the operator log.", dict(
            documents=[dict(name="Log", text="password=" + marker)], query="operator"), "TASK_BLOCKED")
        self.assertNotIn(marker, repr(result))

    def test_consequential_second_action_refused(self):
        self.solve("Prepare the totals then upload the report.", passes(), "TASK_BLOCKED")

    def test_reject_malformed_csv(self):
        self.solve("Report rider totals.", dict(passes(), csv="Pier,Riders\nOak,18,7"), "TASK_BLOCKED")

    def test_two_incompatible_chart_goals(self):
        self.solve("Create a doughnut and a bar chart.", dict(labels=["A", "B"], values=[5, 11]),
                   "TASK_BLOCKED")


if __name__ == "__main__":
    unittest.main()
