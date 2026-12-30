"""Offline forecast research using only supplied observations, no trading paths.

A route validates its inputs, yields at the plan boundary, then yields one result.
All indices are zero based. No call accepts expressions, URLs or file paths.
"""
import math
import random
from statistics import fmean

from .common import require, digest, encode

ROUTES = {}
NUM = dict(type="number", minimum=-1e10, maximum=1e10)
TIME = dict(type="integer", minimum=0, maximum=10**12)


def integer(low, high):
    return dict(type="integer", minimum=low, maximum=high)


def array(items, low=1, high=2048):
    return dict(type="array", items=items, minItems=low, maxItems=high)


def obj(**fields):
    return dict(type="object", additionalProperties=False, properties=fields,
                required=sorted(fields))


def validate(schema, value):
    kind = schema["type"]
    if kind == "object":
        require(type(value) is dict and value.keys() == schema["properties"].keys(),
                "supply exactly the specified fields")
        for k, v in value.items():
            validate(schema["properties"][k], v)
    elif kind == "array":
        require(type(value) is list and schema["minItems"] <= len(value) <= schema["maxItems"],
                "array length outside allowed range")
        for v in value:
            validate(schema["items"], v)
    else:
        require(type(value) is int or (kind == "number" and type(value) is float),
                "expected a number of the specified type")
        require(schema["minimum"] <= value <= schema["maximum"], "number outside allowed range")


def route(name, fields, example, outputs):
    def register(fn):
        key = "research." + name
        require(key not in ROUTES)
        ROUTES[key] = (dict(route=key, kind="local_compute", description=fn.__doc__,
                            input_schema=fields, example_arguments=example, outputs=outputs.split(),
                            permission="offline_research"), fn)
        return fn
    return register


def run(name, arguments, mode="plan"):
    require(name in ROUTES and mode in ("plan", "execute"), "unknown route or mode")
    desc, fn = ROUTES[name]
    validate(desc["input_schema"], arguments)
    gen = fn(**arguments)
    require(next(gen) is None, "invalid validation boundary")
    out = dict(route=name, mode=mode, route_kind="local_compute", attempted=False,
               status="READY_TO_TEST", trading_authorized=False, paid_call_authorized=False,
               production_write_authorized=False, input_sha256=digest(arguments),
               contract_sha256=digest(desc))
    if mode == "execute":
        result = next(gen)
        require(set(result) == set(desc["outputs"]) and len(encode(result)) <= 1_500_000,
                "invalid or oversized result")
        out.update(status="EXECUTED", attempted=True, result=result, result_sha256=digest(result))
    return out


def aligned(*columns):
    require(len({len(v) for v in columns}) == 1, "align columns in chronological order")


def increasing(values):
    require(all(a < b for a, b in zip(values, values[1:])), "expected strictly increasing times")


@route("vintages", obj(releases=array(obj(period=TIME, known_at=TIME, value=NUM)),
                       cutoffs=array(TIME, high=256)),
       dict(releases=[dict(period=1, known_at=2, value=5), dict(period=1, known_at=4, value=7),
                      dict(period=2, known_at=3, value=8)], cutoffs=[1, 2, 3, 4]),
       "periods cutoffs snapshots release_times")
def vintages(releases, cutoffs):
    """Reconstruct point-in-time panels from publication dates and revisions without lookahead."""
    increasing(cutoffs)
    keys = {(r["period"], r["known_at"]) for r in releases}
    require(len(keys) == len(releases) and all(t >= p for p, t in keys),
            "duplicate revision or publication before period")
    periods = sorted({p for p, _ in keys})
    require(len(periods)*len(cutoffs) <= 32000, "panel too large")
    yield
    by_time = sorted(releases, key=lambda r: r["known_at"])
    values, stamps, snapshots, times = {}, {}, [], []
    i = 0
    for t in cutoffs:
        while i < len(by_time) and by_time[i]["known_at"] <= t:
            r = by_time[i]
            values[r["period"]] = r["value"]
            stamps[r["period"]] = r["known_at"]
            i += 1
        snapshots.append([values.get(p) for p in periods])
        times.append([stamps.get(p) for p in periods])
    yield dict(periods=periods, cutoffs=cutoffs, snapshots=snapshots, release_times=times)


