"""Standards-based contacts, calendar exports and timed-text workflows."""
import calendar
import datetime as dt
import hashlib
import html
import re
import textwrap
from lab_core import artifact, require, tool


def _plain(s):
    require(type(s) is str and s.strip() and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', s),
            'Supply non-empty text without control characters')
    return s.replace('\r\n', '\n').replace('\r', '\n').strip()


def _escape(s):
    return _plain(s).replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def _fold(lines):
    folded = []
    for line in lines:
        current, length = [], 0
        for c in line:
            n = len(c.encode('utf-8'))
            if length + n > 75:
                folded.append(''.join(current))
                current, length = [' '], 1
            current.append(c)
            length += n
        folded.append(''.join(current))
    return '\r\n'.join(folded) + '\r\n'


def _calendar(kind, entries, stamp):
    lines = ['BEGIN:VCALENDAR', 'PRODID:-//Pocket//Calendar 1.0//EN', 'VERSION:2.0', 'CALSCALE:GREGORIAN']
    for i, record in enumerate(entries):
        uid = hashlib.sha256(repr((kind, record, i)).encode('utf8')).hexdigest()[:32]
        lines += ['BEGIN:' + kind, 'UID:' + uid + '@pocket.invalid', 'DTSTAMP:' + _utc(stamp),
                  *record, 'END:' + kind]
    return _fold(lines + ['END:VCALENDAR'])


def _utc(value):
    require(type(value) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', value),
            'Use UTC timestamps like 2026-06-14T13:00:00Z')
    dt.datetime.fromisoformat(value[:-1])
    return value.replace('-', '').replace(':', '')


@tool('doc.ics_events', 'Create an iCalendar ICS schedule from event titles, UTC start/end timestamps and optional locations.',
      {'events': [['Lab', '2026-06-14T13:00:00Z', '2026-06-14T14:15:00Z', 'Room B']]},
      {'events': 1, 'totalMinutes': 75})
def ics_events(events: list, stamp: str = '2000-01-01T00:00:00Z') -> dict:
    require(1 <= len(events) <= 256, 'Use 1–256 event rows')
    entries, seconds = [], 0
    for row in events:
        require(type(row) is list and len(row) in (3, 4), 'Provide title, start, end and optional location')
        start, end = _utc(row[1]), _utc(row[2])
        require(start < end, 'End must follow start')
        seconds += (dt.datetime.fromisoformat(row[2][:-1]) - dt.datetime.fromisoformat(row[1][:-1])).total_seconds()
        entry = ['SUMMARY:' + _escape(row[0]), 'DTSTART:' + start, 'DTEND:' + end]
        if len(row) == 4:
            entry.append('LOCATION:' + _escape(row[3]))
        entries.append(entry)
    return artifact('events.ics', 'text/calendar', _calendar('VEVENT', entries, stamp),
                    events=len(entries), totalMinutes=seconds / 60)


@tool('doc.ics_tasks', 'Export dated to-dos as iCalendar VTODO entries with priority 1–9 and completion status.',
      {'tasks': [['Print copies', '2026-06-14', 3, False], ['Book room', '2026-06-12', 1, True]]},
      {'pending': 1, 'tasks': 2})
def ics_tasks(tasks: list, stamp: str = '2000-01-01T00:00:00Z') -> dict:
    require(1 <= len(tasks) <= 256, 'Use 1–256 task rows')
    entries = []
    for row in tasks:
        require(type(row) is list and len(row) == 4 and type(row[1]) is str and type(row[2]) is int and
                1 <= row[2] <= 9 and type(row[3]) is bool, 'Each row requires title, YYYY-MM-DD, priority and completed')
        due = dt.date.fromisoformat(row[1]).isoformat().replace('-', '')
        entries.append(['SUMMARY:' + _escape(row[0]), 'DUE;VALUE=DATE:' + due, 'PRIORITY:' + str(row[2]),
                        'STATUS:' + ('COMPLETED' if row[3] else 'NEEDS-ACTION')])
    return artifact('tasks.ics', 'text/calendar', _calendar('VTODO', entries, stamp),
                    tasks=len(tasks), pending=sum(not row[3] for row in tasks))


