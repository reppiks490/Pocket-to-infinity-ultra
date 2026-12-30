"""Offline feature preparation and model evaluation with explicit train/validation boundaries."""
from collections import Counter, defaultdict
from itertools import combinations_with_replacement
from math import cos, fsum, isfinite, pi, prod, sin
from statistics import median

from lab_core import require, tool


def _aligned(*arrays):
    require(arrays[0] and all(len(a) == len(arrays[0]) for a in arrays), "Supply nonempty arrays of equal length")


def _matrix(matrix, nullable=False):
    require(matrix and type(matrix[0]) is list and matrix[0], "Supply a nonempty matrix")
    width = len(matrix[0])
    require(all(type(r) is list and len(r) == width for r in matrix), "Use rectangular rows")
    if nullable:
        require(all(v is None or type(v) in (int, float) for r in matrix for v in r),
                "Matrix cells must be numbers or null")
    return width


@tool("features.group_folds", "Assign whole groups to cross-validation folds by descending group size and lowest current load",
      {"groups": ["x", "y", "x", "z", "y", "x"], "folds": 2},
      {"assignment": [0, 1, 0, 1, 1, 0], "sizes": [3, 3]})
def group_folds(groups: list[str], folds: int) -> dict:
    counts = Counter(groups)
    require(all(groups) and 2 <= folds <= len(counts), "Use at least two folds and at least one group per fold")
    sizes, chosen = [0]*folds, {}
    for key in sorted(counts, key=lambda k: (-counts[k], k)):
        i = min(range(folds), key=sizes.__getitem__)
        sizes[i] += counts[key]
        chosen[key] = i
    return {"assignment": [chosen[key] for key in groups], "sizes": sizes, "groups": chosen}


@tool("features.purged_split", "Construct chronological train and validation indices, purging labels realized on or after the validation gap",
      {"origins": [0, 2, 4, 6, 8], "label_times": [1, 5, 6, 8, 9], "start": 6, "end": 8, "gap": 1},
      {"train": [0], "purged": [1, 2], "validation": [3], "future": [4]})
def purged_split(origins: list[int], label_times: list[int], start: int, end: int, gap: int = 0) -> dict:
    _aligned(origins, label_times)
    require(start < end and gap >= 0 and all(t <= u for t, u in zip(origins, label_times)),
            "Use positive validation range, nonnegative gap and labels at or after origins")
    groups = {"train": [], "purged": [], "validation": [], "future": []}
    for i, (t, u) in enumerate(zip(origins, label_times)):
        if t < start:
            key = "train" if u < start-gap else "purged"
        else:
            key = "validation" if t < end else "future"
        groups[key].append(i)
    return groups


@tool("features.availability", "Detect time leakage when per-feature availability timestamps exceed the row prediction cutoff",
      {"cutoff": [10, 20], "available": [[5, 10], [22, None]]},
      {"leaks": [[1, 0, 2]], "unknown": [[1, 1]], "clean": [0]})
def availability(cutoff: list[int], available: list) -> dict:
    _aligned(cutoff, available)
    _matrix(available, nullable=True)
    leaks, unknown, clean = [], [], []
    for i, (limit, row) in enumerate(zip(cutoff, available)):
        valid = True
        for j, t in enumerate(row):
            require(t is None or type(t) is int, "Use integer availability times or null")
            if t is None:
                unknown.append([i, j])
                valid = False
            elif t > limit:
                leaks.append([i, j, t-limit])
                valid = False
        if valid:
            clean.append(i)
    require(max(len(leaks), len(unknown)) <= 512, "Over 512 issues per kind")
    return {"leaks": leaks, "unknown": unknown, "clean": clean}


@tool("features.median_indicators", "Fit column medians only on training rows and append per-column missingness flags to transformed observations",
      {"train": [[1, 3], [5, None]], "observations": [[None, 10], [4, None]]},
      {"medians": [3, 3], "matrix": [[3, 10, 1, 0], [4, 3, 0, 1]]})
def median_indicators(train: list, observations: list) -> dict:
    width = _matrix(train, nullable=True)
    require(_matrix(observations, nullable=True) == width <= 256, "Supply matching matrices up to 256 columns")
    medians = []
    for column in zip(*train):
        seen = [x for x in column if x is not None]
        require(seen, "Training column has no observed value")
        medians.append(median(seen))
    return {"medians": medians, "matrix": [[m if x is None else x for x, m in zip(r, medians)]+
                                            [int(x is None) for x in r] for r in observations]}


