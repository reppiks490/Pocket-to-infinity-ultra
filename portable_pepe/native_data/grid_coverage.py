"""Lattice L03 — bounded exact UTC-second grid observation ledger."""
import datetime as dt
import json
import re
import sys
from collections import Counter

MAX_BYTES=1_048_576
MAX_EXPECTED=10_000
MAX_OBSERVATIONS=20_000
MAX_STEP=366*86_400
UTC_SECOND=re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z")


class InputError(ValueError):
    """A static validation message, without caller-supplied values."""


def _timestamp(value):
    if type(value) is not str or len(value)!=20:
        raise InputError("timestamp must be canonical YYYY-MM-DDTHH:MM:SSZ")
    m=UTC_SECOND.fullmatch(value)
    if not m:
        raise InputError("timestamp must be canonical YYYY-MM-DDTHH:MM:SSZ")
    try:
        return dt.datetime(*(int(x) for x in m.groups()),tzinfo=dt.timezone.utc)
    except ValueError:
        raise InputError("timestamp contains an invalid calendar date or time") from None


def _seconds(delta):
    # No floating POSIX timestamp conversion. Timedelta uses exact integer days/seconds.
    return delta.days*86_400+delta.seconds


def _format(value):
    # isoformat() keeps the four-digit year (strftime is platform-dependent for early years).
    return value.isoformat(timespec="seconds").removesuffix("+00:00")+"Z"


def coverage(start, end, step_seconds, observations):
    """Count exact grid points in the half-open UTC window [start,end).

    Classification is exclusive and out-of-window precedes alignment checks.
    A bucket is observed only if at least one supplied second equals its
    expected timestamp, not merely because a sample falls within an interval.
    """
    begin,finish=_timestamp(start),_timestamp(end)
    if finish<begin:
        raise InputError("end must not be before start")
    if type(step_seconds) is not int or not 1<=step_seconds<=MAX_STEP:
        raise InputError("step_seconds must be an integer within the positive step limit")
    if type(observations) is not list or len(observations)>MAX_OBSERVATIONS:
        raise InputError("observations must be an array within the observation limit")
    duration=_seconds(finish-begin)
    expected=(duration+step_seconds-1)//step_seconds
    if expected>MAX_EXPECTED:
        raise InputError("window exceeds expected bucket limit")
    grid=Counter()
    off=Counter()
    outside=Counter()
    for obs in observations:
        when=_timestamp(obs)
        if when<begin or when>=finish:
            outside[(obs,"before_start" if when<begin else "at_or_after_end")]+=1
            continue
        offset=_seconds(when-begin)
        bucket,remainder=divmod(offset,step_seconds)
        if remainder:
            off[obs]+=1
        else:
            grid[bucket]+=1

    def boundary(index):
        return _format(begin+dt.timedelta(seconds=min(duration,index*step_seconds)))

    gaps=[]
    next_bucket=0
    for bucket in sorted(grid):
        if bucket>next_bucket:
            gaps.append({"start":boundary(next_bucket),"end":boundary(bucket),
                         "buckets":bucket-next_bucket})
        next_bucket=bucket+1
    if next_bucket<expected:
        gaps.append({"start":boundary(next_bucket),"end":boundary(expected),
                     "buckets":expected-next_bucket})
    observed=len(grid)
    return {"schema":"pocket.lattice.l03.utc_grid_coverage.v1",
            "observation_only":True, "start":start,"end":end,"step_seconds":step_seconds,
            "expected_buckets":expected,"observed_buckets":observed,
            "missing_buckets":expected-observed,
            "observed_fraction":{"numerator":observed,"denominator":expected} if expected else None,
            "total_observations":len(observations),
            "duplicate_on_grid_observations":sum(grid.values())-observed,
            "off_grid_observations":sum(off.values()),
            "out_of_window_observations":sum(outside.values()),
            "observed_points":[{"timestamp":boundary(i),"count":grid[i]} for i in sorted(grid)],
            "off_grid_points":[{"timestamp":s,"count":n} for s,n in sorted(off.items())],
            "out_of_window_points":[{"timestamp":s,"count":n,"side":side}
                                    for (s,side),n in sorted(outside.items())],
            "gap_ranges":gaps}


def _object(pairs):
    data={}
    for k,v in pairs:
        if k in data:
            raise InputError("duplicate JSON object key")
        data[k]=v
    return data


def _integer(token):
    if len(token)>10:
        raise InputError("integer exceeds transport limit")
    return int(token)


def _non_integer(_):
    raise InputError("only integer JSON numeric values are accepted")


def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:
        raise InputError("input exceeds byte limit or is not bytes")
    try:
        data=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                        parse_int=_integer,parse_float=_non_integer,parse_constant=_non_integer)
    except InputError:
        raise
    except (ValueError,UnicodeError,RecursionError,OverflowError):
        raise InputError("invalid JSON input") from None
    if type(data) is not dict or set(data)!={"start","end","step_seconds","observations"}:
        raise InputError("input must contain exactly start, end, step_seconds, observations")
    return data["start"],data["end"],data["step_seconds"],data["observations"]


def main():
    try:
        report=coverage(*decode(sys.stdin.buffer.read(MAX_BYTES+1)))
        print(json.dumps(report,sort_keys=True,ensure_ascii=True,allow_nan=False))
    except InputError as exc:
        print("L03 input error: "+str(exc),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
