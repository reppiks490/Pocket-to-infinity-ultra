#!/usr/bin/env python3
"""Run offline, independent sample comparisons for Pocket's REA and learning routes.

Run `python3 scripts/check-reference.py` from a development environment with
NumPy, pandas, SciPy and scikit-learn. The portable runtime needs none of
these dependencies. This script imports implementations through the registry,
runs their validators and handlers, and compares selected outputs against
locally installed libraries, independent formulas or fixed examples. It never
downloads upstream code or data.

The sample domain is intentional. Inputs have finite, well-scaled values.
Quantile samples are distinct. pandas.qcut may round an exact sample
boundary down by a few ULPs. We check its returned edges and verify
right-closed codes from integer ranks, recording every difference with
pandas label assignments in the report. LOF and linkage data have no ties.
K-means uses common initial centers. Logistic regression comparisons use
a strongly regularized problem and enough iterations to approach a stationary
point. The tests do not cover full upstream APIs, all tie or error policies,
or equivalence to a pinned upstream release.

The compact report is written to build-galaxy/evidence/reference.json.
A mismatched result, newly untested binding or new learn.* entry fails the run.
"""

import json
import math
import os
from pathlib import Path
import platform
import sys

# Small test matrices. Keep parallel linear algebra deterministic on CI.
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
import pandas as pd
import scipy
from scipy.cluster.hierarchy import linkage
from scipy.optimize import root
from scipy.spatial.distance import cdist
from scipy.special import expit
from scipy.stats import entropy
import sklearn
from sklearn import metrics
from sklearn.cluster import DBSCAN, KMeans
from sklearn.linear_model import Ridge
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier, LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

try:
    from numpy.lib._histograms_impl import _hist_bin_fd, _hist_bin_scott
except ImportError:  # NumPy 1.x
    from numpy.lib.histograms import _hist_bin_fd, _hist_bin_scott

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "execution-bridge"))
import lab_learning
import lab_operations
from lab_core import TOOLS

SEEDS = {"rea": 720143, "learning": 720149}
ATOL, RTOL = 1e-9, 1e-8
REPORT = ROOT / "build-galaxy/evidence/reference.json"
RESULTS = {}
FAILURES = []
QCUT = dict(samples=0, differing_samples=0, differing_labels=0, labels_compared=0,
            max_boundary_error=0.0, examples=[])


def plain(value):
    return value.tolist() if isinstance(value, (np.ndarray, np.generic)) else value


def check(name, source, inputs, **expected):
    """Compare named fields. Discrete labels, indices and strings must match exactly."""
    row = RESULTS.setdefault(name, dict(reference=source, cases=0, passed=0, fields=sorted(expected),
                                        max_abs_error=0.0))
    row["cases"] += 1
    assert row["reference"] == source and row["fields"] == sorted(expected) and expected
    try:
        operation = TOOLS[name]
        args = operation.validate({k: plain(v) for k, v in inputs.items()})
        actual = operation.execute(args, None)
        for key, target in expected.items():
            a, b = np.asarray(actual[key]), np.asarray(target)
            if a.shape != b.shape:
                raise AssertionError(f"{key} shape {a.shape} vs {b.shape}")
            if b.dtype.kind in "USOibBu":
                if not np.array_equal(a, b):
                    raise AssertionError(f"{key} discrete mismatch")
            else:
                diff = float(np.max(np.abs(a-b), initial=0))
                if not math.isfinite(diff):
                    raise AssertionError(f"{key} non-finite difference")
                row["max_abs_error"] = max(row["max_abs_error"], diff)
                if not np.allclose(a, b, atol=ATOL, rtol=RTOL):
                    raise AssertionError(f"{key} maximum absolute error {diff:.12g}")
    except Exception as exc:
        FAILURES.append(dict(route=name, case=row["cases"], error=f"{type(exc).__name__}: {exc}"[:220]))
    else:
        row["passed"] += 1