@tool('doc.vcard_create', 'Create a portable vCard 3.0 VCF address book from first name, family name, email and phone rows.',
      {'contacts': [['Kim', 'Lee', 'kim@example.org', ''], ['Maya', 'Lin', '', '+1 555 0102']]},
      {'contacts': 2, 'phones': 1})
def vcard_create(contacts: list) -> dict:
    require(contacts, 'Provide contact rows')
    lines = []
    for record in contacts:
        require(type(record) is list and len(record) == 4 and all(type(v) is str for v in record),
                'Each contact has four text fields')
        first, last, email, phone = record
        require(email or phone, 'Include email or phone')
        name = _escape(first + ' ' + last)
        lines += ['BEGIN:VCARD', 'VERSION:3.0', 'N:' + (_escape(last) if last else '') + ';' +
                  (_escape(first) if first else '') + ';;;', 'FN:' + name]
        if email:
            require(re.fullmatch(r'[^@\s,;\\]+@[^@\s,;\\]+', email), 'Invalid email')
            lines.append('EMAIL;TYPE=INTERNET:' + email)
        if phone:
            require(re.fullmatch(r'\+?[0-9 ().-]{3,32}', phone) and re.search(r'[0-9]', phone), 'Invalid phone')
            lines.append('TEL;TYPE=VOICE:' + phone)
        lines.append('END:VCARD')
    return artifact('contacts.vcf', 'text/vcard', _fold(lines), contacts=len(contacts),
                    phones=sum(bool(row[3]) for row in contacts))


@tool('doc.vcard_index', 'Read display names, phones and emails from plain UTF-8 vCard 3 or 4 text with folded lines.',
      {'text': 'BEGIN:VCARD\nVERSION:3.0\nFN:Kai\nEMAIL:kai@example.org\nEND:VCARD'},
      {'contacts': 1, 'emails': 1})
def vcard_index(text: str) -> dict:
    rows, row = [], None
    for line in re.sub(r'\r?\n[ \t]', '', text).splitlines():
        if not line.strip():
            continue
        prop, sep, value = line.partition(':')
        require(sep and 'ENCODING=' not in prop.upper(), 'Only plain vCard properties are supported')
        key = prop.split(';')[0].split('.')[-1].upper()
        if key == 'BEGIN' and value.upper() == 'VCARD':
            require(row is None, 'Unexpected nested card')
            row = {'name': '', 'phones': [], 'emails': []}
            continue
        require(row is not None, 'Expected BEGIN:VCARD')
        value = re.sub(r'\\([nN,;\\])', lambda m: '\n' if m[1] in 'nN' else m[1], value)
        if key == 'FN':
            row['name'] = value
        elif key in ('EMAIL', 'TEL'):
            row['phones' if key == 'TEL' else 'emails'].append(value)
        elif key == 'END':
            require(value.upper() == 'VCARD' and row['name'], 'Missing FN or END:VCARD')
            rows.append(row)
            row = None
    require(rows and row is None, 'Expected complete cards')
    return {'rows': rows, 'contacts': len(rows), 'emails': sum(len(row['emails']) for row in rows)}


@tool('print.month', 'Create a printable month calendar with Monday-first weeks, date labels and editable notes space.',
      {'year': 2024, 'month': 2, 'events': {'29': 'Leap day'}}, {'days': 29, 'weeks': 5})
