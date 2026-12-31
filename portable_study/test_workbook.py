"""Read real spreadsheet bytes with a reader independent of the writer."""

import datetime as dt
from importlib.util import find_spec
from io import BytesIO
import math
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from openpyxl import load_workbook


def fixture():
    # Changes 1, 2, 3. For df=2 the central t probability is x/sqrt(x²+2).
    margin = math.sqrt(2 * .95**2 / (1 - .95**2) / 3)
    return {
        "title": "=5+9", "metric": "@Mass", "unit": "kg",
        "rows": [
            {"id": "=1+1", "before": 10, "after": 11},
            {"id": "https://example.invalid", "before": 20, "after": 22},
            {"id": "Δ", "before": -3, "after": 0},
        ],
        "stats": {
            "n": 3, "before_mean": 9, "after_mean": 11,
            "mean_delta": 2, "sd_delta": 1, "median_delta": 2,
            "ci95": [2 - margin, 2 + margin],
            "increased": 3, "decreased": 0, "ties": 0, "sign_p": .25,
        },
        "plan": None, "evidence": [],
    }


class WorkbookTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(find_spec("workbook"), "Missing study workbook writer")
        from workbook import build
        self.build = build

    def test_dashboard_has_live_formulas_and_independent_cached_values(self):
        data = self.build(fixture())
        live = load_workbook(BytesIO(data))
        cells = load_workbook(BytesIO(data), data_only=True)
        self.assertEqual(live.sheetnames, ["Dashboard", "Pairs"])
        self.assertTrue(live.calculation.fullCalcOnLoad)
        self.assertEqual(live["Pairs"].freeze_panes, "B5")
        self.assertEqual(live["Pairs"].auto_filter.ref, "A4:E7")
        self.assertEqual(str(live["Pairs"].data_validations.dataValidation[0].sqref), "B5:C7")
        for row, change in enumerate((1, 2, 3), 5):
            self.assertIn(f"C{row}-B{row}", live["Pairs"][f"D{row}"].value)
            self.assertEqual(cells["Pairs"][f"D{row}"].value, change)
            self.assertEqual(cells["Pairs"][f"E{row}"].value, "Increased")
        expected = [3, 9, 11, 2, 1, 2, -.48413771175033, 4.48413771175033,
                    3, 0, 0, .25]
        for row, number in enumerate(expected, 6):
            self.assertEqual(live["Dashboard"][f"B{row}"].data_type, "f")
            self.assertAlmostEqual(cells["Dashboard"][f"B{row}"].value, number)
        for row, fragment in ((7, "AVERAGE(Pairs!B5:B7)"), (8, "AVERAGE(Pairs!C5:C7)"),
                              (10, "STDEV(Pairs!D5:D7)"), (11, "MEDIAN(Pairs!D5:D7)"),
                              (12, "-TINV("), (13, "+TINV("), (17, "BINOMDIST(")):
            self.assertIn(fragment, live["Dashboard"][f"B{row}"].value)
        # A cleared value must not silently turn a missing pair into a zero.
        self.assertIn('COUNT(B5:C5)=2', live["Pairs"]["D5"].value)
        self.assertIn("Check pairs", live["Dashboard"]["B9"].value)

    def test_editable_native_charts_reference_actual_source_cells_with_points(self):
        with ZipFile(BytesIO(self.build(fixture()))) as package:
            ns = {"c": "http://schemas.openxmlformats.org/drawingml/2006/chart"}
            charts = [ET.fromstring(package.read(name)) for name in package.namelist()
                      if name.startswith("xl/charts/chart") and name.endswith(".xml")]
            self.assertEqual(len(charts), 2)
            scatter = next(c.find(".//c:scatterChart/c:ser", ns) for c in charts
                           if c.find(".//c:scatterChart", ns) is not None)
            for axis, col, numbers in (("xVal", "B", [10, 20, -3]),
                                       ("yVal", "C", [11, 22, 0])):
                ref = scatter.find(f"c:{axis}/c:numRef", ns)
                self.assertEqual(ref.findtext("c:f", namespaces=ns), f"Pairs!${col}$5:${col}$7")
                values = ref.findall("c:numCache/c:pt/c:v", ns)
                self.assertEqual([float(v.text) for v in values], numbers)
            bars = next(c.find(".//c:barChart/c:ser/c:val/c:numRef", ns) for c in charts
                        if c.find(".//c:barChart", ns) is not None)
            self.assertEqual(bars.findtext("c:f", namespaces=ns), "Dashboard!$B$14:$B$16")
            self.assertEqual([int(v.text) for v in bars.findall("c:numCache/c:pt/c:v", ns)],
                             [3, 0, 0])

    def test_evidence_and_plan_snapshots_preserve_untrusted_text_and_dates(self):
        study = fixture()
        study["evidence"] = [
            dict(source_id="s", title="=TODAY()", page=3, quote="+Q", claim="-1",
                 status="matched", start=0, end=2),
            dict(source_id="unknown", title=None, page=None, quote="other", claim="@a",
                 status="missing_source", start=None, end=None),
        ]
        study["plan"] = {"tasks": [
            dict(id="A", title="Review", owner="=6", days=1, start="2025-01-02",
                 finish="2025-01-02", depends=[]),
            dict(id="B", title="Edit", owner="=6", days=2, start="2025-01-03",
                 finish="2025-01-06", depends=["A"]),
        ]}
        data = self.build(study)
        sheets = load_workbook(BytesIO(data))
        for name in ("Evidence", "Plan"):
            self.assertIn("snapshot", sheets[name]["A2"].value.lower())
        self.assertEqual([cell.value for cell in sheets["Evidence"][5]],
                         ["s", "=TODAY()", 3, "-1", "+Q", "matched", 0, 2])
        self.assertEqual(sheets["Evidence"]["B5"].data_type, "s")
        self.assertIsNone(sheets["Evidence"]["C6"].value)
        self.assertIsNone(sheets["Evidence"]["G6"].value)
        self.assertIsNone(sheets["Evidence"]["H6"].value)
        self.assertEqual([cell.value for cell in sheets["Plan"][6]],
                         ["B", "Edit", "=6", 2, dt.datetime(2025, 1, 3), dt.datetime(2025, 1, 6), "A"])
        self.assertEqual(sheets["Plan"]["C5"].data_type, "s")
        self.assertEqual(sheets["Dashboard"]["A2"].value, "=5+9")
        self.assertEqual(sheets["Dashboard"]["A2"].data_type, "s")
        self.assertEqual(sheets["Pairs"]["A5"].data_type, "s")
        self.assertIsNone(sheets["Pairs"]["A6"].hyperlink)
        with ZipFile(BytesIO(data)) as package:
            self.assertIsNone(package.testzip())
            for name in package.namelist():
                self.assertFalse(name.endswith(".bin") or "externalLinks" in name)
                if name.endswith(".rels"):
                    self.assertNotIn(b'TargetMode="External"', package.read(name))

    def test_maximum_all_tied_reproducible_study(self):
        study = fixture()
        study["rows"] = [dict(id=str(i), before=2, after=2) for i in range(500)]
        study["stats"].update(n=500, before_mean=2, after_mean=2, mean_delta=0,
                              sd_delta=0, median_delta=0, ci95=[0, 0], increased=0,
                              ties=500, sign_p=1)
        data = self.build(study)
        self.assertLess(len(data), 3_000_000)
        self.assertEqual(data, self.build(study))
        cells = load_workbook(BytesIO(data), data_only=True)
        self.assertEqual(cells["Pairs"]["E504"].value, "Tie")
        self.assertEqual(cells["Dashboard"]["B16"].value, 500)
        self.assertEqual(cells["Dashboard"]["B17"].value, 1)
        self.assertEqual(cells["Pairs"].auto_filter.ref, "A4:E504")

    def test_array_like_titles_are_literal_text_even_in_merged_cells(self):
        study = fixture()
        study.update(title="{=2+3}", metric="{=5}", unit="")
        sheet = load_workbook(BytesIO(self.build(study)))["Dashboard"]
        for cell, text in (("A2", "{=2+3}"), ("A3", "{=5}")):
            self.assertEqual(sheet[cell].data_type, "s")
            self.assertEqual(sheet[cell].value, text)

    def test_rejects_invalid_inputs_instead_of_truncating_or_saving_bad_formulas(self):
        for change in ({"rows": []}, {"rows": fixture()["rows"][:2]},
                       {"title": "x" * 32768}, {"title": "🌟" * 16384}):
            with self.subTest(key=next(iter(change))), self.assertRaises(ValueError):
                self.build({**fixture(), **change})
        for bad in (float("inf"), float("nan"), 4j, True, "=RAND()", -1_000_000_001):
            study = fixture()
            study["rows"][0]["before"] = bad
            with self.subTest(sample=bad), self.assertRaises(ValueError):
                self.build(study)

    def test_sensitivity_and_capacity_survive_richer_study(self):
        study = fixture()
        study["stats"]["leave_one_out_mean_range"] = [1.5, 2.5]
        study["plan"] = {"tasks": [
            dict(id="Y", title="Collect", owner="Kai", days=2, start="2025-01-01",
                 finish="2025-01-02", depends=[], wait_days=0),
            dict(id="X", title="Curate", owner="Kai", days=1, start="2025-01-03",
                 finish="2025-01-03", depends=[], wait_days=2),
        ]}
        data = self.build(study)
        cells = load_workbook(BytesIO(data), data_only=True)
        self.assertEqual(cells["Plan"]["H6"].value, 2)
        self.assertEqual(cells["Dashboard"]["B19"].value, 1.5)
        self.assertEqual(cells["Dashboard"]["B20"].value, 2.5)
        formulas = load_workbook(BytesIO(data))["Dashboard"]
        self.assertIn("MAX(Pairs!D5:D7)", formulas["B19"].value)
        self.assertIn("MIN(Pairs!D5:D7)", formulas["B20"].value)

    def test_objectives_use_gain_direction_and_strict_regression_limit(self):
        from study_model import assess
        for better, changes, limit, expected, flagged in [
            ("lower", [-4, -4], 0, "meets_target", 0),
            ("higher", [3, 3], 0, "meets_target", 0),
            ("higher", [-1, -1], 1, "misses_target", 0),
            ("lower", [-5, 1], 1, "inconclusive", 0),
            ("lower", [-5, 1], .99999, "regression", 1),
        ]:
            with self.subTest(better=better, changes=changes, limit=limit):
                model = assess(dict(
                    title="Latency", unit="ms", metric="Time", question="Faster?",
                    rows=[dict(id=str(k), before=70, after=70+d) for k, d in enumerate(changes)],
                    objective=dict(better=better, min_gain=3, max_regression=limit),
                ))
                data = self.build(model)
                cells = load_workbook(BytesIO(data), data_only=True)
                pair = cells["Pairs"]
                self.assertEqual(pair["F6"].value, changes[1] * (1 if better == "higher" else -1))
                self.assertEqual(pair["G6"].value, "Regression" if flagged else "Within limit")
                summary = cells["Decision"]
                self.assertEqual(summary["B10"].value, flagged)
                self.assertEqual(summary["B11"].value, expected)
                self.assertEqual(summary["B12"].value, "Ready")
                if changes == [-4, -4]:
                    for r in (7, 8, 9):
                        self.assertEqual(summary[f"B{r}"].value, 4)
                live = load_workbook(BytesIO(data))
                self.assertIn("Decision!$B$4", live["Pairs"]["F6"].value)
                self.assertIn("F6<-Decision!$B$6", live["Pairs"]["G6"].value)
                self.assertIn("B8>=B5", live["Decision"]["B11"].value)
                self.assertIn("B9<B5", live["Decision"]["B11"].value)
                self.assertIn("Dashboard!B6=2", live["Decision"]["B12"].value)

    def test_source_locators_keep_claim_ids_and_hashes_when_available(self):
        from study_evidence import audit
        study = fixture()
        study["evidence"] = audit(
            [dict(id="doc", title="Memo", pages=[dict(page=1, text="a b")])],
            [dict(id="key", source_id="doc", quote="b", claim="second letter")],
        )
        evidence = load_workbook(BytesIO(self.build(study)))["Evidence"]
        self.assertEqual(evidence["I5"].value, "key")
        self.assertEqual(evidence["J5"].value, study["evidence"][0]["span_sha256"])
        self.assertEqual(evidence["K5"].value, study["evidence"][0]["page_sha256"])

    def test_rate_mismatch_is_separate_from_the_quote_status(self):
        from study_evidence import audit
        study = fixture()
        study["evidence"] = audit(
            [dict(id="s", title="Counts", pages=[dict(page=3, text="30 of 50 finished")])],
            [dict(id="r", source_id="s", quote="30 of 50", claim="80%", check_rate=True)],
        )
        evidence = load_workbook(BytesIO(self.build(study)))["Evidence"]
        self.assertEqual(evidence["F5"].value, "exact")
        self.assertEqual(evidence["L5"].value, "mismatch")

    def test_no_false_boundary_regression_or_sum_minus_max(self):
        from study_model import assess
        for changes in [[1.1,1.1],[1e9,1e-9,1e-9]]:
            model=assess(dict(title='Study',unit='ms',question='Change?',metric='Time',
                rows=[dict(id=str(i),before=int(len(changes)==2),after=x) for i,x in enumerate(changes)],
                objective=dict(better='lower',min_gain=.1,max_regression=.1)))
            blob = self.build(model)
            cache = load_workbook(BytesIO(blob),data_only=True)
            live = load_workbook(BytesIO(blob))
            if len(changes)==2:
                self.assertEqual(cache['Decision']['B10'].value,0)
                self.assertEqual(cache['Pairs']['G5'].value,'Within limit')
            else:
                self.assertEqual(cache['Dashboard']['B19'].value,1e-9)
                self.assertIn("SUMPRODUCT",live['Dashboard']['B19'].value)
