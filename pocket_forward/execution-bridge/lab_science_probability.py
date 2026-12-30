"""Bounded probability calculations on supplied distributions."""

from math import comb, erfc, exp, expm1, fsum, gamma, lgamma, log, log1p, sqrt
from statistics import NormalDist

from lab_core import require, tool


def _probs(p):
    require(p and min(p) >= 0 and max(p) <= 1, "Probabilities must be between 0 and 1")


def _distribution(p):
    _probs(p)
    require(abs(fsum(p)-1) <= 1e-12, "Probabilities must sum to 1")


@tool("probability.normal_band", "Normal probability inside an interval and separate lower and upper tail masses.",
      {"mean": 10, "sd": 2, "low": 8, "high": 12}, {"inside": 0.6826894921370859})
def normal_band(mean: float, sd: float, low: float, high: float):
    require(sd > 0 and high >= low, "Use positive standard deviation and ordered limits")
    a, b = (low-mean)/(sd*sqrt(2)), (high-mean)/(sd*sqrt(2))
    lower, upper = erfc(-a)/2, erfc(b)/2
    inside = erfc(a)/2-upper if a > 0 else erfc(-b)/2-lower
    return dict(inside=inside, lower_tail=lower, upper_tail=upper)


@tool("probability.lognormal", "Infer a lognormal model from arithmetic mean and deviation and predict a percentile.",
      {"mean": 2, "sd": 2, "fraction": 0.5}, {"quantile": 1.4142135623730951})
def lognormal(mean: float, sd: float, fraction: float):
    require(mean > 0 and sd > 0 and 0 < fraction < 1, "Require positive moments and fraction inside (0,1)")
    variance = log1p((sd/mean)**2)
    mu, sigma = log(mean)-variance/2, sqrt(variance)
    return dict(log_mean=mu, log_sd=sigma, quantile=exp(mu+sigma*NormalDist().inv_cdf(fraction)))


def _binomial(n, p, i):
    if p in (0, 1):
        return float(i == n*p)
    return exp(log(comb(n, i))+i*log(p)+(n-i)*log1p(-p))


@tool("probability.binomial", "Exact-count and cumulative probabilities for independent trials of equal success chance.",
      {"trials": 4, "chance": 0.5, "count": 2}, {"exact": 0.375, "at_most": 0.6875, "at_least": 0.6875})
def binomial(trials: int, chance: float, count: int):
    require(0 <= count <= trials <= 1000 and 0 <= chance <= 1, "Use 0 <= count <= trials <= 1000 and valid chance")
    probs = [_binomial(trials, chance, i) for i in range(trials+1)]
    scale = fsum(probs)
    return dict(exact=probs[count]/scale, at_most=fsum(probs[:count+1])/scale, at_least=fsum(probs[count:])/scale)


@tool("probability.poisson", "Poisson count probability and chance of exceeding a threshold for a given interval mean.",
      {"expected": 2, "count": 1}, {"exact": 0.2706705664732254, "exceeds": 0.5939941502901619})
def poisson(expected: float, count: int):
    require(0 <= expected <= 10000 and 0 <= count <= 10000, "Expected and observed counts must lie in 0 to 10000")
    if expected == 0:
        return dict(exact=int(count == 0), exceeds=0)
    def pmf(i):
        return exp(i*log(expected)-expected-lgamma(i+1))
    exact = pmf(count)
    if count < expected:
        tail = 1-fsum(pmf(k) for k in range(count+1))
    else:
        term, tail = exact, 0
        k = count
        while k < count+5000:
            k += 1
            term *= expected/k
            tail += term
            if term <= tail*1e-16:
                break
    return dict(exact=exact, exceeds=tail)


@tool("probability.hypergeometric", "Sample without replacement and find the chance of drawing at least a given number of marked items.",
      {"population": 10, "marked": 3, "draws": 2, "count": 1}, {"exact": 7/15, "at_least": 8/15})
def hypergeometric(population: int, marked: int, draws: int, count: int):
    require(0 <= marked <= population <= 1000000 and 0 <= count <= draws <= min(population, 512),
            "Require a valid population up to one million and a sample of at most 512")
    total = comb(population, draws)
    def cases(k):
        return comb(marked, k)*comb(population-marked, draws-k)
    return dict(exact=cases(count)/total, at_least=sum(cases(k) for k in range(count, draws+1))/total)


@tool("probability.exponential_race", "First event probabilities and expected finishing ranks for independent exponential clocks.",
      {"rates": [1, 2, 3]}, {"first": [1/6, 1/3, 1/2], "mean_rank": [29/12, 29/15, 33/20]})
def exponential_race(rates: list[float]):
    require(len(rates) >= 2 and min(rates) > 0, "Use two or more strictly positive rates")
    total = fsum(rates)
    # Expected rank is one plus the sum of pairwise probabilities of
    # finishing after each other clock.
    ranks = [1+fsum(b/(a+b) for j, b in enumerate(rates) if i != j) for i, a in enumerate(rates)]
    return dict(first=[r/total for r in rates], mean_rank=ranks, mean_time_to_first=1/total)


@tool("probability.multinomial", "Joint count probability and log likelihood for a categorical sample with fixed probabilities.",
      {"counts": [2, 1, 1], "chances": [0.5, 0.25, 0.25]}, {"probability": 0.1875})
def multinomial(counts: list[int], chances: list[float]):
    _distribution(chances)
    require(len(counts) == len(chances) and min(counts) >= 0 and sum(counts) <= 1000000,
            "Provide matched nonnegative counts totaling at most one million")
    if any(n and p == 0 for n, p in zip(counts, chances)):
        return dict(probability=0, log_probability=None)
    result = lgamma(sum(counts)+1) + fsum(n*log(p)-lgamma(n+1) for n, p in zip(counts, chances) if n)
    return dict(probability=exp(min(0, result)), log_probability=min(0, result))


