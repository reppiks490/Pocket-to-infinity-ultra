"""Inspect editable report content via python-docx and the underlying XML."""

from importlib.util import find_spec
from io import BytesIO
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from docx import Document

from study_model import assess


WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def contents(document):
    return "\n".join([p.text for p in document.paragraphs] +
                     [c.text for table in document.tables for row in table.rows for c in row.cells])


class StudyWord(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(find_spec("word"), "Missing editable study report")
        from word import build
        self.build = build
        self.example = json.loads(Path(__file__).with_name("example.json").read_bytes())
        self.small = dict(title="Yield study", question="What changed?", metric="Yield", unit="kg",
                          rows=[dict(id="A", before=3, after=4), dict(id="B", before=3, after=6)])

    def render(self, spec):
        return Document(BytesIO(self.build(assess(spec))))

    def test_latency_verdict_does_not_hide_regression_under_average_gain(self):
        doc = self.render(self.example)
        text = contents(doc)
        for token in (self.example["title"], self.example["question"], "Query latency (ms)",
                      "Regression", "lower", "10 ms", "5 ms", "20.4167 ms", "13.5764 to 27.2569",
                      "-27.2569 to -13.5764", "-23.3636 to -19.7273", "0.00634766", "10.7658"):
            self.assertIn(token, text)
        pairs = next(t for t in doc.tables if t.cell(0, 0).text == "Pair ID")
        self.assertEqual(len(pairs.rows), 13)
        self.assertEqual([c.text for c in pairs.rows[9].cells],
                         ["fuzzy", "214", "226", "12", "-12", "Regression"])
        self.assertEqual(pairs.cell(1, 5).text, "Within limit")

    def test_optional_inputs_and_small_sample_cautions(self):
        doc = self.render(self.small)
        text = contents(doc)
        for token in ("Descriptive", "Small sample", "No external claims", "Student",
                      "independent", "sign test", "ties", "95%", "-10.7062 to 14.7062"):
            self.assertIn(token, text)
        self.assertNotIn("Owner", text)
        self.assertNotIn("Mean gain", text)
        self.assertEqual(len(doc.tables[-1].columns), 4)

    def test_all_ties_and_point_interval_are_explained(self):
        for row in self.small["rows"]:
            row["after"] = row["before"]
        text = contents(self.render(self.small))
        self.assertIn("Population uncertainty is unknown", text)
        self.assertIn("0 to 0", text)
        self.assertIn("2 ties", text)
        self.assertIn("p = 1", text)

    def test_higher_goal_outcomes_and_near_boundary_values(self):
        for target, expected in [(1, "Meets target"), (2, "Inconclusive"), (50, "Misses target")]:
            with self.subTest(target=target):
                self.small["objective"] = dict(better="higher", min_gain=target, max_regression=0)
                self.small["rows"][1]["after"] = 4 if target == 1 else 6
                self.assertIn(expected, contents(self.render(self.small)))
        self.small["rows"][0]["after"] = 2.99999999999999
        pair = self.render(self.small).tables[-1].rows[1]
        self.assertEqual(pair.cells[2].text, "2.99999999999999")
        self.assertEqual(pair.cells[-1].text, "Regression")

    def test_exact_limit_and_narrow_breach_stay_distinguishable(self):
        self.small["rows"] = [dict(id="equal", before=3.1, after=3.2),
                              dict(id="over", before=3.1, after=3.20000001)]
        self.small["objective"] = dict(better="lower", min_gain=0, max_regression=.1)
        pairs = self.render(self.small).tables[-1]
        self.assertEqual([c.text for c in pairs.rows[1].cells[3:]], ["0.1", "-0.1", "Within limit"])
        self.assertEqual([c.text for c in pairs.rows[2].cells[3:]],
                         ["0.10000001", "-0.10000001", "Regression"])

    def test_quote_location_and_rate_require_separate_checks(self):
        self.small["sources"] = [dict(id="paper", title="Test & review", pages=[
            dict(page=6, text="1/4 responded.\nPRIVATE_PAGE_TAIL")])]
        self.small["claims"] = [
            dict(id="claim1", source_id="paper", claim="50% responded.",
                 quote="1/4 responded.", check_rate=True),
            dict(id="claim2", source_id="missing", claim="Three", quote="3")]
        text = contents(self.render(self.small))
        for token in ("Review required", "claim1", "50% responded.", "1/4 responded.", "Test & review",
                      "page 6", "[0, 14)", "Quote exact", "Rate mismatch", "Rate unchecked",
                      "missing_source", "claim2"):
            self.assertIn(token, text)
        self.assertNotIn("PRIVATE_PAGE_TAIL", text)
        self.assertNotIn("None", text)

    def test_actual_schedule_and_normalized_citation(self):
        text = contents(self.render(self.example))
        for token in ("2026-05-04", "2026-05-13", "8 workdays", "QA", "fix, inspect",
                      "Wait", "Quote normalized", "Synthetic review criteria", "query slows down"):
            self.assertIn(token, text)
        for task in self.example["plan"]["tasks"]:
            self.assertIn(task["title"], text)

    def test_stable_metadata_and_no_active_content(self):
        self.small["title"] = 'A <w:fldSimple> & β'
        self.small["rows"][0]["id"] = '=HYPERLINK("https://example.invalid")'
        study = assess(self.small)
        data = self.build(study)
        self.assertEqual(data, self.build(assess(self.small)))
        doc = Document(BytesIO(data))
        self.assertEqual(doc.core_properties.author, "Pocket to Infinity")
        self.assertEqual(doc.core_properties.title, self.small["title"])
        self.assertIn(self.small["rows"][0]["id"], contents(doc))
        with ZipFile(BytesIO(data)) as archive:
            self.assertIsNone(archive.testzip())
            for member in archive.infolist():
                self.assertLessEqual(member.date_time[0], 2000)
                self.assertNotIn("vba", member.filename.lower())
                if member.filename.endswith(".rels"):
                    for rel in ET.fromstring(archive.read(member)):
                        self.assertNotEqual(rel.get("TargetMode"), "External")
            root = ET.fromstring(archive.read("word/document.xml"))
            for tag in ["fldSimple", "instrText", "altChunk", "hyperlink", "object"]:
                self.assertIsNone(root.find(".//" + WORD + tag))

    def test_maximum_pairs_and_repeating_headers_in_xml(self):
        self.small["rows"] = [dict(id=f"Pair {i}", before=i, after=i+1) for i in range(500)]
        data = self.build(assess(self.small))
        with ZipFile(BytesIO(data)) as archive:
            root = ET.fromstring(archive.read("word/document.xml"))
            tables = root.findall(".//" + WORD + "tbl")
            self.assertGreaterEqual(len(tables), 2)
            for table in tables:
                rows = table.findall(WORD + "tr")
                self.assertIsNotNone(rows[0].find(".//" + WORD + "tblHeader"))
                self.assertEqual(len(table.findall(".//" + WORD + "tblHeader")), 1)
            self.assertEqual(len(rows), 501)
            self.assertEqual([r.find(".//" + WORD + "t").text for r in rows[1:]],
                             [f"Pair {i}" for i in range(500)])

    def test_reject_inconsistent_pair_count(self):
        study = assess(self.small)
        study["stats"]["n"] = 8
        with self.assertRaises(ValueError):
            self.build(study)
