"""Numerical, provenance and refusal checks for the offline reading tools."""
import itertools
import math
import random
import unittest

from pocket_executor import Executor, canonical
from lab_core import TOOLS, Refused


class KnowledgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Executor()
        import lab_knowledge
        cls.k = lab_knowledge

    def test_contracts(self):
        for name, op in TOOLS.items():
            if not name.startswith("knowledge."):
                continue
            with self.subTest(name=name):
                args = op.validate(op.example)
                result = op.execute(args, None)
                self.assertEqual(canonical(result), canonical(op.execute(args, None)))
                for key, value in op.expected.items():
                    if isinstance(value, dict):
                        self.assertLessEqual(value.items(), result[key].items())
                    else:
                        self.assertEqual(value, result[key])
                if "citations" in result:
                    docs = args["documents"] if "documents" in args else [args["text"]]
                    self.assertTrue(self.k.verify_citations(docs, result["citations"])["all_exact"])
                with self.assertRaises(Refused):
                    op.validate(dict(args, unexpected=True))

    def test_analytical_stationary_distribution(self):
        # Three-vertex path with equal edge weights and restart mass 0.15.
        # The middle vertex has probability p = .05 + .85 * (1-p).
        text = "Ice melts. Ice freezes. Water freezes."
        for result in (self.k.textrank(text, 1), self.k.lexrank(text, 1, threshold=0)):
            self.assertEqual(result["graph"]["edges"], 2)
            self.assertTrue(result["graph"]["converged"])
            self.assertEqual(result["indices"], [1])
            self.assertAlmostEqual(result["scores"][1], .90/1.85, places=10)
            self.assertAlmostEqual(math.fsum(result["scores"]), 1)
            self.assertEqual(result["scores"][0], result["scores"][2])
        self.assertEqual(self.k.lexrank(text, threshold=1)["scores"], [1/3]*3)
        self.assertEqual(self.k.textrank("Hello.")["scores"], [1])
        self.assertEqual(self.k.textrank("A. The. And.")["graph"]["isolated"], 3)
        self.assertEqual(self.k.textrank("Again. AGAIN! Again?")["indices"], [0])

    def test_unicode_offsets(self):
        text = "   Dr. Renée paid 3.14. “Cafe\u0301?”\r\n  😄 Straße! 雨。雪。\n"
        expected = ["Dr. Renée paid 3.14.", "“Cafe\u0301?”", "😄 Straße!", "雨。", "雪。"]
        quotes = self.k.textrank(text, 10)["citations"]
        self.assertEqual([q["text"] for q in quotes], expected)
        self.assertTrue(self.k.verify_citations([text], quotes)["all_exact"])
        result = self.k.focused_digest([text], "STRASSE CAFÉ")
        self.assertEqual(result["indices"], [1, 2])
        self.assertEqual(result["uncovered"], [])

    def test_exact_budget_against_all_subsets(self):
        rng = random.Random(812)
        for _ in range(8):
            lines = [" ".join([str(i)] + rng.choices(["sky", "oak", "river", "ice"], k=rng.randrange(1, 6)))
                     for i in range(7)]
            text = ". ".join(lines)+"."
            points = [round(v*10**12) for v in self.k.textrank(text)["scores"]]
            costs = [len(line.split()) for line in lines]
            for budget in (1, 4, 7, 11, 20, 80):
                got = self.k.compress(text, budget)
                best = max((sum(points[i] for i, keep in enumerate(bits) if keep), -cost, bits)
                           for bits in itertools.product([0, 1], repeat=len(lines))
                           if (cost := sum(c*k for c, k in zip(costs, bits))) <= budget)
                self.assertEqual(got["indices"], [i for i, bit in enumerate(best[2]) if bit])
                self.assertEqual(got["word_count"], -best[1])
                self.assertEqual(got["retained_mass"], best[0]/10**12)
        self.assertEqual(self.k.compress("Bee hive. Bee hive!", 4)["summary"], "Bee hive.")

    def test_dense_runs(self):
        text = "Ash and elm. Elm roots under ash."
        r = self.k.luhn_passages(text, max_gap=1)
        self.assertEqual(r["scores"], [4/3])
        self.assertEqual(r["citations"][0]["text"], "Ash and elm")
        self.assertEqual(self.k.luhn_passages(text, max_gap=0)["candidates"], 0)
        self.assertEqual(self.k.luhn_passages(text, min_frequency=3)["citations"], [])

    def test_query_coverage_and_diversity(self):
        docs = ["Solar heat. Solar wind.", "Solar heat! Solar cells.", "Water cycle."]
        r = self.k.focused_digest(docs, "solar", k=2)
        self.assertEqual(r["sources"], [0, 1])
        self.assertEqual(len({tuple(t["text"].casefold().split()[:-1]) for t in r["citations"]}), 1)
        self.assertIn("Solar cells.", r["summary"])
        r = self.k.focused_digest(docs, "solar water waves", budget=2)
        self.assertEqual(r["summary"], "Water cycle.")
        self.assertEqual(r["absent"], ["waves"])
        self.assertEqual(r["uncovered"], ["solar", "waves"])
        self.assertEqual(self.k.focused_digest(docs, "snow")["citations"], [])

    def test_keyword_distances(self):
        r = self.k.keyword_graph("Ice and rain. Rain and sun. Dew.", window=2)
        self.assertEqual(r["keywords"][0], "rain")
        self.assertEqual(r["edges"], [[0, 1, 1, .5], [0, 2, 1, .5]])
        self.assertAlmostEqual(sum(r["scores"]), 1)
        self.assertEqual(self.k.keyword_graph("Ice and rain. Sun.", window=1)["edges"], [])
        r = self.k.keyword_graph(" ".join(f"w{i}" for i in range(515)))
        self.assertEqual(r["omitted_terms"], 3)

    def test_entity_resolution(self):
        docs = ["York and New York City meet NYC. New York City!", "York visits NYC."]
        entities = {"York": [], "New York City": ["NYC"], "New York": []}
        r = self.k.entity_links(docs, entities)
        self.assertEqual(r["counts"], [0, 4, 2])
        self.assertEqual(r["links"], [[1, 2, 2, 0]])
        self.assertEqual(r["citations"][1]["text"], "New York City")
        self.assertTrue(self.k.verify_citations(docs, r["citations"])["all_exact"])
        with self.assertRaises(Refused):
            self.k.entity_links(docs, {"York": [], "NYC": ["YORK"]})

    def test_citation_drift(self):
        docs = ["aaa: tide"]
        citations = [dict(source=0, start=5, end=9, text="tide"),
                     dict(source=0, start=5, end=12, text="tide"),
                     dict(source=0, start=2, end=4, text="aa"),
                     dict(source=0, start=0, end=3, text="xyz"),
                     dict(source=1, start=0, end=3, text="aaa")]
        r = self.k.verify_citations(docs, citations)
        self.assertFalse(r["all_exact"])
        self.assertEqual([x["status"] for x in r["checks"]],
                         ["exact", "moved", "ambiguous", "missing", "unknown_source"])

    def test_rouge(self):
        r = self.k.rouge("cat cat cat", "cat cat dog")
        self.assertEqual(r["rouge1"]["matches"], 2)
        self.assertEqual(r["rouge2"]["matches"], 1)
        self.assertEqual(self.k.rouge("ice", "ICE")["rouge2"]["f1"], 0)
        self.assertEqual(self.k.rouge("a b c d e", "b d c a e")["rougeL"]["matches"], 3)

    def test_refusals(self):
        for name, args in [
            ("textrank", {"text": "…!?!"}), ("lexrank", {"text": "Text", "threshold": float("nan")}),
            ("lexrank", {"text": "Text", "threshold": -.1}), ("textrank", {"text": "Hi. "*257}),
            ("textrank", {"text": "Hi "*8193}), ("compress", {"text": "Text", "budget": True}),
            ("compress", {"text": "Text", "budget": 0}), ("focused_digest", {"documents": [], "query": "ice"}),
            ("focused_digest", {"documents": ["Text"], "query": "the"}),
            ("luhn_passages", {"text": "Text", "max_gap": 100}), ("keyword_graph", {"text": "the"}),
            ("verify_citations", {"documents": [""], "citations": [dict(source=False, start=0, end=1, text="a")]}),
            ("entity_links", {"documents": ["York "*513], "entities": {"York": []}}),
            ("entity_links", {"documents": ["Text"], "entities": {"Name": [3]}}),
            ("rouge", {"summary": "x "*2000, "reference": "x "*2000})]:
            with self.subTest(name=name), self.assertRaises(Refused):
                op = TOOLS["knowledge."+name]
                op.execute(op.validate(args), None)