def _quantile(values, p):
    x = (len(values)-1)*p
    lo = int(x)
    return values[lo]+(values[min(lo+1, len(values)-1)]-values[lo])*(x-lo)


@tool("features.robust_scale", "Fit train-only column medians and linearly interpolated IQR scales with unit fallback on zero IQR",
      {"train": [[1, 4], [3, 4], [5, 4]], "observations": [[7, 3]]},
      {"centers": [3, 4], "scales": [2, 1], "constantIqr": [1], "matrix": [[2, -1]]})
def robust_scale(train: list[list[float]], observations: list[list[float]]) -> dict:
    require(_matrix(train) == _matrix(observations), "Use matching matrix widths")
    centers, scales, fallback = [], [], []
    for i, column in enumerate(zip(*train)):
        ordered = sorted(column)
        centers.append(median(ordered))
        iqr = _quantile(ordered, .75)-_quantile(ordered, .25)
        if iqr == 0:
            fallback.append(i)
        scales.append(iqr or 1)
    result = [[(x-m)/s for x, m, s in zip(r, centers, scales)] for r in observations]
    require(all(isfinite(x) for row in result for x in row), "Input scale too small")
    return {"centers": centers, "scales": scales, "constantIqr": fallback, "matrix": result}


@tool("features.polynomial", "Expand numeric rows into all monomials up to degree three with factor index lists and no intercept",
      {"matrix": [[2, 3]], "degree": 2}, {"matrix": [[2, 3, 4, 6, 9]], "terms": [[0], [1], [0, 0], [0, 1], [1, 1]]})
def polynomial(matrix: list[list[float]], degree: int = 2) -> dict:
    width = _matrix(matrix)
    require(2 <= degree <= 3 and width <= 30, "Choose degree 2 or 3 with at most 30 input columns")
    terms = [list(term) for d in range(1, degree+1) for term in combinations_with_replacement(range(width), d)]
    require(len(terms) <= 512 and len(matrix)*len(terms) <= 4096, "Over 512 features or 4096 result cells")
    return {"terms": terms, "matrix": [[prod(r[j] for j in term) for term in terms] for r in matrix]}


@tool("features.sequence_windows", "Transform a time series into past-only lag feature rows and aligned future targets at a chosen horizon",
      {"values": [1, 2, 4, 8, 16, 32], "lags": [1, 3], "horizon": 2},
      {"matrix": [[4, 1], [8, 2]], "targets": [16, 32], "targetIndices": [4, 5]})
def sequence_windows(values: list[float], lags: list[int], horizon: int = 1) -> dict:
    require(lags and min(lags) >= 1 and len(lags) == len(set(lags)) and horizon >= 1,
            "Use distinct positive lags and a positive horizon")
    targets = list(range(max(lags)+horizon-1, len(values)))
    require(targets and len(targets)*len(lags) <= 4096, "Need 1 to 4096 feature cells")
    return {"matrix": [[values[t-horizon+1-lag] for lag in lags] for t in targets],
            "targets": [values[t] for t in targets], "targetIndices": targets}


@tool("features.crossfit_mean", "Encode each category using targets from other folds only, with a training-only smoothed global prior",
      {"categories": ["x", "y", "x", "x"], "targets": [5, 10, 0, 2], "folds": [0, 0, 1, 1], "weight": 0},
      {"encoded": [1, 1, 5, 5], "unseen": [1]})
def crossfit_mean(categories: list[str], targets: list[float], folds: list[int], weight: float = 1) -> dict:
    _aligned(categories, targets, folds)
    require(len(set(folds)) >= 2 and weight >= 0, "Use two or more folds and nonnegative smoothing")
    encoded, unseen = [0.]*len(folds), []
    for k in sorted(set(folds)):
        outside = [i for i, fold in enumerate(folds) if fold != k]
        mean = fsum(targets[i] for i in outside)/len(outside)
        values = defaultdict(list)
        for i in outside:
            values[categories[i]].append(targets[i])
        for i, fold in enumerate(folds):
            if fold == k:
                matching = values[categories[i]]
                if not matching:
                    unseen.append(i)
                encoded[i] = (fsum(matching)+weight*mean)/(len(matching)+weight) if matching else mean
    return {"encoded": encoded, "unseen": sorted(unseen)}


@tool("features.rare_levels", "Pool rare training categories and distinguish previously unseen labels when applying an encoding",
      {"train": ["a", "a", "b"], "values": ["c", "b", "a", "b"], "minimum": 2},
      {"levels": ["a"], "codes": [-2, -1, 0, -1], "unseen": [0], "rare": [1, 3]})