@route("purged_folds", obj(origins=array(TIME), label_known=array(TIME), warmup=integer(1, 2047),
                            window=integer(1, 2047), gap=integer(0, 10**9)),
       dict(origins=[0,1,2,3,4,5,6,7], label_known=[1,5,3,4,5,7,7,8], warmup=4, window=2, gap=0),
       "folds omitted_warmup")
def purged_folds(origins, label_known, warmup, window, gap):
    """Build walk-forward validation folds, purging delayed labels and applying a time gap."""
    aligned(origins, label_known)
    increasing(origins)
    require(all(a <= b for a, b in zip(origins, label_known)), "label arrives before origin")
    n = len(origins)
    require(warmup < n and math.ceil((n-warmup)/window)*n <= 100000, "invalid or excessive fold count")
    require(min(label_known[:warmup]) < origins[warmup]-gap, "no usable training labels")
    yield
    folds = []
    for i in range(warmup, n, window):
        before = origins[i]-gap
        allowed = [j for j in range(i) if label_known[j] < before]
        folds.append(dict(train=allowed, purged=[j for j in range(i) if label_known[j] >= before],
                          test=list(range(i, min(n, i+window))), strictly_before=before))
    yield dict(folds=folds, omitted_warmup=warmup)


@route("event_overlap", obj(start=array(TIME), end=array(TIME)),
       dict(start=[0, 1, 4], end=[2, 3, 5]), "uniqueness equivalent_events active_duration peak")
def event_overlap(start, end):
    """Measure concurrent observations and time-weighted uniqueness of half-open event intervals."""
    aligned(start, end)
    require(all(a < b for a, b in zip(start, end)), "intervals must have positive duration")
    yield
    changes = {}
    for a, b in zip(start, end):
        changes[a] = changes.get(a, 0)+1
        changes[b] = changes.get(b, 0)-1
    # Sweep both endpoints. Each active event receives 1/concurrency of a time unit.
    clock = sorted(changes)
    integral = {clock[0]: 0.0}
    count = peak = total = 0
    for a, b in zip(clock, clock[1:]):
        count += changes[a]
        peak = max(peak, count)
        total += (b-a) if count else 0
        integral[b] = integral[a] + ((b-a)/count if count else 0)
    # Subtracting large prefix integrals can erase a short late interval.
    # Re-sum those intervals directly if their duration is tiny relative to the prefix.
    unique = []
    for a, b in zip(start, end):
        share = integral[b]-integral[a]
        if share < 1e-6*integral[b]:
            active = 0
            pieces = []
            for x, y in zip(clock, clock[1:]):
                active += changes[x]
                if x >= b:
                    break
                if x >= a:
                    pieces.append((y-x)/active)
            share = math.fsum(pieces)
        unique.append(min(1, share/(b-a)))
    yield dict(uniqueness=unique, equivalent_events=math.fsum(unique), active_duration=total, peak=peak)


SERIES = array(NUM, 4, 1024)
PANEL = array(SERIES, 2, 16)
SAMPLE = dict(actual=[2,4,6,4,3,2,4,8], predictions=[[1,3,5,4,4,3,5,6],[3,6,6,5,3,4,3,7]])
RESAMPLE = dict(block=integer(1,512), draws=integer(100,5000), seed=integer(0,2**32-1))
BOOT = dict(block=2, draws=500, seed=42)


def budget(n, m, block, draws):
    require(2*block <= n, "need at least two complete blocks")
    require(n*m*draws <= 4_000_000, "reduce draws, models or observations")