@tool("probability.bayes_update", "Update mutually exclusive hypotheses with conditionally independent likelihood rows.",
      {"prior": [0.25, 0.75], "likelihoods": [[0.8, 0.1], [0.5, 1]]},
      {"posterior": [4/7, 3/7], "evidence": 0.175})
def bayes_update(prior: list[float], likelihoods: list[list[float]]):
    _distribution(prior)
    require(likelihoods and all(len(row) == len(prior) for row in likelihoods), "Match observations to all hypotheses")
    for row in likelihoods:
        _probs(row)
    logs = []
    for column in zip(prior, *likelihoods):
        logs.append(fsum(map(log, column)) if min(column) > 0 else None)
    viable = [v for v in logs if v is not None]
    require(viable, "Evidence has zero probability under every hypothesis")
    peak = max(viable)
    scaled = [exp(v-peak) if v is not None else 0 for v in logs]
    total = fsum(scaled)
    return dict(posterior=[w/total for w in scaled], evidence=exp(peak)*total, log_evidence=peak+log(total))


@tool("probability.weibull_life", "Weibull component lifetime, survival and conditional failure probability over the next interval.",
      {"shape": 2, "scale": 10, "age": 0, "interval": 10},
      {"next_failure": 0.6321205588285577, "mean_life": 8.86226925452758})
def weibull_life(shape: float, scale: float, age: float, interval: float):
    require(0.02 <= shape <= 50 and scale > 0 and min(age, interval) >= 0,
            "Shape from 0.02 to 50, positive scale and nonnegative times required")
    start = (age/scale)**shape
    jump = start*expm1(shape*log1p(interval/age)) if start else ((age+interval)/scale)**shape
    return dict(survival=exp(-start), next_failure=-expm1(-jump), mean_life=scale*gamma(1+1/shape))


@tool("probability.markov_path", "Advance a row-stochastic Markov chain and count expected visits including the initial state.",
      {"initial": [1, 0], "transition": [[0.5, 0.5], [0, 1]], "steps": 2},
      {"final": [0.25, 0.75], "visits": [1.75, 1.25]})
def markov_path(initial: list[float], transition: list[list[float]], steps: int):
    _distribution(initial)
    n = len(initial)
    require(n == len(transition) and n <= 64 and all(len(row) == n for row in transition)
            and 1 <= steps <= 10000 and n*n*steps <= 1000000,
            "Use a square transition matrix and at most one million transition terms")
    for row in transition:
        _distribution(row)
    columns = list(zip(*transition))
    state, visits = initial[:], initial[:]
    for _ in range(steps):
        state = [fsum(a*b for a, b in zip(state, col)) for col in columns]
        visits = [a+b for a, b in zip(visits, state)]
    return dict(final=state, visits=visits)


@tool("probability.coupon_collector", "Uniform coupon collection time and completion probability after a fixed number of draws.",
      {"kinds": 3, "draws": 3}, {"mean_draws": 5.5, "complete": 2/9})
def coupon_collector(kinds: int, draws: int):
    require(1 <= kinds <= 500 and 0 <= draws <= 50000 and kinds*draws <= 1000000, "Use up to one million updates")
    mass = [1]+[0]*kinds
    for _ in range(draws):
        for k in range(kinds, 0, -1):
            mass[k] = (mass[k]*k+mass[k-1]*(kinds-k+1))/kinds
        mass[0] = 0
    return dict(mean_draws=fsum(kinds/i for i in range(1, kinds+1)), complete=mass[-1],
                expected_distinct=fsum(i*p for i, p in enumerate(mass)))


@tool("probability.dice_sum", "Exact outcome counts and upper-tail chance for mixed fair dice with faces numbered from one.",
      {"sides": [6, 6], "threshold": 10}, {"at_least": 1/6, "outcomes": 36, "counts": [1,2,3,4,5,6,5,4,3,2,1]})
def dice_sum(sides: list[int], threshold: int):
    require(sides and min(sides) >= 2 and sum(sides) <= 500, "Use at least two faces per die and at most 500 total")
    counts = [1]
    for n in sides:
        next_counts = [0]*(len(counts)+n-1)
        for i, count in enumerate(counts):
            for j in range(n):
                next_counts[i+j] += count
        counts = next_counts
    total = sum(counts)
    return dict(minimum=len(sides), counts=counts, outcomes=total, at_least=sum(counts[max(0, threshold-len(sides)):])/total)


@tool("probability.first_pattern", "Expected waiting time for a specified H/T pattern in repeated independent coin tosses.",
      {"pattern": "HTH", "heads": 0.5}, {"mean_tosses": 10, "overlaps": [1, 3]})
def first_pattern(pattern: str, heads: float = 0.5):
    require(0 < heads < 1 and 1 <= len(pattern) <= 256 and set(pattern) <= {"H", "T"},
            "Use an H/T pattern of length 1 to 256 and a nondegenerate coin")
    # Renewal identity. Each prefix that is also a suffix contributes the
    # reciprocal probability of that prefix, including the entire pattern.
    overlaps = [n for n in range(1, len(pattern)+1) if pattern.startswith(pattern[-n:])]
    parts = []
    for n in overlaps:
        h = pattern[:n].count("H")
        parts.append(exp(-h*log(heads)-(n-h)*log1p(-heads)))
    return dict(mean_tosses=fsum(parts), overlaps=overlaps)
