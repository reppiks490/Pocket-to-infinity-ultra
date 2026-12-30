"""Offline reference cases for the engineering extension and its parser boundaries."""
from datetime import date, timedelta
from itertools import product
import json
import math
import unittest
from unittest.mock import patch

import lab_engineering  # register local functions
from lab_core import TOOLS
from pocket_executor import Refused, canonical


def run(name, **kwargs):
    op = TOOLS[name]
    return op.execute(op.validate(kwargs), None)


class TestEngineering(unittest.TestCase):
    def test_implementation_contracts(self):
        ops = [op for op in TOOLS.values() if op.fn.__module__.startswith("lab_engineering_")]
        self.assertEqual(len(ops), 160)
        self.assertEqual(len({op.fn for op in ops}), len(ops))
        for op in ops:
            with self.subTest(route=op.name):
                self.assertTrue(op.expected)
                args = op.validate(op.example)
                original = canonical(args)
                value = op.execute(args, None)
                self.assertEqual(original, canonical(args))
                self.assertEqual(canonical(value), canonical(op.execute(args, None)))
                self.assertEqual(value, json.loads(canonical(value)))
                for field, expected in op.expected.items():
                    if isinstance(expected, float):
                        self.assertAlmostEqual(value[field], expected)
                    else:
                        self.assertEqual(value[field], expected)
                with self.assertRaises(Refused):
                    op.validate({**op.example, "unexpectedField": 123})

    def test_retrieval_math(self):
        result = run("retrieve.bm25", documents=["x x", "y y"], query="x x", k1=2)
        self.assertEqual(result["indices"], [0])
        self.assertAlmostEqual(result["scores"][0], 1.5*math.log(2))
        result = run("retrieve.tfidf", documents=["x y", "x", "y"], query="x")
        self.assertEqual(result["indices"], [1, 0])
        self.assertAlmostEqual(result["scores"][1], 2**-.5)
        result = run("retrieve.ranking_quality", ranking=["b", "a"], grades={"a": 3, "b": 1}, k=2)
        self.assertAlmostEqual(result["ndcg"], (1+7/math.log2(3))/(7+1/math.log2(3)))
        self.assertEqual(run("retrieve.rank_fusion", rankings=[["a", "b"], ["b", "a"]])["ids"], ["a", "b"])
        self.assertEqual(run("retrieve.query_expansion", documents=["x"], seed="y")["terms"], [])

    def test_windows_against_exhaustive_search(self):
        docs = list(product("abc", repeat=5))
        values = run("retrieve.minimum_window", documents=[" ".join(d) for d in docs], query="a a b")
        expected = []
        for i, words in enumerate(docs):
            windows = [(b-a, a, b) for a in range(len(words)) for b in range(a+1, len(words)+1)
                       if words[a:b].count("a") >= 2 and "b" in words[a:b]]
            if windows:
                _, a, b = min(windows)
                expected.append([i, a, b])
        self.assertEqual(values["spans"], expected)

    def test_unicode_search_and_spans(self):
        self.assertEqual(run("retrieve.phrase", documents=["Straße, CAFÉ"], query="STRASSE café")["matches"], [[0, 0]])
        s = "田野🙂 café   Grüße"
        result = run("retrieve.chunk", text=s, size=2, overlap=1)
        self.assertEqual(result["chunks"], ["田野🙂 café", "café   Grüße"])
        self.assertEqual([s[a:b] for a, b in result["spans"]], result["chunks"])
        self.assertEqual(run("retrieve.spelling", word="ca", vocabulary=["ac", "bat"], max_edits=1)["suggestions"],
                         [["ac", 1]])
        with self.assertRaises(Refused):
            run("retrieve.postings", documents=["yes "*513])
        with self.assertRaises(Refused):
            run("retrieve.feedback", documents=["x", "y"], query="x", relevant=[1], irrelevant=[1])

    def test_event_order_and_edges(self):
        self.assertEqual(run("pipeline.nearest_join", targets=[1, 8, 3], samples=[7, 0, 2], tolerance=1)["indices"],
                         [1, 0, 2])
        self.assertEqual(run("pipeline.occurrence_join", left=["x", "x", "y"], right=["y", "x", "x"])["pairs"],
                         [[0, 1], [1, 2], [2, 0]])
        self.assertEqual(run("pipeline.watermark", times=[-9, -9, -10], lateness=0)["late"], [2])
        self.assertEqual(run("pipeline.concurrency", starts=[1, 4, 7], ends=[4, 5, 8])["profile"],
                         [[1, 5, 1], [5, 7, 0], [7, 8, 1]])
        self.assertEqual(run("pipeline.bridge_nulls", times=[0, 1, 5], values=[0, None, 10], max_span=4)["filled"], [])
        with self.assertRaises(Refused):
            run("pipeline.densify", times=[0, 10**12], values=[0, 1], step=1)
        with self.assertRaises(Refused):
            run("pipeline.history", ids=["x", "x"], times=[1, 1], states=["a", "b"])

    def test_transform_invariants(self):
        self.assertEqual(run("pipeline.candidate_keys", rows=[{"a": True, "b": 0}, {"a": 1, "b": 0}])["keys"], [["a"]])
        self.assertEqual(run("pipeline.candidate_keys", rows=[{"a": 1}, {"a": 1.0}])["keys"], [])
        self.assertEqual(run("pipeline.impute_by_group", groups=["a", "a", "a", "b"],
                             values=[3, 7, None, None])["values"], [3, 7, 5, 5])
        labels = list("a"*10+"b"*33+"c"*21)
        folds = run("pipeline.stratify", labels=labels, folds=6)["assignment"]
        for key in set(labels):
            amounts = [sum(label == key and f == j for label, f in zip(labels, folds)) for j in range(6)]
            self.assertLessEqual(max(amounts)-min(amounts), 1)
        a, b = ["x", "y", "x"], ["x", "z"]
        drift = run("pipeline.drift", baseline=a, current=b)["psi"]
        self.assertGreater(drift, 0)
        self.assertAlmostEqual(drift, run("pipeline.drift", baseline=b, current=a)["psi"])

    def test_json_pointer_and_patch_atomicity(self):
        doc = {"a/b": {"~x": [1, "b"]}}
        edits = [{"op": "replace", "path": "/a~1b/~0x/0", "value": False},
                 {"op": "add", "path": "/a~1b/~0x/1", "value": 1}]
        result = run("formats.json_patch", document=doc, operations=edits)
        self.assertEqual(result["document"], {"a/b": {"~x": [False, 1, "b"]}})
        for bad in ({"op": "test", "path": "/a~1b/~0x/1", "value": True},
                    {"op": "remove", "path": "/a~1b/~0x/00"},
                    {"op": "remove", "path": "/missing"},
                    {"op": "add", "path": "/~3b", "value": 2}):
            with self.assertRaises(Refused):
                run("formats.json_patch", document=doc, operations=edits+[bad])
        self.assertEqual(doc["a/b"]["~x"], [1, "b"])
        self.assertEqual(run("formats.json_stream", text='{"é":1}[1]')["spans"], [[0, 7], [7, 10]])
        for malformed in ['{"a":1,"a":2}', "NaN", "1e101", "["*5000+"]"*5000]:
            with self.assertRaises(Refused):
                run("formats.json_stream", text=malformed)

    def test_markup_boundaries(self):
        xml = '<orders><r order="1"><amt>3 &amp; 4</amt></r></orders>'
        self.assertEqual(run("formats.xml_records", text=xml, tag="r")["rows"], [{"@order": "1", "amt": "3 & 4"}])
        for invalid in ['<!DOCTYPE x><x/>', '<x/>\0', '<x>', '<x>'*33+'</x>'*33]:
            with self.assertRaises(Refused):
                run("formats.xml_profile", text=invalid)
        html = "<div>Yes</div><script>raise Error</script><img src='some.png' alt=''>"
        self.assertEqual(run("formats.html_text", text=html)["text"], "Yes")
        self.assertEqual(run("formats.html_references", text=html)["missingAlt"], [])
        with self.assertRaises(Refused):
            run("formats.html_tables", text="<table><tr><td colspan='2'>x</td></tr></table>")
        self.assertEqual(run("formats.csv_audit", text='a,b\n"1\n2",v\nx')['ragged'], [[4, 1]])

    def test_calendar_reference(self):
        for week in range(7):
            start = date(2024, 2, 24)+timedelta(days=week)
            holidays = [date(2024, 2, 29), date(2024, 3, 2)]
            for length in (1, 7, 8, 21):
                days = [start+timedelta(days=i) for i in range(length)]
                expected = sum(d.weekday() < 5 and d not in holidays for d in days)
                observed = run("calendar.business_days", start=str(start), end=str(start+timedelta(days=length)),
                               holidays=list(map(str, holidays)))
                self.assertEqual(observed["workdays"], expected)
        self.assertEqual(run("calendar.instant", timestamp="1969-12-31T23:59:59.999999Z")["epochMicroseconds"], "-1")
        self.assertEqual(run("calendar.shared_hours", opens=["23:00"], closes=["01:00"], offsets=[0])["windows"],
                         [[0, 60], [1380, 1440]])
        self.assertEqual(run("calendar.year_fraction", start="2023-01-01", end="2025-01-01")["actualActual"], 2)
        self.assertEqual(run("calendar.excel_dates", serials=[0], system=1904)["dates"], ["1904-01-01T00:00:00.000"])
        with self.assertRaises(Refused):
            run("calendar.duration", duration="P1M")
        with self.assertRaises(Refused):
            run("calendar.iso_week", year=2021, week=53)

    def test_python_static_only(self):
        code = "import imagined_library\nraise AssertionError('never executed')\nprint(123)"
        with patch("builtins.print") as console:
            parsed = run("source.python_calls", code=code)
            console.assert_not_called()
        self.assertEqual(parsed["calls"], [["<module>", 2, "AssertionError", 1], ["<module>", 3, "print", 1]])
        self.assertEqual(run("source.unreachable", code=code)["lines"], [3])
        code = "def f(x):\n def g(a):\n  if a: return 2\n return 1"
        self.assertEqual(run("source.complexity", code=code)["scores"], [["f", 1], ["f.g", 2]])
        self.assertEqual(run("source.literal_keys", code="d = {**a, 'x': 1, 'x': 2}")["duplicates"], [[1, 1, 2]])
        for malformed in ["(", "if:", "x"*8193, "+"*500+"1", "("*100+"x"+")"*100, "a.b"*2000]:
            with self.assertRaises(Refused):
                run("source.python_imports", code=malformed)

    def test_support_clock(self):
        timeline = [{"id": "x", "event": event, "time": t} for t, event in
                    [(0, "open"), (2, "pause"), (6, "resume"), (10, "resolve"), (22, "reopen")]]
        values = run("support.resolution_clock", events=list(reversed(timeline)), as_of=24, target=7)
        self.assertEqual(values["times"], [["x", 8, 4, "breach"]])
        self.assertEqual(run("support.reopens", events=timeline)["delays"], [["x", 12]])
        with self.assertRaises(Refused):
            run("support.resolution_clock", events=timeline[1:], as_of=24, target=7)
        self.assertIsNone(run("support.abandonment", waits=[1], answered=[False], short=2, target=3)["serviceLevel"])
        self.assertEqual(run("support.callbacks", customers=["x", "x"], promised=[0, 1], due=[3, 4], called=["x"],
                             actual=[2], now=5)["matches"], [0, None])

    def test_build_edge_cases(self):
        self.assertEqual(run("build.lcov", text="SF:x\nDA:1,0\nend_of_record\nSF:x\nDA:1,4\n")["fraction"], 1)
        self.assertEqual(run("build.tap", text="1..1\nok 2\n")["planMatches"], False)
        self.assertEqual(run("build.junit", text='<testsuite><testcase name="a"><skipped/></testcase></testsuite>')
                         ["counts"], {"skipped": 1})
        self.assertEqual(run("build.flakiness", history={"x": ["skip", "skip"]})["switchRates"], {"x": None})
        with self.assertRaises(Refused):
            run("build.ci_matrix", axes={str(i): ["x", "y"] for i in range(10)}, exclude=[])
        with self.assertRaises(Refused):
            run("build.runner_usage", runners=["a", "a"], starts=[0, 1], ends=[5, 8], window_seconds=9)


if __name__ == "__main__":
    unittest.main()