def compare_quantiles(x, bins):
    """An edge at sample rank r belongs to the band ending there.

    For distinct inputs, a sample in sorted zero-based position r has
    code max(0, ceil(r * bins / (n - 1)) - 1). Compute with integers so a
    tiny downward perturbation of a floating edge cannot change a label.
    """
    codes, edges = pd.qcut(x, bins, labels=False, retbins=True)
    ranks = np.argsort(np.argsort(x))
    exact = np.maximum(0, (ranks*bins-1)//(len(x)-1))
    differences = np.flatnonzero(exact != codes)
    QCUT["samples"] += 1
    QCUT["labels_compared"] += len(x)
    QCUT["differing_samples"] += int(bool(len(differences)))
    QCUT["differing_labels"] += len(differences)
    for j in differences:
        edge = edges[exact[j]+1]
        delta = abs(float(edge-x[j]))
        QCUT["max_boundary_error"] = max(QCUT["max_boundary_error"], delta)
        if len(QCUT["examples"]) < 3:
            QCUT["examples"].append(dict(n=len(x), bins=bins, rank=int(ranks[j]), value=float(x[j]),
                                         edge=float(edge), rank_code=int(exact[j]), pandas_code=int(codes[j])))
        on_edge = (ranks[j]*bins) % (len(x)-1) == 0
        if not (on_edge and codes[j] == exact[j]+1 and edge < x[j] and delta < ATOL):
            FAILURES.append(dict(route="distribution.quantile_cut", case=QCUT["samples"],
                                 error="Unexpected difference between exact ranks and pandas.qcut"))
    check("distribution.quantile_cut", "pandas.qcut edges and exact right-closed rank codes",
          dict(values=x, bins=bins), codes=exact, edges=edges)


def compare_rebuilds():
    rng = np.random.default_rng(SEEDS["rea"])
    for i in range(40):
        n = 21 + i
        labels = rng.integers(0, 2+i % 4, n)
        groups = rng.integers(0, 2+i % 5, n)
        if i == 0:
            labels = groups = np.zeros(n, dtype=int)
        elif i == 1:
            labels = groups = np.arange(n)
        elif i == 2:
            groups = 10-labels
        args = dict(labels=labels, groups=groups)
        check("ml.adjusted_rand", "sklearn.metrics.adjusted_rand_score", args,
              ari=metrics.adjusted_rand_score(labels, groups))
        h, c, v = metrics.homogeneity_completeness_v_measure(labels, groups)
        check("ml.v_measure", "sklearn.metrics.homogeneity_completeness_v_measure", args,
              homogeneity=h, completeness=c, v_measure=v)
        check("ml.fowlkes_mallows", "sklearn.metrics.fowlkes_mallows_score", args,
              score=metrics.fowlkes_mallows_score(labels, groups))
        x = rng.normal(0, 3.5, n)
        check("distribution.bin_widths", "numpy.lib histogram FD and Scott estimators", dict(values=x),
              scott=_hist_bin_scott(x, None), freedman_diaconis=_hist_bin_fd(x, None))
        p, q = rng.integers(0, 24, n), rng.uniform(0.1, 10, n)
        check("distribution.relative_entropy", "scipy.stats.entropy(base=2)", dict(observed=p, reference=q),
              bits=entropy(p, q, base=2))
        compare_quantiles(x, 2+i % 6)

        # Independent float64 references for Keras-inspired scalar metrics.
        y = rng.uniform(-10, 10, n)
        estimate = y+rng.standard_normal(n)
        residual = y-estimate
        if i == 0:
            residual = np.array([0., -1e6, 1e6])
        check("ml.log_cosh", "numpy.logaddexp identity", dict(actual=residual, predicted=np.zeros_like(residual)),
              loss=(np.logaddexp(residual, -residual)-np.log(2)).mean())
        check("ml.msle", "sklearn.metrics.mean_squared_log_error",
              dict(actual=abs(y), predicted=abs(estimate)), msle=metrics.mean_squared_log_error(abs(y), abs(estimate)))
        f = i % 5
        r2 = metrics.r2_score(y, estimate)
        check("ml.adjusted_r2", "sklearn.metrics.r2_score and residual degrees of freedom",
              dict(actual=y, predicted=estimate, features=f), r2=r2, adjusted_r2=1-(1-r2)*(n-1)/(n-1-f))

    # Regression: evaluating (15 / 22) * 22 in binary64 can return
    # 14.999999999999998, although 15 is exactly the 15th cut.
    compare_quantiles(np.arange(23), 22)
    cases = [
        ("__A__B___", False, "a__b"),
        ("Été à Zürich", False, "ete-a-zurich"),
        ("Кофе \t и  Чай", True, "кофе-и-чай"),
        (" - data / logs---2025 - ", False, "data-logs-2025"),
        ("Tom’s naïve résumé!", True, "toms-naïve-résumé"),
        ("東京--Osaka", False, "osaka"),
        ("東京--Osaka", True, "東京-osaka"),
        ("Ｐｏｃｋｅｔ ²", False, "pocket-2"),
        ("chapter_1.2", True, "chapter_12"),
        ("smile 🙂 marks", False, "smile-marks"),
        ("mañana à la carte", False, "manana-a-la-carte"),
        ("A___B   C", False, "a___b-c"),
    ]
    for title, allow_unicode, slug in cases:
        check("publishing.slug", "fixed hand-checked Unicode and ASCII examples",
              dict(title=title, unicode_letters=allow_unicode), slug=slug)


def logistic_reference(x, y, query, penalty):
    # Solve the stationary equations instead of replaying gradient descent.
    scaler = StandardScaler().fit(x)
    design = np.column_stack((np.ones(len(x)), scaler.transform(x)))
    design_q = np.column_stack((np.ones(len(query)), scaler.transform(query)))
    regularizer = penalty*np.eye(design.shape[1])
    regularizer[0, 0] = 0
    def gradient(w):
        return design.T @ (expit(design @ w)-y)/len(y) + regularizer @ w
    solved = root(gradient, np.zeros(design.shape[1]), tol=1e-12)
    assert np.max(np.abs(gradient(solved.x))) < 1e-11
    p = expit(design_q @ solved.x)
    return dict(probabilities=p, weights_with_bias=solved.x, labels=(p >= 0.5).astype(int),
                centres=scaler.mean_, scales=scaler.scale_)


def compare_learning():
    rng = np.random.default_rng(SEEDS["learning"])
    for i in range(20):
        n, d = 24+i, 2+i % 4
        x, query = rng.normal(size=(n, d)), rng.normal(size=(7, d))
        labels = rng.permutation(np.arange(n) % 3)
        args = dict(x=x, y=labels, query=query)
        k = 1+i % 7
        knn = KNeighborsClassifier(n_neighbors=k, algorithm="brute").fit(x, labels)
        check("learn.knn", "sklearn.neighbors.KNeighborsClassifier", dict(args, k=k),
              labels=knn.predict(query), support=knn.predict_proba(query).max(axis=1))
        smoothing = 0.0001
        bayes = GaussianNB(var_smoothing=smoothing/np.var(x, axis=0).max()).fit(x, labels)
        check("learn.naive_bayes", "sklearn.naive_bayes.GaussianNB with matched additive variance",
              dict(args, smoothing=smoothing), classes=bayes.classes_, labels=bayes.predict(query),
              probabilities=bayes.predict_proba(query))

        # Exact integer feature values and a unique best split. The order
        # of the informative column changes to exercise feature selection.
        integers = rng.permutation(np.arange(-n//2, -n//2+n))
        split_x = rng.integers(-8, 9, (n, d))
        split_x[:, i % d] = integers
        split_y = (integers >= i % 5-2).astype(int)
        if i % 2:
            # A mislabeled endpoint keeps the strongest split unique and
            # exercises nonzero weighted impurity.
            split_y[integers.argmin()] = 1
        tree = DecisionTreeClassifier(max_depth=1, random_state=SEEDS["learning"]).fit(split_x, split_y)
        weighted = np.average(tree.tree_.impurity[1:], weights=tree.tree_.n_node_samples[1:])
        check("learn.stump", "sklearn.tree.DecisionTreeClassifier(max_depth=1)",
              dict(x=split_x, y=split_y, query=query), feature=tree.tree_.feature[0],
              threshold=tree.tree_.threshold[0], labels=tree.predict(query), impurity=weighted)

        y = rng.normal(size=n)+x @ rng.normal(size=d)
        penalty = 0.25+i/10
        ridge = Ridge(alpha=penalty, solver="svd").fit(x, y)
        check("learn.ridge", "sklearn.linear_model.Ridge(solver=svd)", dict(args, y=y, penalty=penalty),
              coefficients=ridge.coef_, intercept=ridge.intercept_, predictions=ridge.predict(query))
        binary = (y > np.median(y)).astype(int)
        check("learn.logistic", "scipy.optimize.root on standardized L2 logistic score equations",
              dict(args, y=binary, penalty=0.25, iterations=500), **logistic_reference(x, binary, query, 0.25))

        # Choose common initial centers independently with SciPy distances.
        number = 2+i % 4
        cluster_x = x.copy()
        cluster_x[:, 0] += (np.arange(n) % number)*10
        indices = [0]
        while len(indices) < number:
            indices.append(cdist(cluster_x, cluster_x[indices]).min(axis=1).argmax())
        fitted = KMeans(n_clusters=number, init=cluster_x[indices], n_init=1,
                        algorithm="lloyd", tol=0, random_state=SEEDS["learning"]).fit(cluster_x)
        check("learn.kmeans", "sklearn.cluster.KMeans with matching farthest-first seeds",
              dict(x=cluster_x, k=number), labels=fitted.labels_, centres=fitted.cluster_centers_,
              inertia=fitted.inertia_, converged=True)
        db = DBSCAN(eps=1.25, min_samples=3, algorithm="brute").fit(cluster_x)
        check("learn.dbscan", "sklearn.cluster.DBSCAN", dict(x=cluster_x, radius=1.25, min_points=3),
              labels=db.labels_, core=db.core_sample_indices_, clusters=len(set(db.labels_)-{-1}),
              noise=(db.labels_ == -1).sum())
        clusters = fitted.labels_.copy()
        if i % 2:
            clusters[0] = number
        scores = metrics.silhouette_samples(cluster_x, clusters)
        check("learn.silhouette", "sklearn.metrics.silhouette_samples", dict(x=cluster_x, labels=clusters),
              scores=scores, mean=scores.mean())
        check("learn.hierarchy", "scipy.cluster.hierarchy.linkage(method=average)", dict(x=x),
              merges=linkage(x, method="average"))
        lof = LocalOutlierFactor(n_neighbors=k+1, algorithm="brute").fit(x)
        factors = -lof.negative_outlier_factor_
        check("learn.lof", "sklearn.neighbors.LocalOutlierFactor without tied distances", dict(x=x, k=k+1),
              scores=factors, top=factors.argmax())


def main():
    bindings = json.loads((ROOT / "portable/REA/source-bindings.json").read_text(encoding="utf-8"))
    rebuilt = {name for row in bindings.values() for name in row["bindings"]}
    learning = {name for name in TOOLS if name.startswith("learn.")}
    compare_rebuilds()
    compare_learning()
    missing = sorted((rebuilt | learning)-RESULTS.keys())
    unexpected = sorted(RESULTS.keys()-(rebuilt | learning))
    report = dict(
        scope="Selected output fields on deterministic samples. Local reference versions may differ from pinned source. No upstream API parity claim.",
        versions={"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                  "scikit-learn": sklearn.__version__, "pandas": pd.__version__},
        seeds=SEEDS, tolerance=dict(absolute=ATOL, relative=RTOL),
        rea_count=len(rebuilt), learning_count=len(learning), cases=sum(r["cases"] for r in RESULTS.values()),
        passed=sum(r["passed"] for r in RESULTS.values()), missing=missing, unexpected=unexpected,
        failures=FAILURES, operations=RESULTS, pandas_qcut_boundaries=QCUT,
        ok=bool(rebuilt and learning and not (FAILURES or missing or unexpected)),
    )
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps({key: val for key, val in report.items() if key != "operations"}, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
