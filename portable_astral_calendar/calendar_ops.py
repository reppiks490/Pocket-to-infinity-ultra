"""Selected data-only calendar operations from Astral T-216, reviewed and bounded.
Source cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4, blob 05c44d9b04e89d09350b5b3833226a6265ec2aa9.
No imports from the original lab runtime.
"""
from calendar import monthrange
from collections import Counter
from datetime import date,datetime,timedelta
import math,re
_DAY=timedelta(days=1)
def require(ok,reason="Invalid bounded calendar input"):
 if not ok: raise ValueError(reason)

def _date(s):
    require(re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}', s), 'Use YYYY-MM-DD')
    try:
        return date.fromisoformat(s)
    except ValueError:
        require(False, 'Invalid Gregorian date')

def duration(duration: str) -> dict:
    match = re.fullmatch('(-?)P(?:([0-9]{1,6})W|(?:([0-9]{1,6})D)?(?:T(?:([0-9]{1,6})H)?(?:([0-9]{1,6})M)?(?:([0-9]{1,6}(?:\\.[0-9]{1,6})?)S)?)?)', duration)
    require(match and any(match.groups()[1:]) and (not duration.endswith('T')), 'Use a fixed duration like P2DT3H or P1W')
    w, d, h, m, s = [float(x or 0) for x in match.groups()[1:]]
    total = (((7 * w + d) * 24 + h) * 60 + m) * 60 + s
    return {'seconds': -total if match[1] else total}

def excel_dates(serials: list[float], system: int=1900) -> dict:
    require(system in (1900, 1904), 'Choose the 1900 or 1904 date system')
    epoch = datetime(1899, 12, 31) if system == 1900 else datetime(1904, 1, 1)
    dates, fictitious = ([], [])
    for i, x in enumerate(serials):
        require(0 <= x < 3000000, 'Use nonnegative calendar serials')
        days, ms = divmod(round(x * 86400000), 86400000)
        if system == 1900 and days == 60:
            dates.append(None)
            fictitious.append(i)
        else:
            dt = epoch + timedelta(days=days - int(system == 1900 and days > 60), milliseconds=ms)
            dates.append(dt.isoformat(timespec='milliseconds'))
    return {'dates': dates, 'fictitious': fictitious}

def date_ambiguity(samples: list[str]) -> dict:
    groups = {'ambiguous': [], 'dayFirstOnly': [], 'monthFirstOnly': [], 'invalid': [], 'same': []}
    for i, s in enumerate(samples):
        match = re.fullmatch('([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})', s)
        if not match:
            groups['invalid'].append(i)
            continue
        a, b, y = map(int, match.groups())
        day_first = y and 1 <= b <= 12 and (1 <= a <= monthrange(y, b)[1])
        month_first = y and 1 <= a <= 12 and (1 <= b <= monthrange(y, a)[1])
        if day_first and month_first:
            groups['same' if a == b else 'ambiguous'].append(i)
        elif day_first or month_first:
            groups['dayFirstOnly' if day_first else 'monthFirstOnly'].append(i)
        else:
            groups['invalid'].append(i)
    return groups

def date_runs(dates: list[str]) -> dict:
    ordered = sorted(set(map(_date, dates)))
    out = []
    for i, d in enumerate(ordered):
        if not i or d - ordered[i - 1] > _DAY:
            out.append([d.isoformat(), d.isoformat(), 1])
        else:
            out[-1][1] = d.isoformat()
            out[-1][2] += 1
    return {'runs': out, 'duplicates': len(dates) - len(ordered), 'longest': max((r[2] for r in out), default=0)}

def retail_445(start: str, day: str, extra_week: bool=False) -> dict:
    d, origin = (_date(day), _date(start))
    n = (d - origin).days
    require(0 <= n < (371 if extra_week else 364), 'Date outside supplied retail year')
    week = n // 7
    first = 0
    for i, length in enumerate([4, 4, 5] * 4):
        if week < first + length or i == 11:
            return {'week': week + 1, 'period': i + 1, 'quarter': i // 3 + 1, 'weekOfPeriod': week - first + 1, 'periodStart': (origin + 7 * first * _DAY).isoformat()}
        first += length

def rotation(anchor: str, pattern: list[str], dates: list[str]) -> dict:
    require(pattern and all((0 < len(s) <= 80 for s in pattern)), 'Use 1 to 80 character shift names')
    origin = _date(anchor)
    phases = [(d - origin).days % len(pattern) for d in map(_date, dates)]
    shifts = [pattern[i] for i in phases]
    return {'shifts': shifts, 'phase': phases, 'counts': dict(Counter(shifts))}

# Bound inputs and use an explicit field contract, independent of Astral's loader.
def fields(a,keys):
    require(type(a) is dict and set(a)==set(keys))
def strings(v,n=512,limit=80):
    require(type(v) is list and len(v)<=n and all(type(x) is str and len(x)<=limit and all(0x20<=ord(c)<0xd800 or 0xe000<=ord(c)<=0x10ffff for c in x) for x in v))
    return v
def checked_excel(a):
    fields(a,('serials','system'))
    v=a['serials'];require(type(v) is list and len(v)<=512 and all(type(x) in (int,float) and math.isfinite(x) and 0<=x<2900000 for x in v))
    require(type(a['system']) is int)
    return excel_dates(v,a['system'])
def checked_ambiguity(a):
    fields(a,('samples',));return date_ambiguity(strings(a['samples'],limit=24))
def checked_runs(a):
    fields(a,('dates',));return date_runs(strings(a['dates'],limit=10))
def checked_retail(a):
    fields(a,('start','day','extra_week'));require(type(a['start']) is str and type(a['day']) is str and type(a['extra_week']) is bool)
    return retail_445(a['start'],a['day'],a['extra_week'])
def checked_rotation(a):
    fields(a,('anchor','pattern','dates'));require(type(a['anchor']) is str)
    return rotation(a['anchor'],strings(a['pattern'],n=64),strings(a['dates'],limit=10))
def checked_duration(a):
    fields(a,('duration',));require(type(a['duration']) is str and len(a['duration'])<=60);return duration(a['duration'])
OPERATIONS={'calendar.excel_dates':checked_excel,'calendar.date_ambiguity':checked_ambiguity,'calendar.date_runs':checked_runs,'calendar.retail_445':checked_retail,'calendar.rotation':checked_rotation,'calendar.duration':checked_duration}
