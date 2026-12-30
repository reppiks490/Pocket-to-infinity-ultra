"""Selected bounded first-party Astral T-216 timed text formats; no audio, media retrieval or filesystem access.
Source cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4, lab_files_time.py blob 344e028e56742580bf65ddabe28f47f7ece5f6ef.
Existing ULTRA native IDs ported to web; not new distinct native capabilities.
"""
import re,html,base64,hashlib,math
def require(ok,reason="Invalid bounded caption input"):
 if not ok:raise ValueError(reason)
def artifact(name,mime,data,**metadata):
 raw=data.encode("utf-8")
 require(0<len(raw)<=85000)
 return {**metadata,"file":{"name":name,"mime":mime,"base64":base64.b64encode(raw).decode("ascii")},"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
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

def _clock(ms, sep=','):
    seconds, millis = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02}{sep}{millis:03}'

def _read_time(value):
    match = re.fullmatch('([0-9]{2}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})', value)
    require(match, 'Expected HH:MM:SS,mmm')
    h, m, s, ms = map(int, match.groups())
    return ((h * 60 + m) * 60 + s) * 1000 + ms

def _read_srt(text):
    rows = []
    for block in re.split('\\n(?:[ \\t]*\\n)+', _plain(text.lstrip('\ufeff'))):
        lines = block.split('\n')
        require(len(lines) >= 3 and lines[0].strip().isdigit(), 'Expected numbered SRT cues with blank line separators')
        times = lines[1].split('-->')
        require(len(times) == 2, 'Missing cue timing')
        rows.append([*(_read_time(t.strip()) for t in times), '\n'.join(lines[2:])])
    require(len(rows) <= 512, 'Use at most 512 cues')
    return _cues(rows)

def srt_create(cues: list) -> dict:
    rows = _cues(cues)
    require(all(('<' not in s and '>' not in s for _, _, s in rows)), 'Use plain text without angle brackets')
    data = '\n'.join((f'{i}\n{_clock(a)} --> {_clock(b)}\n{s}\n' for i, (a, b, s) in enumerate(rows, 1)))
    return artifact('subtitles.srt', 'application/x-subrip', data, count=len(rows), lastEndMs=rows[-1][1])

def srt_read(text: str) -> dict:
    rows = _read_srt(text)
    return {'count': len(rows), 'cues': rows, 'durationMs': max((b for _, b, _ in rows)) - rows[0][0]}

def webvtt(cues: list, align: str='center') -> dict:
    require(align in ('start', 'end', 'center', 'left', 'right'), 'Unknown cue alignment')
    rows = _cues(cues)

    def timestamp(ms):
        return _clock(ms, '.')
    blocks = [f'{timestamp(a)} --> {timestamp(b)} align:{align}\n{html.escape(s, quote=False)}\n' for a, b, s in rows]
    return artifact('track.vtt', 'text/vtt', 'WEBVTT\n\n' + '\n'.join(blocks), count=len(rows), firstTime=timestamp(rows[0][0]))

def retime(text: str, offsetMs: int, scale: float=1.0) -> dict:
    require(0.01 <= scale <= 100, 'Choose scale between 0.01 and 100')
    rows = [[round(a * scale) + offsetMs, round(b * scale) + offsetMs, s] for a, b, s in _read_srt(text)]
    return {**srt_create(rows), 'firstStartMs': rows[0][0]}

def audit(cues: list, maxCps: float=18, maxWidth: int=42, minMs: int=1000) -> dict:
    require(maxCps > 0 and maxWidth > 0 and (minMs > 0), 'Use positive limits')
    end = 0
    out = {key: [] for key in ('overlap', 'brief', 'longLine', 'fast')}
    for i, (a, b, s) in enumerate(_cues(cues), 1):
        if a < end:
            out['overlap'].append(i)
        if b - a < minMs:
            out['brief'].append(i)
        if len(s.replace('\n', ' ')) * 1000 > (b - a) * maxCps:
            out['fast'].append(i)
        if any((len(line) > maxWidth for line in s.splitlines())):
            out['longLine'].append(i)
        end = max(end, b)
    return {**out, 'flagged': sorted(set().union(*out.values()))}

# Closed literal input contracts; narrow to a portable common text subset.
def fields(a,keys):
 require(type(a) is dict and set(a)==set(keys))
def text_bound(v,cap):
 require(type(v) is str and 1<=len(v)<=cap and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x85\u2028\u2029\ud800-\udfff\ufffe\uffff]',v))
 return v
def rows_bound(v):
 require(type(v) is list and 1<=len(v)<=128)
 for x in v:
  require(type(x) is list and len(x)==3);text_bound(x[2],512)
 require(sum(len(x[2]) for x in v)<=24000)
 return _cues(v)
def srt_bound(v):
 v=text_bound(v,40000)
 s=_plain(v.lstrip('\ufeff'))
 blocks=re.split(r'\n(?:[ \t]*\n)+',s)
 require(len(blocks)<=128 and all(re.fullmatch(r'[0-9]{1,6}',b.split('\n')[0].strip()) for b in blocks))
 return rows_bound(_read_srt(v))
def int_range(v,lo,hi):
 require(type(v) is int and lo<=v<=hi);return v
def real_range(v,lo,hi):
 require(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi);return v
def checked_create(a):
 fields(a,('cues',));return srt_create(rows_bound(a['cues']))
def checked_read(a):
 fields(a,('text',));srt_bound(a['text']);return srt_read(a['text'])
def checked_vtt(a):
 fields(a,('cues','align'));return webvtt(rows_bound(a['cues']),a['align'])
def checked_retime(a):
 fields(a,('text','offsetMs','scale'))
 srt_bound(a['text'])
 return retime(a['text'],int_range(a['offsetMs'],-360000000,360000000),real_range(a['scale'],0.01,100))
def checked_audit(a):
 fields(a,('cues','maxCps','maxWidth','minMs'))
 return audit(rows_bound(a['cues']),real_range(a['maxCps'],0.1,1000),int_range(a['maxWidth'],1,512),int_range(a['minMs'],1,360000000))
OPERATIONS={'caption.srt_create':checked_create,'caption.srt_read':checked_read,'caption.webvtt':checked_vtt,'caption.retime':checked_retime,'caption.audit':checked_audit}