def month(year: int, month: int, events: dict) -> dict:
    require(1 <= month <= 12 and 1 <= year <= 9999, 'Use a valid month and year')
    days = calendar.monthrange(year, month)[1]
    require(events.keys() <= {str(i) for i in range(1, days+1)} and all(
        type(v) is str and len(v) <= 60 for v in events.values()), 'Map day numbers to notes up to 60 characters')
    rows = calendar.Calendar().monthdayscalendar(year, month)
    body = ['<table><tr>' + ''.join(f'<th>{d}</th>' for d in 'Mon Tue Wed Thu Fri Sat Sun'.split()) + '</tr>']
    for week in rows:
        cells = [f'<td><b>{i}</b><div>{html.escape(events.get(str(i), ""))}</div></td>' if i else '<td></td>' for i in week]
        body.append('<tr>' + ''.join(cells) + '</tr>')
    from lab_files import _page
    title = 'January February March April May June July August September October November December'.split()[month-1]
    return _page('calendar', f'{title} {year:04}', ''.join(body) + '</table>',
                 '@page{size:landscape}table{table-layout:fixed}td{border:1px solid #bfcfd2;height:5.8em;font-size:14px}div{font-size:12px}',
                 days=days, weeks=len(rows))


_CUES = [[250, 1800, 'Welcome.'], [2100, 3500, 'Let us begin.']]
_SRT = '1\n00:00:00,250 --> 00:00:01,800\nWelcome.\n\n2\n00:00:02,100 --> 00:00:03,500\nLet us begin.\n'


def _cues(cues):
    require(cues, 'Supply at least one caption')
    result = []
    for row in cues:
        require(type(row) is list and len(row) == 3 and type(row[0]) is int and type(row[1]) is int
                and 0 <= row[0] < row[1] < 360000000, 'Use [startMs, endMs, text] under 100 hours')
        text = _plain(row[2])
        require(all(s.strip() for s in text.split('\n')) and '-->' not in text, 'Remove blank lines or timing markers')
        require(not result or row[0] >= result[-1][0], 'Order cues by start time')
        result.append([row[0], row[1], text])
    return result


def _clock(ms, sep=','):
    seconds, millis = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02}{sep}{millis:03}'


def _read_time(value):
    match = re.fullmatch(r'([0-9]{2}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})', value)
    require(match, 'Expected HH:MM:SS,mmm')
    h, m, s, ms = map(int, match.groups())
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def _read_srt(text):
    rows = []
    for block in re.split(r'\n(?:[ \t]*\n)+', _plain(text.lstrip('\ufeff'))):
        lines = block.split('\n')
        require(len(lines) >= 3 and lines[0].strip().isdigit(), 'Expected numbered SRT cues with blank line separators')
        times = lines[1].split('-->')
        require(len(times) == 2, 'Missing cue timing')
        rows.append([*(_read_time(t.strip()) for t in times), '\n'.join(lines[2:])])
    require(len(rows) <= 512, 'Use at most 512 cues')
    return _cues(rows)


@tool('caption.srt_create', 'Write SubRip SRT subtitles from millisecond start, end and plain text cue rows.',
      {'cues': _CUES}, {'count': 2, 'lastEndMs': 3500})
def srt_create(cues: list) -> dict:
    rows = _cues(cues)
    require(all('<' not in s and '>' not in s for _, _, s in rows), 'Use plain text without angle brackets')
    data = '\n'.join(f'{i}\n{_clock(a)} --> {_clock(b)}\n{s}\n' for i, (a, b, s) in enumerate(rows, 1))
    return artifact('subtitles.srt', 'application/x-subrip', data, count=len(rows), lastEndMs=rows[-1][1])


@tool('caption.srt_read', 'Read numbered SubRip text into ordered millisecond ranges and multiline caption rows.',
      {'text': _SRT}, {'cues': _CUES})
def srt_read(text: str) -> dict:
    rows = _read_srt(text)
    return {'count': len(rows), 'cues': rows, 'durationMs': max(b for _, b, _ in rows)-rows[0][0]}


@tool('caption.webvtt', 'Create a browser WebVTT text track with escaped literal cue text and alignment.',
      {'cues': _CUES, 'align': 'start'}, {'count': 2, 'firstTime': '00:00:00.250'})
