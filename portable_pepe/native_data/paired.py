"""Offline paired measurements. All changes are after minus before."""

from decimal import Decimal
import math
import statistics
import unicodedata
from functools import lru_cache


def _validate(rows):
    if type(rows) is not list or not 2 <= len(rows) <= 500:
        raise ValueError("Expected a list of 2 to 500 matched pairs")
    seen = set()
    for i, row in enumerate(rows, 1):
        if type(row) is not dict or row.keys() != {"id", "before", "after"}:
            raise ValueError(f"Pair {i} needs exactly id, before and after")
        key = row["id"]
        if (
            type(key) is not str or not 1 <= len(key) <= 64
            or not any(c.isprintable() and not c.isspace() for c in key)
            or any(unicodedata.category(c) in ("Cc", "Cs") or c in "\ufffe\uffff" for c in key)
        ):
            raise ValueError(f"Pair {i} needs a nonblank text id of up to 64 characters without controls")
        if key.strip() in seen:
            raise ValueError(f"Duplicate id in pair {i}")
        seen.add(key.strip())
        for field in ("before", "after"):
            value = row[field]
            if type(value) not in (int, float) or not -1e9 <= value <= 1e9:
                raise ValueError(f"Pair {i} {field} must be a finite number from -1e9 to 1e9")


@lru_cache(maxsize=499)
def _critical95(df):
    """Find the Student t critical value for integer df in 1..499.

    Substituting t = sqrt(df) tan(theta) in the density leaves a multiple of
    cos(theta)**(df-1). Integration by parts reduces the exponent by two.
    Normalize by the integral over [0, pi/2] to get central probability.
    """
    exponent = df - 1

    def central_probability(x):
        angle = math.atan(x / math.sqrt(df))
        sine, cosine = math.sin(angle), math.cos(angle)
        area, full = (sine, 1.0) if exponent % 2 else (angle, math.pi / 2)
        for power in range(2 + exponent % 2, exponent + 1, 2):
            area = (sine * cosine ** (power - 1) + (power - 1) * area) / power
            full *= (power - 1) / power
        return area / full

    # The widest case, df=1, has Cauchy critical value ~12.706.
    low, high = 0.0, 13.0
    for _ in range(55):
        mid = (low + high) / 2
        if central_probability(mid) < 0.95:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def change(before, after):
    """Subtract displayed decimal values before converting back to a float."""
    return float(Decimal(str(after)) - Decimal(str(before)))


def analyze(rows):
    """Describe independent matched pairs with a 95% t interval for mean change.

    The interval assumes normally distributed differences and collapses to a
    point for constant changes. The exact sign p tests equal probabilities of
    increase and decrease conditional on a nonzero change. All ties return 1
    by convention. The range of leave-one-out means measures sensitivity to
    removing one pair.
    """
    _validate(rows)
    before = [row["before"] for row in rows]
    after = [row["after"] for row in rows]
    deltas = [change(b, a) for a, b in zip(after, before)]
    n = len(deltas)
    mean = deltas[0] if min(deltas) == max(deltas) else math.fsum(deltas) / n
    sd = statistics.stdev(deltas)
    radius = _critical95(n - 1) * sd / math.sqrt(n)
    up = sum(d > 0 for d in deltas)
    down = sum(d < 0 for d in deltas)
    nonzero = up + down
    tail = sum(math.comb(nonzero, k) for k in range(min(up, down) + 1))
    sign_p = min(1.0, 2 * tail / (1 << nonzero))

    # Removing the largest and smallest changes gives the two extremes.
    # Sum the remaining changes directly to avoid catastrophic cancellation.
    def without(value):
        skip = deltas.index(value)
        return math.fsum(d for i, d in enumerate(deltas) if i != skip) / (n - 1)

    return {
        "n": n,
        "before_mean": math.fsum(before) / n,
        "after_mean": math.fsum(after) / n,
        "mean_delta": mean,
        "median_delta": statistics.median(deltas),
        "sd_delta": sd,
        "ci95": [mean - radius, mean + radius],
        "increased": up,
        "decreased": down,
        "ties": n - nonzero,
        "sign_p": sign_p,
        "leave_one_out_mean_range": [without(max(deltas)), without(min(deltas))],
    }