def blocks(n, block, draws, seed):
    rng = random.Random(seed)
    for _ in range(draws):
        picked = []
        while len(picked) < n:
            j = rng.randrange(n)
            picked.extend((j+k) % n for k in range(block))
        yield picked[:n]


def gain(actual, baseline, pred):
    return [abs(y-b)-abs(y-p) for y, b, p in zip(actual, baseline, pred)]


@route("block_gain", obj(actual=SERIES, baseline=SERIES, candidate=SERIES, **RESAMPLE),
       dict(actual=SAMPLE["actual"], baseline=SAMPLE["predictions"][1],
            candidate=SAMPLE["predictions"][0], **BOOT), "mae_gain percentile_95 draws block")
def block_gain(actual, baseline, candidate, block, draws, seed):
    """Estimate a paired MAE improvement interval with a circular moving-block bootstrap."""
    aligned(actual, baseline, candidate)
    n = len(actual)
    budget(n, 1, block, draws)
    yield
    g = gain(actual, baseline, candidate)
    sampled = sorted(fmean(g[j] for j in picks) for picks in blocks(n, block, draws, seed))
    yield dict(mae_gain=fmean(g), percentile_95=[sampled[math.ceil(draws*p)-1] for p in (.025, .975)],
               draws=draws, block=block)


@route("reality_check", obj(actual=SERIES, baseline=SERIES, predictions=PANEL, **RESAMPLE),
       dict(**SAMPLE, baseline=[1,2,4,6,4,3,2,4], **BOOT),
       "gains best_indices max_positive_gain adjusted_p draws block")
def reality_check(actual, baseline, predictions, block, draws, seed):
    """Test the best MAE gain after model selection using a centered joint block resample."""
    aligned(actual, baseline, *predictions)
    n = len(actual)
    budget(n, len(predictions), block, draws)
    yield
    panel = [gain(actual, baseline, p) for p in predictions]
    means = list(map(fmean, panel))
    best = max(means)
    statistic = max(0, best)
    centered = [[v-mu for v in row] for row, mu in zip(panel, means)]
    exceed = 0
    for picks in blocks(n, block, draws, seed):
        null = max(fmean(row[j] for j in picks) for row in centered)
        exceed += max(0, null) >= statistic
    yield dict(gains=means, best_indices=[i for i, v in enumerate(means) if v == best],
               max_positive_gain=statistic, adjusted_p=(1+exceed)/(1+draws), draws=draws, block=block)


@route("delayed_pool", obj(actual=SERIES, predictions=PANEL, delay=integer(1,1024),
                           rate=dict(type="number",minimum=1e-8, maximum=100)),
       dict(**SAMPLE, delay=2, rate=.5), "pooled weights last_visible mae")
def delayed_pool(actual, predictions, delay, rate):
    """Combine forecast experts with exponential absolute-loss weights and delayed feedback."""
    aligned(actual, *predictions)
    require(delay < len(actual), "delay exceeds available history")
    yield
    weights, pooled = [], []
    losses = [0.0]*len(predictions)
    for t in range(len(actual)):
        i = t-delay
        if i >= 0:
            for j, row in enumerate(predictions):
                losses[j] += abs(row[i]-actual[i])
        base = min(losses)
        raw = [math.exp(-rate*(v-base)) for v in losses]
        denom = math.fsum(raw)
        w = [v/denom for v in raw]
        weights.append(w)
        pooled.append(math.fsum(row[t]*v for row, v in zip(predictions, w)))
    yield dict(pooled=pooled, weights=weights, last_visible=[t-delay if t>=delay else None for t in range(len(actual))],
               mae=fmean(abs(y-p) for y, p in zip(actual, pooled)))


def loglike(zero, one, p=None):
    if zero+one == 0:
        return 0.0
    if p is None:
        p = one/(zero+one)
    return (zero*math.log1p(-p) if zero else 0) + (one*math.log(p) if one else 0)


@route("breach_clusters", obj(misses=array(integer(0,1), 4), nominal=dict(type="number",minimum=.001,maximum=.999)),
       dict(misses=[0,0,0,1,1,0,0,0,0,0,1,1,0],nominal=.1),
       "transitions observed lr_frequency lr_independence lr_joint sparse")