def rare_levels(train: list[str], values: list[str], minimum: int) -> dict:
    require(train and 1 <= minimum <= len(train), "Use a valid minimum training count")
    freq = Counter(train)
    levels = sorted(k for k, count in freq.items() if count >= minimum)
    indices = {k: i for i, k in enumerate(levels)}
    codes = [indices.get(k, -1 if k in freq else -2) for k in values]
    return {"levels": levels, "codes": codes, "unseen": [i for i, code in enumerate(codes) if code == -2],
            "rare": [i for i, code in enumerate(codes) if code == -1]}


@tool("features.cyclic", "Map periodic values such as hours of day to paired sine and cosine features at a chosen origin",
      {"values": [0, 24, 6], "period": 24}, {"sine": [0, 0, 1]})
def cyclic(values: list[float], period: float, origin: float = 0) -> dict:
    require(values and period >= 1e-9, "Use observations and a period of at least 1e-9")
    angles = [2*pi*(((x-origin) % period)/period) for x in values]
    return {"sine": [sin(t) for t in angles], "cosine": [cos(t) for t in angles]}


@tool("features.class_weights", "Compute inverse class frequency sample weights normalized to unit average for balanced supervised training",
      {"labels": ["red", "red", "red", "blue"]}, {"weights": {"red": 0.6666666666666666, "blue": 2}})
def class_weights(labels: list[str]) -> dict:
    counts = Counter(labels)
    require(len(counts) >= 2, "Supply two or more observed classes")
    weights = {k: len(labels)/(len(counts)*v) for k, v in counts.items()}
    return {"weights": weights, "sampleWeights": [weights[k] for k in labels], "classes": len(counts)}


@tool("features.sparse_rows", "Convert dense feature rows to zero-based compressed sparse row arrays and report density",
      {"matrix": [[0, 1], [0, 0], [3, 4]]},
      {"indptr": [0, 1, 1, 3], "indices": [1, 0, 1], "data": [1, 3, 4], "density": .5})
def sparse_rows(matrix: list[list[float]]) -> dict:
    width = _matrix(matrix)
    require(len(matrix) <= 511, "At most 511 rows")
    indptr, indices, data = [0], [], []
    for row in matrix:
        for j, value in enumerate(row):
            if value:
                indices.append(j)
                data.append(value)
        indptr.append(len(indices))
    require(len(data) <= 512, "At most 512 nonzero entries")
    return {"indptr": indptr, "indices": indices, "data": data,
            "shape": [len(matrix), width], "density": len(data)/(len(matrix)*width)}


def _binary(labels, scores):
    _aligned(labels, scores)
    require(set(labels) <= {0, 1}, "Use binary labels 0 and 1")


@tool("evaluate.cost_threshold", "Minimize empirical binary misclassification cost over score cutoffs with ties kept together, preferring fewer alerts",
      {"labels": [1, 0, 1, 0], "scores": [.8, .6, .5, .3], "false_negative": 3},
      {"threshold": .5, "falsePositives": 1, "falseNegatives": 0, "cost": 1})
def cost_threshold(labels: list[int], scores: list[float], false_positive: float = 1,
                   false_negative: float = 1) -> dict:
    _binary(labels, scores)
    require(min(false_positive, false_negative) >= 0 and max(false_positive, false_negative) > 0,
            "Use nonnegative costs, at least one positive")
    groups = defaultdict(Counter)
    for label, score in zip(labels, scores):
        groups[score][label] += 1
    fp, fn = 0, sum(labels)
    best = (fn*false_negative, None, fp, fn)
    for cutoff in sorted(groups, reverse=True):
        fp += groups[cutoff][0]
        fn -= groups[cutoff][1]
        cost = fp*false_positive+fn*false_negative
        if cost < best[0]:
            best = (cost, cutoff, fp, fn)
    cost, threshold, fp, fn = best
    return {"threshold": threshold, "rule": "none" if threshold is None else "score >= threshold",
            "falsePositives": fp, "falseNegatives": fn, "cost": cost, "alerts": sum(labels)-fn+fp}


@tool("evaluate.multilabel", "Evaluate set-valued predictions by subset accuracy, example Jaccard and pooled micro F1",
      {"truth": [["a", "b"], [], ["b"]], "predicted": [["a"], [], ["a"]]},
      {"subsetAccuracy": 0.3333333333333333, "meanJaccard": .5, "microF1": .4})
