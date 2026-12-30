"""Gregorian calendar tools. No host clock, locale, timezone database or holiday assumptions."""
from calendar import isleap, monthrange
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import re

from lab_core import require, tool


_DAY = timedelta(days=1)
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _date(s):
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s), "Use YYYY-MM-DD")
    try:
        return date.fromisoformat(s)
    except ValueError:
        require(False, "Invalid Gregorian date")


def _period(start, end, limit=36600):
    a, b = _date(start), _date(end)
    require(0 < (b-a).days <= limit, f"Supply a positive range up to {limit} days")
    return a, b


def _clock(s):
    m = re.fullmatch(r"([01][0-9]|2[0-3]):([0-5][0-9])", s)
    require(m, "Use 24-hour HH:MM")
    return int(m[1])*60+int(m[2])


def _offset(n):
    require(type(n) is int and -720 <= n <= 840, "Use fixed UTC offsets in minutes from -720 to +840")
    return timezone(timedelta(minutes=n))


def _instant(s):
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?"
                         r"(?:Z|[+-](?:0[0-9]|1[0-4]):[0-5][0-9])", s),
            "Use ISO date and time with T and Z or a numeric UTC offset")
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def _shift(d, months):
    y, m = divmod(d.year*12+d.month-1+months, 12)
    require(1 <= y <= 9999, "Month exceeds supported dates")
    return date(y, m+1, min(d.day, monthrange(y, m+1)[1]))


def _working(d, closed):
    return d.weekday() < 5 and d not in closed


@tool("calendar.date_features", "Derive Gregorian day of year, ISO weekday and week year, month length and weekend indicator",
      {"day": "2021-01-01"}, {"ordinalDay": 1, "weekYear": 2020, "week": 53, "weekday": 5})
def date_features(day: str) -> dict:
    d = _date(day)
    year, week, weekday = d.isocalendar()
    return {"weekYear": year, "week": week, "weekday": weekday, "weekend": weekday > 5,
            "ordinalDay": (d-date(d.year, 1, 1)).days+1, "daysInMonth": monthrange(d.year, d.month)[1],
            "leapYear": isleap(d.year)}


@tool("calendar.iso_week", "Expand a numbered ISO week to its seven dates, including calendar year crossings",
      {"year": 2020, "week": 53}, {"monday": "2020-12-28", "sunday": "2021-01-03"})
def iso_week(year: int, week: int) -> dict:
    require(1 <= year <= 9999 and 1 <= week <= 53, "Use a valid ISO week year and week")
    days = [date.fromisocalendar(year, week, i).isoformat() for i in range(1, 8)]
    return {"monday": days[0], "sunday": days[-1], "dates": days}


@tool("calendar.month_shift", "Shift dates by integer months, optionally preserving end-of-month alignment",
      {"day": "2024-02-29", "months": 1, "keep_end": True}, {"date": "2024-03-31"})
def month_shift(day: str, months: int, keep_end: bool = False) -> dict:
    d = _date(day)
    target = _shift(d, months)
    if keep_end and d.day == monthrange(d.year, d.month)[1]:
        target = target.replace(day=monthrange(target.year, target.month)[1])
    return {"date": target.isoformat(), "days": (target-d).days}


@tool("calendar.business_days", "Count Monday through Friday workdays in a half-open date interval excluding supplied holidays",
      {"start": "2024-01-01", "end": "2024-01-08", "holidays": ["2024-01-01"]},
      {"workdays": 4, "weekend": 2, "holidayWeekdays": 1})
