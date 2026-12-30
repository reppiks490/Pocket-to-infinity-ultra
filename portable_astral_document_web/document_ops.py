"""Selected first-party Astral document formats; no file reads/writes, resource fetches or execution.
Source cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4, lab_files blob 143ccfb060b6113aca5b33e9cc5b2be93e09db0e, delimited blob 2da8b2de1057be30912f2f4fe5bec6b772fc48b7.
Five existing ULTRA native operations ported to Web, not new distinct ULTRA IDs.
"""
import base64,hashlib,html,struct,io,csv,re,unicodedata
_XML='<?xml version="1.0" encoding="UTF-8"?>'
def require(ok,reason="Invalid bounded document input"):
 if not ok:raise ValueError(reason)
def artifact(name,mime,data,**metadata):
 raw=data.encode("utf-8") if isinstance(data,str) else bytes(data)
 require(0<len(raw)<=85000,"Artifact exceeds bound")
 return {**metadata,"file":{"name":name,"mime":mime,"base64":base64.b64encode(raw).decode("ascii")},"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def _esc(value):
    s = str(value)
    require(not re.search('[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f\\ud800-\\udfff\\ufffe\\uffff]', s), 'Unsupported control character')
    return html.escape(s)

def _check_lines(values):
    require(values and all((line.strip() for line in values)), 'Provide non-empty text')

def _check_table(headers, rows):
    _check_lines(headers)
    require(1 <= len(headers) <= 64 and 1 <= len(rows) <= 500 and (len(rows) * len(headers) <= 4000), 'Table requires 1–64 columns, 1–500 rows, at most 4000 data cells')
    if type(rows[0]) is dict:
        require(len(set(headers)) == len(headers) and all((type(r) is dict and r.keys() == set(headers) for r in rows)), 'Record keys must match the headers')
        rows = [[r[k] for k in headers] for r in rows]
    for row in rows:
        require(type(row) is list and len(row) == len(headers) and all((x is None or type(x) in (str, int, float, bool) for x in row)), 'Each row must contain one literal value per header')
    return rows

def rtf_create(recipient: str, body: list[str], sender: str, address: str='') -> dict:
    _check_lines([recipient, sender, *body])
    require(body, 'Provide letter content')

    def rtf(s):
        pieces = []
        for n, in struct.iter_unpack('<h', s.replace('\r\n', '\n').encode('utf-16-le')):
            if 32 <= n < 127:
                pieces.append(('\\' if chr(n) in '{}\\' else '') + chr(n))
            elif n in (10, 13):
                pieces.append('\\line ')
            else:
                pieces.append('\\u%d?' % n)
        return ''.join(pieces)
    lines = ([address] if address else []) + ['Dear ' + recipient + ',', *body, 'Sincerely,\n' + sender]
    data = '{\\rtf1\\ansi\\uc1{\\fonttbl{\\f0 Arial;}}\\f0\\fs24\\sa220 ' + '\\par '.join(map(rtf, lines)) + '}'
    return artifact('letter.rtf', 'application/rtf', data, paragraphs=len(body), recipient=recipient)

def _page(name, title, body, extra_css='', **meta):
    _check_lines([title])
    css = '*{box-sizing:border-box}body{font:16px/1.5 system-ui;color:#1f3449;margin:5% auto;\n    max-width:900px;padding:1em}h1,h2{line-height:1.15}h2,th,summary{color:#146b62}\n    td,th{padding:.6em;text-align:left;border-bottom:1px solid #bfcfd2;vertical-align:top}\n    table{width:100%;border-collapse:collapse}tr:nth-child(even){background:#f2f6f8}\n    tr,li,details{break-inside:avoid}main{overflow-wrap:anywhere}summary{cursor:pointer;font-weight:bold}\n    @media print{body{margin:0;padding:0}h2{break-after:avoid}}'
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>{_esc(title)}</title><style>{css}{extra_css}</style><body><main><h1>{_esc(title)}</h1>{body}</main></body></html>"""
    return artifact(name + '.html', 'text/html;charset=utf-8', page, **meta)

def web_table(title: str, headers: list[str], rows: list) -> dict:
    rows = _check_table(headers, rows)
    head = ''.join((f'<th scope="col">{_esc(k)}</th>' for k in headers))
    data = ''.join(('<tr>' + ''.join((f"<td>{(_esc(v) if v is not None else '')}</td>" for v in row)) + '</tr>' for row in rows))
    return _page('table', title, f'<table><thead><tr>{head}</tr></thead><tbody>{data}</tbody></table>', cells=len(rows) * len(headers))

def slide_deck(title: str, slides: list) -> dict:
    require(1 <= len(slides) <= 60 and len(title) <= 60, 'Use 1–60 slides and a short title')
    body, count = ([], 0)
    for i, slide in enumerate(slides, 1):
        require(type(slide) is list and 2 <= len(slide) <= 6 and all((type(s) is str and s.strip() and (len(s) <= 60) for s in slide)), 'Use a heading and 1–5 bullets of up to 60 characters each')
        bullets = ''.join((f'<li>{_esc(s)}</li>' for s in slide[1:]))
        body.append(f'<section><small>{i:02d} / {len(slides):02d}</small><h2>{_esc(slide[0])}</h2><ul>{bullets}</ul></section>')
        count += len(slide) - 1
    css = '@page{size:landscape}section,h1{padding:6%;border-top:6px solid #146b62;\n    min-height:60vh;break-before:page;margin:0}h1{font-size:3em;break-before:auto}li{font-size:1.2em;margin:.45em 0}\n    @media screen{section,h1{box-shadow:0 1px 15px #0002;margin-bottom:2em}}'
    return _page('slides', title, ''.join(body), css, slides=len(slides) + 1, bullets=count)

def opml_create(topics: list, title: str='Outline') -> dict:
    require(topics, 'Supply outline topics')
    depth = levels = roots = 0
    body = []
    for row in topics:
        require(type(row) is list and len(row) == 2 and (type(row[0]) is int) and (0 <= row[0] <= min(depth, 12)) and (type(row[1]) is str) and row[1].strip(), 'Start at zero and indent one level at a time, up to 12')
        d, topic = row
        roots += d == 0
        body.append('</outline>' * (depth - d) + f'<outline text="{_esc(topic)}">')
        depth = d + 1
        levels = max(levels, depth)
    data = _XML + f'<opml version="2.0"><head><title>{_esc(title)}</title></head><body>' + ''.join(body) + '</outline>' * depth + '</body></opml>'
    return artifact('outline.opml', 'text/x-opml', data, levels=levels, roots=roots, topics=len(topics))

def _literal(value):
    if type(value) != str:
        return (value, False)
    require(not any((ord(ch) < 32 and ch not in '\t\r\n' for ch in value)), 'Invalid control character')
    start = unicodedata.normalize('NFKC', value)
    start = start.lstrip()
    while start and unicodedata.category(start[0]) == 'Cf':
        start = start[1:].lstrip()
    if value.startswith(('\t', '\r', '\n')) or start.startswith(('=', '-', '+', '@')):
        return ("'" + value, True)
    return (value, False)

def delimited_file(headers: list[str], rows: list, delimiter: str='comma', bom: bool=False):
    rows = _check_table(headers, rows)
    options = {'comma': ',', 'semicolon': ';', 'tab': '\t'}
    require(delimiter in options, 'Choose comma, semicolon or tab')
    out = io.StringIO(newline='')
    write = csv.writer(out, delimiter=options[delimiter], quoting=csv.QUOTE_ALL, lineterminator='\r\n')
    protected = 0
    for row in [headers, *rows]:
        cells = []
        for value in row:
            cell, altered = _literal(value)
            protected += int(altered)
            cells.append(cell)
        write.writerow(cells)
    mime = 'text/tab-separated-values' if delimiter == 'tab' else 'text/csv'
    raw = out.getvalue().encode('utf-8-sig' if bom else 'utf-8')
    return artifact('table.tsv' if delimiter == 'tab' else 'table.csv', mime, raw, rows=len(rows), columns=len(headers), delimiter=delimiter, protected=protected, bom=bom)

# Explicit closed arguments, safe bounded literal-only controls.
def fields(a,keys):
    require(type(a) is dict and set(a)==set(keys))
def txt(s,cap=1000,empty=False,single=False):
    require(type(s) is str and len(s)<=cap and (empty or s.strip()) and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff\ufffe\uffff]',s))
    require(not single or not any(c in s for c in '\r\n\t'))
    return s
def seq(v,n):
    require(type(v) is list and 1<=len(v)<=n)
    return v
def table(a):
    headers=seq(a['headers'],24)
    require(len(set(txt(s,80,single=True) for s in headers))==len(headers))
    rows=seq(a['rows'],256)
    require(len(headers)*len(rows)<=2048)
    for row in rows:
        require(type(row) is list and len(row)==len(headers))
        for v in row:
            require(v is None or type(v) is bool or type(v) is int and abs(v)<=10**12 or type(v) is str)
            if type(v) is str:txt(v,512,empty=True)
    require(sum(len(v) for row in rows for v in row if type(v) is str)<=24000)
    return headers,rows
def checked_opml(a):
    fields(a,('topics','title'));topics=seq(a['topics'],128)
    for r in topics:
        require(type(r) is list and len(r)==2);txt(r[1],120,single=True)
    return opml_create(topics,txt(a['title'],120,single=True))
def checked_rtf(a):
    fields(a,('recipient','body','sender','address'))
    body=seq(a['body'],64)
    for s in body:txt(s,1000)
    require(sum(map(len,body))<=12000)
    return rtf_create(txt(a['recipient'],120,single=True),body,txt(a['sender'],120,single=True),txt(a['address'],500,empty=True))
def checked_slides(a):
    fields(a,('title','slides'))
    for row in seq(a['slides'],40):
        require(type(row) is list and 2<=len(row)<=6)
        for s in row:txt(s,60,single=True)
    return slide_deck(txt(a['title'],60,single=True),a['slides'])
def checked_web(a):
    fields(a,('title','headers','rows'));h,r=table(a);return web_table(txt(a['title'],100,single=True),h,r)
def checked_delimited(a):
    fields(a,('headers','rows','delimiter','bom'));h,r=table(a)
    require(type(a['bom']) is bool and type(a['delimiter']) is str)
    return delimited_file(h,r,a['delimiter'],a['bom'])
OPERATIONS={'doc.opml_create':checked_opml,'doc.rtf_create':checked_rtf,'doc.slide_deck':checked_slides,'doc.web_table':checked_web,'doc.delimited_file':checked_delimited}
