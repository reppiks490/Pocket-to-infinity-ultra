"""Selected Astral T216 transcript and segmentation operations.
Source cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4, lab_files_time.py blob 344e028e56742580bf65ddabe28f47f7ece5f6ef.
Caller supplied text only. Portable segmentation explicitly avoids hyphen-specific word splitting.
"""
import re,textwrap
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

def transcript(cues: list, pauseMs: int=1200) -> dict:
    require(pauseMs >= 0, 'Use a nonnegative pause threshold')
    paragraphs, starts, end = ([], [], 0)
    for a, b, s in _cues(cues):
        text = ' '.join(s.split())
        if not paragraphs or a - end >= pauseMs:
            paragraphs.append(text)
            starts.append(a)
        else:
            paragraphs[-1] += ' ' + text
        end = max(b, end)
    return {'paragraphs': paragraphs, 'startsMs': starts, 'text': '\n\n'.join(paragraphs)}

def segment(text: str, durationMs: int, width: int=40, lines: int=2) -> dict:
    require(8 <= width <= 120 and 1 <= lines <= 4 and (0 < durationMs < 360000000), 'Use 8–120 characters, 1–4 lines, and less than 100 hours')
    wrapped = [line.strip() for line in textwrap.wrap(' '.join(_plain(text).split()), width, break_on_hyphens=False)]
    parts = ['\n'.join(wrapped[i:i + lines]) for i in range(0, len(wrapped), lines)]
    require(1 <= len(parts) <= 512, 'Use up to 512 cues')
    total = sum(map(len, parts))
    used = start = 0
    cues = []
    for s in parts:
        used += len(s)
        end = round(durationMs * used / total)
        cues.append([start, end, s])
        start = end
    return {'cues': _cues(cues), 'count': len(cues)}

def fields(a,keys):
 require(type(a) is dict and set(a)==set(keys))
def integer(v,lo,hi):
 require(type(v) is int and lo<=v<=hi);return v
def valid_text(v,cap):
 require(type(v) is str and 1<=len(v)<=cap and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x85\u2028\u2029\ud800-\udfff\ufffe\uffff]',v));return v
def checked_transcript(a):
 fields(a,('cues','pauseMs'));v=a['cues'];require(type(v) is list and 1<=len(v)<=128)
 for x in v:
  require(type(x) is list and len(x)==3);valid_text(x[2],512)
 require(sum(len(x[2]) for x in v)<=24000)
 return transcript(v,integer(a['pauseMs'],0,360000000))
def checked_segment(a):
 fields(a,('text','durationMs','width','lines'))
 result=segment(valid_text(a['text'],12000),integer(a['durationMs'],1,359999999),integer(a['width'],8,120),integer(a['lines'],1,4))
 require(result['count']<=128 and sum(len(x[2]) for x in result['cues'])<=24000)
 return result
OPERATIONS={'caption.transcript':checked_transcript,'caption.segment':checked_segment}