def business_days(start: str, end: str, holidays: list[str]) -> dict:
    a, b = _period(start, end)
    n = (b-a).days
    closed = sum(a <= d < b and d.weekday() < 5 for d in set(map(_date, holidays)))
    weekend = 2*(n//7)+sum((a.weekday()+i) % 7 >= 5 for i in range(n % 7))
    return {"total": n, "weekend": weekend, "holidayWeekdays": closed, "workdays": n-weekend-closed}


@tool("calendar.business_offset", "Move by signed business days excluding the starting date, weekends and supplied holidays",
      {"start": "2024-01-05", "offset": 1, "holidays": ["2024-01-08"]}, {"date": "2024-01-09"})
def business_offset(start: str, offset: int, holidays: list[str]) -> dict:
    require(abs(offset) <= 10000, "Use up to 10000 business days")
    d = _date(start)
    closed = set(map(_date, holidays))
    remaining = abs(offset)
    while remaining:
        d += _DAY if offset > 0 else -_DAY
        remaining -= int(_working(d, closed))
    return {"date": d.isoformat(), "working": _working(d, closed)}


@tool("calendar.business_minutes", "Measure weekday opening minutes between two local YYYY-MM-DDTHH:MM timestamps",
      {"start": "2024-01-05T16:30", "end": "2024-01-08T10:00", "holidays": []}, {"minutes": 90})
def business_minutes(start: str, end: str, holidays: list[str], opens: str = "09:00", closes: str = "17:00") -> dict:
    require(len(start) == len(end) == 16 and start[10] == end[10] == "T", "Use local YYYY-MM-DDTHH:MM")
    a, b = _date(start[:10]), _date(end[:10])
    t, u = _clock(start[11:]), _clock(end[11:])
    x, y = _clock(opens), _clock(closes)
    require(x < y and (a, t) <= (b, u) and (b-a).days <= 3660, "Use ordered dates and same-day hours")
    closed, total = set(map(_date, holidays)), 0
    for i in range((b-a).days+1):
        d = a+i*_DAY
        if _working(d, closed):
            total += max(0, min(y, u if d == b else y)-max(x, t if d == a else x))
    return {"minutes": total, "hours": total/60}


@tool("calendar.nth_weekday", "Find the nth ISO weekday from the start or end of a Gregorian month",
      {"year": 2024, "month": 2, "weekday": 4, "nth": -1}, {"date": "2024-02-29"})
def nth_weekday(year: int, month: int, weekday: int, nth: int) -> dict:
    require(1 <= year <= 9999 and 1 <= month <= 12 and 1 <= weekday <= 7 and 1 <= abs(nth) <= 5,
            "Use valid year, month, ISO weekday 1 to 7 and occurrence ±1 to ±5")
    days = [date(year, month, i) for i in range(1, monthrange(year, month)[1]+1)]
    matches = [d for d in days if d.isoweekday() == weekday]
    index = nth-1 if nth > 0 else nth
    return {"date": matches[index].isoformat() if len(matches) >= abs(nth) else None, "occurrences": len(matches)}


@tool("calendar.fiscal_quarter", "Locate a date in a fiscal year labeled by ending year with configurable first month",
      {"day": "2024-02-20", "first_month": 7},
      {"fiscalYear": 2024, "quarter": 3, "quarterStart": "2024-01-01", "quarterEnd": "2024-03-31"})
def fiscal_quarter(day: str, first_month: int) -> dict:
    require(1 <= first_month <= 12, "Use a fiscal first month 1 to 12")
    d = _date(day)
    month = (d.month-first_month) % 12
    a = _shift(d.replace(day=1), -(month % 3))
    return {"fiscalYear": d.year-int(d.month < first_month)+int(first_month > 1),
            "month": month+1, "quarter": month//3+1, "quarterStart": a.isoformat(),
            "quarterEnd": (_shift(a, 3)-_DAY).isoformat()}


@tool("calendar.weekly_series", "Expand a weekly recurrence by ISO weekdays in a half-open range, anchored to the start week with exclusions",
      {"start": "2024-01-02", "end": "2024-01-18", "weekdays": [1, 3], "every": 2, "exclude": ["2024-01-15"]},
      {"dates": ["2024-01-03", "2024-01-17"]})
def weekly_series(start: str, end: str, weekdays: list[int], every: int, exclude: list[str]) -> dict:
    a, b = _period(start, end)
    require(1 <= every <= 520 and weekdays and set(weekdays) <= set(range(1, 8)), "Use an interval of 1 to 520 weeks and ISO weekdays")
    selected, closed = set(weekdays), set(map(_date, exclude))
    out = []
    for i in range((b-a).days):
        if ((i+a.weekday())//7) % every == 0:
            d = a+i*_DAY
            if d.isoweekday() in selected and d not in closed:
                out.append(d.isoformat())
                require(len(out) <= 512, "Over 512 occurrences")
    return {"dates": out}


@tool("calendar.month_proration", "Split a half-open date interval into calendar months with actual-day charge fractions",
      {"start": "2024-02-28", "end": "2024-03-03", "monthly": 899},
      {"months": ["2024-02", "2024-03"], "days": [2, 2], "amounts": [62, 58]})
def month_proration(start: str, end: str, monthly: float) -> dict:
    a, b = _period(start, end, 15000)
    months, days, amounts = [], [], []
    while a < b:
        length = monthrange(a.year, a.month)[1]
        n = min((b-a).days, length-a.day+1)
        months.append(a.isoformat()[:7])
        days.append(n)
        amounts.append(monthly*n/length)
        a += n*_DAY
    return {"months": months, "days": days, "amounts": amounts, "total": sum(amounts)}


@tool("calendar.instant", "Normalize an ISO timestamp to UTC, epoch microseconds and a fixed target offset without daylight saving",
      {"timestamp": "1970-01-01T02:01+02:00", "target_offset": -60},
      {"utc": "1970-01-01T00:01:00Z", "epochMicroseconds": "60000000", "target": "1969-12-31T23:01:00-01:00"})
def instant(timestamp: str, target_offset: int = 0) -> dict:
    t = _instant(timestamp)
    return {"utc": t.isoformat().replace("+00:00", "Z"), "epochMicroseconds": str((t-_EPOCH)//timedelta(microseconds=1)),
            "target": t.astimezone(_offset(target_offset)).isoformat()}


@tool("calendar.duration", "Parse fixed ISO 8601 week or day/time durations to signed seconds excluding months and years",
      {"duration": "P1DT1H2M3.5S"}, {"seconds": 90123.5})
def duration(duration: str) -> dict:
    match = re.fullmatch(r"(-?)P(?:([0-9]{1,6})W|(?:([0-9]{1,6})D)?(?:T(?:([0-9]{1,6})H)?"
                         r"(?:([0-9]{1,6})M)?(?:([0-9]{1,6}(?:\.[0-9]{1,6})?)S)?)?)", duration)
    require(match and any(match.groups()[1:]) and not duration.endswith("T"), "Use a fixed duration like P2DT3H or P1W")
    w, d, h, m, s = [float(x or 0) for x in match.groups()[1:]]
    total = (((7*w+d)*24+h)*60+m)*60+s
    return {"seconds": -total if match[1] else total}


@tool("calendar.excel_dates", "Decode Excel 1900 or 1904 serial datetimes to milliseconds and flag fictitious 1900 leap day",
      {"serials": [59, 60, 61.5]},
      {"dates": ["1900-02-28T00:00:00.000", None, "1900-03-01T12:00:00.000"], "fictitious": [1]})
def excel_dates(serials: list[float], system: int = 1900) -> dict:
    require(system in (1900, 1904), "Choose the 1900 or 1904 date system")
    epoch = datetime(1899, 12, 31) if system == 1900 else datetime(1904, 1, 1)
    dates, fictitious = [], []
    for i, x in enumerate(serials):
        require(0 <= x < 3000000, "Use nonnegative calendar serials")
        days, ms = divmod(round(x*86400000), 86400000)
        if system == 1900 and days == 60:
            dates.append(None)
            fictitious.append(i)
        else:
            dt = epoch+timedelta(days=days-int(system == 1900 and days > 60), milliseconds=ms)
            dates.append(dt.isoformat(timespec="milliseconds"))
    return {"dates": dates, "fictitious": fictitious}


@tool("calendar.date_ambiguity", "Detect ambiguous day/month slash dates and separate unambiguous US and international evidence",
      {"samples": ["1/2/2024", "14/2/2024", "02/30/2024"]},
      {"ambiguous": [0], "dayFirstOnly": [1], "invalid": [2]})
def date_ambiguity(samples: list[str]) -> dict:
    groups = {"ambiguous": [], "dayFirstOnly": [], "monthFirstOnly": [], "invalid": [], "same": []}
    for i, s in enumerate(samples):
        match = re.fullmatch("([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})", s)
        if not match:
            groups["invalid"].append(i)
            continue
        a, b, y = map(int, match.groups())
        day_first = y and 1 <= b <= 12 and 1 <= a <= monthrange(y, b)[1]
        month_first = y and 1 <= a <= 12 and 1 <= b <= monthrange(y, a)[1]
        if day_first and month_first:
            groups["same" if a == b else "ambiguous"].append(i)
        elif day_first or month_first:
            groups["dayFirstOnly" if day_first else "monthFirstOnly"].append(i)
        else:
            groups["invalid"].append(i)
    return groups


@tool("calendar.shared_hours", "Intersect daily local office schedules on a UTC minute clock using fixed offsets and allowing overnight shifts",
      {"opens": ["09:00", "09:00"], "closes": ["17:00", "17:00"], "offsets": [0, 180]},
      {"windows": [[540, 840]], "minutes": 300})
def shared_hours(opens: list[str], closes: list[str], offsets: list[int]) -> dict:
    require(0 < len(opens) == len(closes) == len(offsets), "Supply aligned local opening, closing and offset arrays")
    active = [True]*1440
    for a, b, offset in zip(opens, closes, offsets):
        _offset(offset)
        x, y = _clock(a), _clock(b)
        require(x != y, "Opening and closing should differ")
        duration = (y-x) % 1440
        for t in range(1440):
            active[t] &= (t+offset-x) % 1440 < duration
    windows = []
    for t, ok in enumerate(active):
        if ok:
            if t == 0 or not active[t-1]:
                windows.append([t, t+1])
            else:
                windows[-1][1] += 1
    return {"windows": windows, "minutes": sum(active)}


@tool("calendar.anniversary", "Compute completed anniversary years and next anniversary with February 29 observed February 28",
      {"origin": "2020-02-29", "as_of": "2023-02-28"},
      {"years": 3, "next": "2024-02-29", "daysSince": 0})
def anniversary(origin: str, as_of: str) -> dict:
    d, current = _date(origin), _date(as_of)
    require(current >= d, "Use an as-of date on or after the origin")
    years = current.year-d.year
    years -= int(_shift(d, 12*years) > current)
    previous = _shift(d, 12*years)
    upcoming = _shift(d, 12*(years+1))
    return {"years": years, "daysSince": (current-previous).days, "next": upcoming.isoformat(),
            "daysUntil": (upcoming-current).days}


@tool("calendar.observed_holidays", "Roll weekend holidays to nearest weekday or next Monday and flag observed-date collisions",
      {"dates": ["2024-01-06", "2024-01-07"], "policy": "monday"},
      {"observed": ["2024-01-08", "2024-01-08"], "collisions": ["2024-01-08"]})
def observed_holidays(dates: list[str], policy: str = "nearest") -> dict:
    require(policy in ("nearest", "monday"), "Use nearest or monday")
    dates_out = []
    for d in map(_date, dates):
        if d.weekday() == 5:
            d += -_DAY if policy == "nearest" else 2*_DAY
        elif d.weekday() == 6:
            d += _DAY
        dates_out.append(d.isoformat())
    return {"observed": dates_out, "collisions": sorted(k for k, count in Counter(dates_out).items() if count > 1)}


@tool("calendar.date_runs", "Compress unordered observed dates into inclusive consecutive day streaks ignoring duplicates",
      {"dates": ["2024-03-01", "2024-02-29", "2024-02-29", "2024-03-04"]},
      {"runs": [["2024-02-29", "2024-03-01", 2], ["2024-03-04", "2024-03-04", 1]], "duplicates": 1})
def date_runs(dates: list[str]) -> dict:
    ordered = sorted(set(map(_date, dates)))
    out = []
    for i, d in enumerate(ordered):
        if not i or d-ordered[i-1] > _DAY:
            out.append([d.isoformat(), d.isoformat(), 1])
        else:
            out[-1][1] = d.isoformat()
            out[-1][2] += 1
    return {"runs": out, "duplicates": len(dates)-len(ordered), "longest": max((r[2] for r in out), default=0)}


@tool("calendar.retail_445", "Locate dates within a 4-4-5 retail year anchored on a supplied start date with optional last extra week",
      {"start": "2024-01-01", "day": "2024-03-01"}, {"week": 9, "period": 3, "quarter": 1, "weekOfPeriod": 1})
def retail_445(start: str, day: str, extra_week: bool = False) -> dict:
    d, origin = _date(day), _date(start)
    n = (d-origin).days
    require(0 <= n < (371 if extra_week else 364), "Date outside supplied retail year")
    week = n//7
    first = 0
    for i, length in enumerate([4, 4, 5]*4):
        if week < first+length or i == 11:
            return {"week": week+1, "period": i+1, "quarter": i//3+1, "weekOfPeriod": week-first+1,
                    "periodStart": (origin+7*first*_DAY).isoformat()}
        first += length


@tool("calendar.overnight_shift", "Calculate paid wall-clock minutes across an optional midnight crossing after unpaid breaks",
      {"start": "22:00", "end": "06:30", "unpaid": 30}, {"paid": 480, "overnight": True})
def overnight_shift(start: str, end: str, unpaid: int = 0) -> dict:
    a, b = _clock(start), _clock(end)
    total = (b-a) % 1440
    require(a != b and 0 <= unpaid <= total, "Use a positive shift under 24 hours and a valid break length")
    return {"paid": total-unpaid, "elapsed": total, "overnight": b < a}


@tool("calendar.rotation", "Map dates before or after an anchor onto a repeating daily shift pattern",
      {"anchor": "2024-01-02", "pattern": ["A", "B", "off"], "dates": ["2024-01-01", "2024-01-05"]},
      {"shifts": ["off", "A"]})
def rotation(anchor: str, pattern: list[str], dates: list[str]) -> dict:
    require(pattern and all(0 < len(s) <= 80 for s in pattern), "Use 1 to 80 character shift names")
    origin = _date(anchor)
    phases = [(d-origin).days % len(pattern) for d in map(_date, dates)]
    shifts = [pattern[i] for i in phases]
    return {"shifts": shifts, "phase": phases, "counts": dict(Counter(shifts))}


@tool("calendar.cadence", "Audit successive ISO timestamps for sample interval jitter, duplicates and clock reversals",
      {"stamps": ["2024-01-01T10:00Z", "2024-01-01T10:01Z", "2024-01-01T09:00Z"], "seconds": 60},
      {"reversed": [2], "deviation": [0, -3720]})
def cadence(stamps: list[str], seconds: float, tolerance: float = 0) -> dict:
    require(len(stamps) >= 2 and 0 <= tolerance < seconds, "Supply at least two stamps with tolerance below the interval")
    times = list(map(_instant, stamps))
    delta = [(b-a).total_seconds() for a, b in zip(times, times[1:])]
    return {"deviation": [x-seconds for x in delta],
            "irregular": [i for i, x in enumerate(delta, 1) if abs(x-seconds) > tolerance],
            "reversed": [i for i, x in enumerate(delta, 1) if x < 0],
            "duplicates": [i for i, x in enumerate(delta, 1) if x == 0]}


@tool("calendar.meeting_slots", "Find aligned meeting starts between minute bounds avoiding a pooled list of half-open busy intervals",
      {"begin": 540, "end": 660, "busy": [[570, 605]], "duration": 30, "step": 15},
      {"starts": [540, 615, 630]})
def meeting_slots(begin: int, end: int, busy: list, duration: int, step: int) -> dict:
    require(0 <= begin < end <= 1440 and 1 <= duration <= end-begin and 0 < step <= 1440,
            "Use positive duration and step inside a single day in minutes")
    for item in busy:
        require(type(item) is list and len(item) == 2 and all(type(t) is int for t in item) and
                0 <= item[0] < item[1] <= 1440, "Use [start,end] busy intervals")
    starts = [t for t in range(begin, end-duration+1, step)
              if all(b <= t or a >= t+duration for a, b in busy)]
    require(len(starts) <= 512, "Over 512 slots, increase step")
    return {"starts": starts, "count": len(starts)}


@tool("calendar.year_fraction", "Compare Actual/Actual ISDA, Actual/365 fixed, Actual/360 and 30E/360 day-count fractions",
      {"start": "2023-07-01", "end": "2024-07-01"}, {"days": 366, "thirtyE360": 1})
def year_fraction(start: str, end: str) -> dict:
    a, b = _period(start, end)
    n = (b-a).days
    european = (b.year-a.year)*360+(b.month-a.month)*30+min(30, b.day)-min(30, a.day)
    fraction = 0
    while a < b:
        until = b if b.year == a.year else date(a.year+1, 1, 1)
        fraction += (until-a).days/(366 if isleap(a.year) else 365)
        a = until
    return {"days": n, "actualActual": fraction, "actual365": n/365, "actual360": n/360, "thirtyE360": european/360}