def webvtt(cues: list, align: str = 'center') -> dict:
    require(align in ('start', 'end', 'center', 'left', 'right'), 'Unknown cue alignment')
    rows = _cues(cues)
    def timestamp(ms):
        return _clock(ms, '.')
    blocks = [f'{timestamp(a)} --> {timestamp(b)} align:{align}\n{html.escape(s, quote=False)}\n' for a, b, s in rows]
    return artifact('track.vtt', 'text/vtt', 'WEBVTT\n\n' + '\n'.join(blocks),
                    count=len(rows), firstTime=timestamp(rows[0][0]))


@tool('caption.retime', 'Correct subtitle offset and clock drift by multiplying SRT times before adding milliseconds.',
      {'text': _SRT, 'offsetMs': -100, 'scale': 2}, {'firstStartMs': 400, 'lastEndMs': 6900})
def retime(text: str, offsetMs: int, scale: float = 1.0) -> dict:
    require(0.01 <= scale <= 100, 'Choose scale between 0.01 and 100')
    rows = [[round(a*scale) + offsetMs, round(b*scale) + offsetMs, s] for a, b, s in _read_srt(text)]
    return {**srt_create(rows), 'firstStartMs': rows[0][0]}


@tool('caption.audit', 'Find overlapping subtitles, short cues, excessive reading speeds and overlong caption lines.',
      {'cues': [[0, 500, 'Short'], [350, 2100, 'Overlaps']]}, {'overlap': [2], 'brief': [1]})
def audit(cues: list, maxCps: float = 18, maxWidth: int = 42, minMs: int = 1000) -> dict:
    require(maxCps > 0 and maxWidth > 0 and minMs > 0, 'Use positive limits')
    end = 0
    out = {key: [] for key in ('overlap', 'brief', 'longLine', 'fast')}
    for i, (a, b, s) in enumerate(_cues(cues), 1):
        if a < end:
            out['overlap'].append(i)
        if b-a < minMs:
            out['brief'].append(i)
        if len(s.replace('\n', ' ')) * 1000 > (b-a)*maxCps:
            out['fast'].append(i)
        if any(len(line) > maxWidth for line in s.splitlines()):
            out['longLine'].append(i)
        end = max(end, b)
    return {**out, 'flagged': sorted(set().union(*out.values()))}


@tool('caption.transcript', 'Merge adjacent timed captions into transcript paragraphs separated by pauses.',
      {'cues': _CUES, 'pauseMs': 800}, {'paragraphs': ['Welcome. Let us begin.']})
def transcript(cues: list, pauseMs: int = 1200) -> dict:
    require(pauseMs >= 0, 'Use a nonnegative pause threshold')
    paragraphs, starts, end = [], [], 0
    for a, b, s in _cues(cues):
        text = ' '.join(s.split())
        if not paragraphs or a-end >= pauseMs:
            paragraphs.append(text)
            starts.append(a)
        else:
            paragraphs[-1] += ' ' + text
        end = max(b, end)
    return {'paragraphs': paragraphs, 'startsMs': starts, 'text': '\n\n'.join(paragraphs)}


@tool('caption.segment', 'Wrap a transcript into timed subtitle cues with line limits and character-weighted durations.',
      {'text': 'One two three four', 'durationMs': 5000, 'width': 10, 'lines': 1},
      {'count': 2, 'cues': [[0, 2059, 'One two'], [2059, 5000, 'three four']]})
def segment(text: str, durationMs: int, width: int = 40, lines: int = 2) -> dict:
    require(8 <= width <= 120 and 1 <= lines <= 4 and 0 < durationMs < 360000000,
            'Use 8–120 characters, 1–4 lines, and less than 100 hours')
    wrapped = textwrap.wrap(' '.join(_plain(text).split()), width)
    parts = ['\n'.join(wrapped[i:i+lines]) for i in range(0, len(wrapped), lines)]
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
