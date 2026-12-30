"""Reviewed Astral T-216 timed text excerpts (user-supplied captions only).
Source cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4, cutroom blob d5287e426b0c72602b7c160c6ce06122f802b891, time blob 344e028e56742580bf65ddabe28f47f7ece5f6ef.
"""
import re
def require(ok,reason="Invalid bounded caption input"):
 if not ok:raise ValueError(reason)

def _plain(s):
    require(type(s) is str and s.strip() and (not re.search('[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]', s)), 'Supply non-empty text without control characters')
    return s.replace('\r\n', '\n').replace('\r', '\n').strip()

def _cues(cues):
    require(cues, 'Supply at least one caption')
    result = []
    for row in cues:
        require(type(row) is list and len(row) == 3 and (type(row[0]) is int) and (type(row[1]) is int) and (0 <= row[0] < row[1] < 360000000), 'Use [startMs, endMs, text] under 100 hours')
        text = _plain(row[2])
        require(all((s.strip() for s in text.split('\n'))) and '-->' not in text, 'Remove blank lines or timing markers')
        require(not result or row[0] >= result[-1][0], 'Order cues by start time')
        result.append([row[0], row[1], text])
    return result

def _round_ratio(n,d,places):
    q,r=divmod(n*10**places,d)
    if 2*r>d or (2*r==d and q%2):q+=1
    return q/(10**places)

def coverage(cues: list, duration_ms: int=0, minimum_gap: int=500):
    rows = _cues(cues)
    end = max((b for a, b, t in rows))
    require(duration_ms == 0 or end <= duration_ms <= 360000000)
    require(0 <= minimum_gap <= 360000000)
    duration = duration_ms or end
    events = {0: 0, duration: 0}
    for a, b, _ in rows:
        events[a] = events.get(a, 0) + 1
        events[b] = events.get(b, 0) - 1
    active = peak = prev = busy = overlap = 0
    gaps = []
    for at, delta in sorted(events.items()):
        span = at - prev
        if active:
            busy += span
        elif span and span >= minimum_gap:
            gaps.append([prev, at])
        if active > 1:
            overlap += span
        active += delta
        peak = max(peak, active)
        prev = at
    words = sum((len(s.split()) for _, _, s in rows))
    return dict(occupied_ms=busy, overlap_ms=overlap, silence_ms=duration - busy, peak=peak, duration_ms=duration, coverage_percent=_round_ratio(100*busy,duration,3), words=words, words_per_covered_minute=_round_ratio(60000*words,busy,2), gaps=gaps)

def cut(cues: list, start_ms: int, end_ms: int, rebase: bool=True):
    require(0 <= start_ms < end_ms <= 360000000)
    offset = start_ms if rebase else 0
    result = []
    kept = []
    for i, (a, b, t) in enumerate(_cues(cues), 1):
        if a < end_ms and b > start_ms:
            result.append([max(a, start_ms) - offset, min(b, end_ms) - offset, t])
            kept.append(i)
    require(result, 'No caption intersects that interval')
    return dict(cues=result, kept=kept, duration_ms=end_ms - start_ms)

def clear_overlaps(cues: list, gap_ms: int=0, min_duration_ms: int=200):
    require(0 <= gap_ms <= 2000 and 1 <= min_duration_ms <= 60000)
    rows = _cues(cues)
    changed = []
    out = []
    lost = 0
    for i, (a, b, s) in enumerate(rows):
        end = min(b, rows[i + 1][0] - gap_ms) if i + 1 < len(rows) else b
        if end != b:
            require(end - a >= min_duration_ms, 'Review simultaneous or closely spaced speech manually')
            changed.append(i + 1)
            lost += b - end
        out.append([a, end, s])
    return dict(cues=out, changed=changed, removed_ms=lost)

def frames(cues: list, numerator: int=30000, denominator: int=1001):
    require(1 <= denominator <= 10000 and denominator <= numerator <= 240 * denominator)

    def nearest(n, d):
        return (2 * n + d) // (2 * d)
    out = []
    indexes = []
    worst = 0
    for a, b, text in _cues(cues):
        i, j = [nearest(t * numerator, 1000 * denominator) for t in (a, b)]
        require(i < j, 'Cue shorter than one frame after rounding')
        t, u = [nearest(x * 1000 * denominator, numerator) for x in (i, j)]
        require(u < 360000000)
        worst = max(worst, abs(t - a), abs(u - b))
        indexes.append([i, j])
        out.append([t, u, text])
    return dict(cues=out, frames=indexes, max_error_ms=worst, numerator=numerator, denominator=denominator)

def fields(a,keys):
    require(type(a) is dict and set(a)==set(keys))
def checked_cues(a):
    v=a['cues']
    require(type(v) is list and 1<=len(v)<=128 and all(type(x) is list and len(x)==3 and type(x[2]) is str and 1<=len(x[2])<=512 and all(not 0xd800<=ord(c)<=0xdfff for c in x[2]) for x in v))
    require(sum(len(x[2]) for x in v)<=24000)
    return v
def integer(a,k):
    v=a[k];require(type(v) is int);return v
def checked_coverage(a):
    fields(a,('cues','duration_ms','minimum_gap'));return coverage(checked_cues(a),integer(a,'duration_ms'),integer(a,'minimum_gap'))
def checked_cut(a):
    fields(a,('cues','start_ms','end_ms','rebase'));require(type(a['rebase']) is bool);return cut(checked_cues(a),integer(a,'start_ms'),integer(a,'end_ms'),a['rebase'])
def checked_clear(a):
    fields(a,('cues','gap_ms','min_duration_ms'));return clear_overlaps(checked_cues(a),integer(a,'gap_ms'),integer(a,'min_duration_ms'))
def checked_frames(a):
    fields(a,('cues','numerator','denominator'));return frames(checked_cues(a),integer(a,'numerator'),integer(a,'denominator'))
OPERATIONS={'caption.coverage':checked_coverage,'caption.cut':checked_cut,'caption.clear_overlaps':checked_clear,'caption.frames':checked_frames}
