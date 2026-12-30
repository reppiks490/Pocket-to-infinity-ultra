"""Independent small reference checks for preprocessing and evaluation."""
from itertools import product
import unittest

import lab_features
from lab_core import TOOLS
from pocket_executor import Refused, canonical


def run(name, **kwargs):
    op = TOOLS[name]
    return op.execute(op.validate(kwargs), None)


class TestFeatures(unittest.TestCase):
    def test_contracts(self):
        operations = [op for op in TOOLS.values() if op.fn.__module__ == "lab_features"]
        self.assertEqual(len(operations), 18)
        for op in operations:
            with self.subTest(route=op.name):
                args = op.validate(op.example)
                before = canonical(args)
                actual = op.execute(args, None)
                self.assertTrue(op.expected)
                for key, expected in op.expected.items():
                    self.assertEqual(actual[key], expected)
                self.assertEqual(before, canonical(args))
                with self.assertRaises(Refused):
                    op.validate({**args, "extraField": 1})

    def test_group_holdout(self):
        groups = list("aabbccddeeef")
        assigned = run("features.group_folds", groups=groups, folds=3)["assignment"]
        self.assertEqual(set(assigned), {0, 1, 2})
        for name in set(groups):
            self.assertEqual(len({fold for g, fold in zip(groups, assigned) if g == name}), 1)
        with self.assertRaises(Refused):
            run("features.group_folds", groups=["x", "x"], folds=2)
        split = run("features.purged_split", origins=[1, 3, 2, 4], label_times=[2, 4, 3, 5],
                    start=3, end=4)
        self.assertEqual(split, {"train": [0], "validation": [1], "purged": [2], "future": [3]})

    def test_no_target_leakage(self):
        folds = [2, 1, 2, 1, 3]
        targets = [1, 2, 3, 4, 5]
        kwargs = {"categories": list("baabc"), "folds": folds, "weight": .7}
        ref = run("features.crossfit_mean", targets=targets, **kwargs)["encoded"]
        for k in set(folds):
            edited = [t if f != k else t+1000 for f, t in zip(folds, targets)]
            result = run("features.crossfit_mean", targets=edited, **kwargs)["encoded"]
            for i, fold in enumerate(folds):
                if fold == k:
                    self.assertEqual(result[i], ref[i])
        with self.assertRaises(Refused):
            run("features.crossfit_mean", categories=["a", "b"], targets=[1, 2], folds=[0, 0])

    def test_columns(self):
        fit = run("features.median_indicators", train=[[1, 5], [None, 2]],
                  observations=[[None, None], [10**10, None]])
        self.assertEqual(fit["matrix"][0], [1, 3.5, 1, 1])
        self.assertEqual(fit["medians"], [1, 3.5])
        with self.assertRaises(Refused):
            run("features.median_indicators", train=[[None]], observations=[[9]])
        with self.assertRaises(Refused):
            run("features.polynomial", matrix=[[1]*20], degree=3)
        row = run("features.polynomial", matrix=[[2, -3]], degree=3)
        self.assertEqual(row["matrix"][0], [2, -3, 4, -6, 9, 8, -12, 18, -27])
        self.assertEqual(run("features.sparse_rows", matrix=[[0, 0], [0, 0]])["indptr"], [0, 0, 0])

    def test_threshold_against_enumeration(self):
        scores = [1., 2., 2., 4., 0.]
        for labels in product((0, 1), repeat=len(scores)):
            for fp, fn in [(1, 2), (3, 1), (1, 0), (0, 2)]:
                costs = []
                for threshold in set(scores+[5.]):
                    alerts = [x >= threshold for x in scores]
                    cost = sum(0 if p == y else fp if p else fn for p, y in zip(alerts, labels))
                    costs.append((cost, sum(alerts)))
                result = run("evaluate.cost_threshold", labels=list(labels), scores=scores,
                             false_positive=fp, false_negative=fn)
                self.assertEqual((result["cost"], result["alerts"]), min(costs))
                self.assertEqual(result["threshold"] is None, result["alerts"] == 0)

    def test_evaluation_extremes(self):
        self.assertEqual(run("evaluate.lift", scores=[1, 1, 1], labels=[0, 0, 1], k=1)["lift"], 1)
        self.assertEqual(run("evaluate.multilabel", truth=[[]], predicted=[[]])["microF1"], 1)
        self.assertEqual(run("evaluate.early_stopping", losses=[3, 3, 2], patience=1)["unusedEpochs"], 1)
        adjusted = run("evaluate.prior_shift", probabilities=[.2, .3, .65], source_prior=.3, target_prior=.7)
        recovered = run("evaluate.prior_shift", probabilities=adjusted["adjusted"], source_prior=.7, target_prior=.3)
        for a, b in zip(recovered["adjusted"], [.2, .3, .65]):
            self.assertAlmostEqual(a, b)
        with self.assertRaises(Refused):
            run("evaluate.multilabel", truth=[["x", "x"]], predicted=[[]])


if __name__ == "__main__":
    unittest.main()