def breach_clusters(misses, nominal):
    """Diagnose prediction interval misses with frequency and Markov independence likelihood ratios."""
    yield
    counts = [[0,0],[0,0]]
    for a, b in zip(misses, misses[1:]):
        counts[a][b] += 1
    m = sum(misses)
    n = len(misses)
    freq = max(0.0, 2*(loglike(n-m, m)-loglike(n-m, m, nominal)))
    marginal = loglike(*[sum(col) for col in zip(*counts)])
    ind = max(0.0, 2*(sum(loglike(*row) for row in counts)-marginal))
    sparse = min(min(row) for row in counts) < 5
    yield dict(transitions=counts, observed=m/n, lr_frequency=freq, lr_independence=ind,
               lr_joint=freq+ind, sparse=sparse)


@route("revision_impact", obj(first=SERIES, final=SERIES, baseline=SERIES, candidate=SERIES),
       dict(first=SAMPLE["actual"], final=[3,5,6,6,3,4,4,7],
            baseline=SAMPLE["predictions"][0], candidate=SAMPLE["predictions"][1]),
       "first_gain final_gain winner_reversed changed_sign_at mean_revision mean_absolute_revision")
def revision_impact(first, final, baseline, candidate):
    """Measure how revised target observations change the comparison between two forecasts."""
    aligned(first, final, baseline, candidate)
    yield
    x = gain(first, baseline, candidate)
    y = gain(final, baseline, candidate)
    d = [b-a for a,b in zip(first, final)]
    yield dict(first_gain=fmean(x), final_gain=fmean(y), winner_reversed=fmean(x)*fmean(y)<0,
               changed_sign_at=[i for i,(a,b) in enumerate(zip(x,y)) if a*b < 0],
               mean_revision=fmean(d), mean_absolute_revision=fmean(map(abs,d)))


@route("window_stack", obj(actual=SERIES, baseline=SERIES, predictions=PANEL, delay=integer(1,1024),
                           window=integer(3,256), penalty=dict(type="number",minimum=0,maximum=100)),
       dict(**SAMPLE, baseline=[1,2,4,6,4,3,2,4], delay=1, window=4, penalty=.5),
       "pooled specialist blend training_ranges mae")
def window_stack(actual, baseline, predictions, delay, window, penalty):
    """Fit a rolling shrinkage blend of a reference forecast and one expert on released labels."""
    aligned(actual, baseline, *predictions)
    require(delay+window <= len(actual), "need one complete released training window")
    require(len(actual)*window*len(predictions)<=2_000_000, "reduce training window or panel size")
    yield
    pooled, selected, weights, history = [], [], [], []
    for t, anchor in enumerate(baseline):
        end = t-delay+1
        start = end-window
        best, weight, chosen = 0.0, 0.0, None
        if start >= 0:
            # Minimize SSE + penalty * weight^2 * sum(delta^2) over convex blends.
            errors = [actual[i]-baseline[i] for i in range(start,end)]
            for j, row in enumerate(predictions):
                delta = [row[i]-baseline[i] for i in range(start,end)]
                norm = (1+penalty)*math.fsum(d*d for d in delta)
                cross = math.fsum(d*y for d,y in zip(delta,errors))
                if norm <= 0 or cross <= 0:
                    continue
                w = min(1.0,cross/norm)
                benefit = w*(2*cross-w*norm)
                if benefit > best:
                    best, weight, chosen = benefit, w, j
        pooled.append(anchor if chosen is None else (1-weight)*anchor + weight*predictions[chosen][t])
        selected.append(chosen)
        weights.append(weight)
        history.append([start,end] if start>=0 else None)
    yield dict(pooled=pooled, specialist=selected, blend=weights, training_ranges=history,
               mae=fmean(abs(v-p) for v,p in zip(actual,pooled)))
