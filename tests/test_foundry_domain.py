"""End-to-end domain checks with totally synthetic data, no service credentials."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pocket_foundry import domain as d


class DomainTests(unittest.TestCase):
    def test_all_examples_repeat_and_reject_unknown_fields(self):
        self.assertEqual(len(d.TOOLS), 6)
        for name, (_, example, call) in d.TOOLS.items():
            with self.subTest(name=name):
                snapshot = json.dumps(example)
                result = call(example)
                self.assertEqual(result, call(example))
                self.assertEqual(snapshot, json.dumps(example))
                self.assertTrue(result["artifact"]["text"])
                with self.assertRaises(ValueError):
                    call({**example, "external": "no"})

    def test_dashboard(self):
        report = d.dashboard(d.TOOLS["sales.dashboard"][1])
        self.assertEqual(report["total"], 480)
        self.assertEqual([r["value"] for r in report["rows"]], [260, 220])
        report = d.dashboard({"csv": 'name,amount\n"a, b",0.10\n'
                             'a,0.20\na,-0.01', "group": "name", "metric": "amount"})
        self.assertEqual(report["exact_total"], "0.29")
        self.assertEqual(report["rows"][0]["name"], "a, b")

    def test_bad_csv(self):
        with self.assertRaisesRegex(ValueError, "Map metric"):
            d.dashboard({"csv": "product,revenue\nPrint,5"})
        for raw in ("product,sales,sales\nA,2,4", "product,sales", "product,sales\nX,4,5",
                    "product,sales\nX,infinity", 'product,sales\n"X,5', "product,sales\n,20"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                d.dashboard({"csv": raw})

    def test_evidence(self):
        example = d.TOOLS["research.evidence"][1]
        result = d.evidence(example)
        self.assertEqual(result["duplicates"][0]["duplicate_of"], 1)
        self.assertEqual([v["value"] for v in result["conflicts"][0]], ["184", "218"])
        for p in result["passages"]:
            original = example["documents"][p["source"] - 1]["text"]
            self.assertEqual(p["text"], original[p["start"]:p["end"]])
        self.assertEqual(d.evidence({**example, "query": "bathtub"})["passages"], [])
        with self.assertRaises(ValueError):
            d.evidence({"documents": [], "query": "x"})

    def test_srt_repair(self):
        example = d.TOOLS["studio.captions"][1]
        result = d.captions(example)
        self.assertEqual(result["before"]["overlap"], [2])
        self.assertEqual(result["after"]["overlap"], [])
        self.assertEqual(result["changes"][0]["end_ms"], 2850)
        self.assertIn("00:00:02.850", result["artifact"]["text"])
        self.assertIn("first project.", result["transcript"])
        with self.assertRaisesRegex(ValueError, "cannot be trimmed"):
            d.captions({**example, "min_duration_ms": 1900})
        with self.assertRaises(ValueError):
            d.captions({"srt": "not a subtitle"})

    def test_literal_html(self):
        attack = "</script><script>alert(1)</script>"
        quiz = d.quiz({"title": attack, "questions": [
            {"prompt": attack, "choices": ["yes", attack], "correct_index": 0}]})
        self.assertNotIn(attack, quiz["artifact"]["text"])
        self.assertIn(r"\u003c/script>", quiz["artifact"]["text"])
        self.assertNotIn(attack, d.app({"title": attack, "fields": [attack]})["artifact"]["text"])

    def test_validation(self):
        bad = [(d.quiz, {"questions": [{"prompt": "x", "choices": ["a", "b"], "correct_index": True}]}),
               (d.quiz, {"questions": [{"prompt": "x", "choices": ["a", "A"], "correct_index": 1}]}),
               (d.storyboard, {"scenes": [{"title": "x", "seconds": -1}]}),
               (d.app, {"fields": ["Name", " name "]}),
               (d.app, {"fields": [False]})]
        for func, args in bad:
            with self.subTest(func=func.__name__), self.assertRaises(ValueError):
                func({"title": "Example", **args})

    def test_scene_offsets(self):
        result = d.storyboard(d.TOOLS["studio.storyboard"][1])
        self.assertEqual(result["duration"], 13)
        self.assertEqual([s["start"] for s in result["timeline"]], [0, 4, 9])


if __name__ == "__main__":
    unittest.main()