def multilabel(truth: list, predicted: list) -> dict:
    _aligned(truth, predicted)
    require(all(type(row) is list and all(type(x) is str and x for x in row) and len(set(row)) == len(row)
                for row in truth+predicted), "Use arrays of unique nonempty labels per example")
    hit = fp = fn = exact = 0
    similarities = []
    for a, b in zip(map(set, truth), map(set, predicted)):
        hit += len(a & b)
        fp += len(b-a)
        fn += len(a-b)
        exact += a == b
        similarities.append(len(a & b)/len(a | b) if a or b else 1)
    return {"subsetAccuracy": exact/len(truth), "meanJaccard": fsum(similarities)/len(truth),
            "microF1": 2*hit/(2*hit+fp+fn) if hit+fp+fn else 1, "tp": hit, "fp": fp, "fn": fn}


@tool("evaluate.ablation", "Rank feature removals by paired increases in held-out loss, with improved and worsened example counts",
      {"full": [2, 1, 1], "removed": {"a": [4, 2, 1], "b": [1, 2, 1]}},
      {"ranked": ["a", "b"], "meanIncrease": [1, 0], "worse": [2, 1], "better": [0, 1]})
def ablation(full: list[float], removed: dict) -> dict:
    require(full and removed and all(type(row) is list and len(row) == len(full) and
                                     all(type(v) in (int, float) for v in row) for row in removed.values()),
            "Supply baseline losses and one aligned loss array per ablation")
    delta = {name: [x-y for x, y in zip(row, full)] for name, row in removed.items()}
    means = {name: fsum(v)/len(v) for name, v in delta.items()}
    order = sorted(means, key=lambda name: (-means[name], name))
    return {"ranked": order, "meanIncrease": [means[k] for k in order],
            "worse": [sum(x > 0 for x in delta[k]) for k in order],
            "better": [sum(x < 0 for x in delta[k]) for k in order]}


@tool("evaluate.early_stopping", "Replay validation loss early stopping with patience and strict minimum improvement, reporting one-based best and stop epochs",
      {"losses": [.8, .6, .59, .61, .4], "patience": 2, "min_delta": .02},
      {"bestEpoch": 2, "stopEpoch": 4, "bestLoss": .6})
def early_stopping(losses: list[float], patience: int, min_delta: float = 0) -> dict:
    require(losses and patience >= 1 and min_delta >= 0, "Supply losses, positive patience and nonnegative minimum improvement")
    best, stop = 0, None
    for i in range(1, len(losses)):
        if losses[i] < losses[best]-min_delta:
            best = i
        if i-best >= patience:
            stop = i+1
            break
    return {"bestEpoch": best+1, "bestLoss": losses[best], "stopEpoch": stop,
            "unusedEpochs": 0 if stop is None else len(losses)-stop}


@tool("evaluate.lift", "Calculate top-k positive capture and lift over random selection with fractional allocation across cutoff score ties",
      {"labels": [1, 1, 0, 0], "scores": [7, 6, 6, 2], "k": 2},
      {"expectedHits": 1.5, "gain": .75, "lift": 1.5})
def lift(labels: list[int], scores: list[float], k: int) -> dict:
    _binary(labels, scores)
    total = sum(labels)
    require(1 <= k <= len(labels) and total > 0, "Use a valid count and at least one positive label")
    cutoff = sorted(scores, reverse=True)[k-1]
    above = [y for x, y in zip(scores, labels) if x > cutoff]
    tied = [y for x, y in zip(scores, labels) if x == cutoff]
    share = (k-len(above))/len(tied)
    hits = sum(above)+share*sum(tied)
    return {"threshold": cutoff, "tieShare": share, "expectedHits": hits, "gain": hits/total,
            "lift": (hits/k)/(total/len(labels))}


@tool("evaluate.prior_shift", "Reweight binary posteriors for a changed positive class prevalence assuming stable class-conditional distributions",
      {"probabilities": [0, .5, 1], "source_prior": .5, "target_prior": .25},
      {"adjusted": [0, .25, 1]})
def prior_shift(probabilities: list[float], source_prior: float, target_prior: float) -> dict:
    require(probabilities and all(0 <= p <= 1 for p in probabilities) and
            all(1e-9 <= p <= 1-1e-9 for p in (source_prior, target_prior)),
            "Use valid probabilities and priors at least 1e-9 from 0 and 1")
    factor = target_prior*(1-source_prior)/(source_prior*(1-target_prior))
    adjusted = [factor*p/(factor*p+(1-p)) for p in probabilities]
    return {"adjusted": adjusted, "oddsMultiplier": factor}
