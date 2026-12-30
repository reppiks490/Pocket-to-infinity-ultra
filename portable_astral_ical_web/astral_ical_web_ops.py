"""Selected Astral T216 iCalendar file functions, no actual calendar writes, invites or contacts.
Source cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4 lab_files_time.py blob 344e028e56742580bf65ddabe28f47f7ece5f6ef.
Portable calendar UID uses compact UTF-8 JSON record hash instead of Python repr; stable within this interface.
"""
import re,datetime as dt,hashlib,json,base64
def require(ok,reason="Invalid bounded calendar artifact input"):
 if not ok:raise ValueError(reason)
def artifact(name,mime,data,**metadata):
 raw=data.encode("utf-8");require(0<len(raw)<=85000)
 return {**metadata,"file":{"name":name,"mime":mime,"base64":base64.b64encode(raw).decode("ascii")},"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def _plain(s):
    require(type(s) is str and s.strip() and (not re.search('[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]', s)), 'Supply non-empty text without control characters')
    return s.replace('\r\n', '\n').replace('\r', '\n').strip()

def _escape(s):
    return _plain(s).replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')

def _fold(lines):
    folded = []
    for line in lines:
        current, length = ([], 0)
        for c in line:
            n = len(c.encode('utf-8'))
            if length + n > 75:
                folded.append(''.join(current))
                current, length = ([' '], 1)
            current.append(c)
            length += n
        folded.append(''.join(current))
    return '\r\n'.join(folded) + '\r\n'

def _calendar(kind, entries, stamp):
    lines = ['BEGIN:VCALENDAR', 'PRODID:-//Pocket//Calendar 1.0//EN', 'VERSION:2.0', 'CALSCALE:GREGORIAN']
    for i, record in enumerate(entries):
        uid = hashlib.sha256(json.dumps([kind,record,i],ensure_ascii=False,separators=(',',':')).encode('utf8')).hexdigest()[:32]
        lines += ['BEGIN:' + kind, 'UID:' + uid + '@pocket.invalid', 'DTSTAMP:' + _utc(stamp), *record, 'END:' + kind]
    return _fold(lines + ['END:VCALENDAR'])

def _utc(value):
    require(type(value) is str and re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', value), 'Use UTC timestamps like 2026-06-14T13:00:00Z')
    dt.datetime.fromisoformat(value[:-1])
    return value.replace('-', '').replace(':', '')

def ics_events(events: list, stamp: str='2000-01-01T00:00:00Z') -> dict:
    require(1 <= len(events) <= 256, 'Use 1–256 event rows')
    entries, seconds = ([], 0)
    for row in events:
        require(type(row) is list and len(row) in (3, 4), 'Provide title, start, end and optional location')
        start, end = (_utc(row[1]), _utc(row[2]))
        require(start < end, 'End must follow start')
        seconds += (dt.datetime.fromisoformat(row[2][:-1]) - dt.datetime.fromisoformat(row[1][:-1])).total_seconds()
        entry = ['SUMMARY:' + _escape(row[0]), 'DTSTART:' + start, 'DTEND:' + end]
        if len(row) == 4:
            entry.append('LOCATION:' + _escape(row[3]))
        entries.append(entry)
    return artifact('events.ics', 'text/calendar', _calendar('VEVENT', entries, stamp), events=len(entries), totalMinutes=seconds / 60)

def ics_tasks(tasks: list, stamp: str='2000-01-01T00:00:00Z') -> dict:
    require(1 <= len(tasks) <= 256, 'Use 1–256 task rows')
    entries = []
    for row in tasks:
        require(type(row) is list and len(row) == 4 and (type(row[1]) is str) and (type(row[2]) is int) and (1 <= row[2] <= 9) and (type(row[3]) is bool), 'Each row requires title, YYYY-MM-DD, priority and completed')
        due = dt.date.fromisoformat(row[1]).isoformat().replace('-', '')
        entries.append(['SUMMARY:' + _escape(row[0]), 'DUE;VALUE=DATE:' + due, 'PRIORITY:' + str(row[2]), 'STATUS:' + ('COMPLETED' if row[3] else 'NEEDS-ACTION')])
    return artifact('tasks.ics', 'text/calendar', _calendar('VTODO', entries, stamp), tasks=len(tasks), pending=sum((not row[3] for row in tasks)))

def fields(a,keys):
 require(type(a) is dict and set(a)==set(keys))
def text(v,cap=160):
 require(type(v) is str and 1<=len(v)<=cap and v.strip() and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x85\u2028\u2029\ud800-\udfff\ufffe\uffff]',v));return v
def checked_events(a):
 fields(a,('events','stamp'));_utc(a['stamp']);v=a['events'];require(type(v) is list and 1<=len(v)<=128)
 labels=[]
 for row in v:
  require(type(row) is list and len(row) in (3,4));labels.append(text(row[0]));_utc(row[1]);_utc(row[2])
  if len(row)==4:labels.append(text(row[3]))
 require(sum(map(len,labels))<=10000);return ics_events(v,a['stamp'])
def checked_tasks(a):
 fields(a,('tasks','stamp'));_utc(a['stamp']);v=a['tasks'];require(type(v) is list and 1<=len(v)<=128)
 labels=[]
 for row in v:
  require(type(row) is list and len(row)==4);labels.append(text(row[0]));require(type(row[1]) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',row[1]));dt.date.fromisoformat(row[1])
 require(sum(map(len,labels))<=10000);return ics_tasks(v,a['stamp'])
OPERATIONS={'doc.ics_events':checked_events,'doc.ics_tasks':checked_tasks}
