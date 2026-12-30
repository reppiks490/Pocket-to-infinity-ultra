"""Portable documents. Fixed package paths, literal text and in-memory bytes only."""
import html
import io
import re
import struct
import textwrap
import zipfile
from lab_core import artifact, require, tool

_XML = '<?xml version="1.0" encoding="UTF-8"?>'
_OFFICE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
_WORD = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
_XL = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
_OO = 'application/vnd.openxmlformats-officedocument.'
_OD = 'application/vnd.oasis.opendocument.'
_SAMPLE = {'title': 'Field report', 'paragraphs': ['Site A', 'Three samples collected.']}
_TABLE = {'headers': ['Site', 'Count'], 'rows': [['A', 14], ['B', 8]]}


def _pack(parts):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        for path, payload in parts.items():
            member = zipfile.ZipInfo(path, (2000, 1, 1, 0, 0, 0))
            member.create_system = 3
            z.writestr(member, payload, compress_type=zipfile.ZIP_STORED if path == 'mimetype' else zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def _esc(value):
    s = str(value)
    require(not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]', s),
            'Unsupported control character')
    return html.escape(s)


def _check_lines(values):
    require(values and all(line.strip() for line in values), 'Provide non-empty text')


def _check_table(headers, rows):
    _check_lines(headers)
    require(1 <= len(headers) <= 64 and 1 <= len(rows) <= 500 and len(rows) * len(headers) <= 4000,
            'Table requires 1–64 columns, 1–500 rows, at most 4000 data cells')
    if type(rows[0]) is dict:
        require(len(set(headers)) == len(headers) and all(type(r) is dict and r.keys() == set(headers) for r in rows),
                'Record keys must match the headers')
        rows = [[r[k] for k in headers] for r in rows]
    for row in rows:
        require(type(row) is list and len(row) == len(headers) and
                all(x is None or type(x) in (str, int, float, bool) for x in row),
                'Each row must contain one literal value per header')
    return rows


def _office(mime, path, content, parts=None):
    def rel(name, target):
        return (_XML + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f'<Relationship Id="rId1" Type="{_OFFICE}/{name}" Target="{target}"/></Relationships>')
    files = {'_rels/.rels': rel('officeDocument', path), path: _XML + content}
    types = {path: mime + '.main+xml'}
    if parts:
        files['xl/_rels/workbook.xml.rels'] = rel('worksheet', 'worksheets/sheet1.xml')
        files['xl/worksheets/sheet1.xml'] = _XML + parts
        types['xl/worksheets/sheet1.xml'] = _OO + 'spreadsheetml.worksheet+xml'
    files['[Content_Types].xml'] = (
        _XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>' +
        ''.join(f'<Override PartName="/{p}" ContentType="{m}"/>' for p, m in types.items()) + '</Types>')
    return _pack(files)


@tool('doc.docx_create', 'Create a Word DOCX report with a title, optional byline and editable paragraphs.',
      _SAMPLE, {'paragraphs': 2, 'title': 'Field report'})
def docx_create(title: str, paragraphs: list[str], author: str = '') -> dict:
    _check_lines([title, *paragraphs])
    require(paragraphs, 'Provide body paragraphs')
    def para(s, size, color, bold=False):
        value = _esc(s.replace('\r\n', '\n').replace('\r', '\n'))
        value = value.replace('\n', '</w:t><w:br/><w:t xml:space="preserve">')
        value = value.replace('\t', '</w:t><w:tab/><w:t xml:space="preserve">')
        return ('<w:p><w:pPr><w:spacing w:after="180" w:line="310"/></w:pPr><w:r><w:rPr>' +
                ('<w:b/>' if bold else '') + f'<w:color w:val="{color}"/><w:sz w:val="{size}"/></w:rPr>'
                f'<w:t xml:space="preserve">{value}</w:t></w:r></w:p>')
    body = para(title, 48, '123C55', True) + (para(author, 22, '106E66') if author else '')
    body += ''.join(para(p, 23, '222F3C') for p in paragraphs)
    content = f'<w:document xmlns:w="{_WORD}"><w:body>{body}</w:body></w:document>'
    mime = _OO + 'wordprocessingml.document'
    return artifact('report.docx', mime, _office(mime, 'word/document.xml', content),
                    title=title, paragraphs=len(paragraphs))


def _column(i):
    out = ''
    while i:
        i, d = divmod(i - 1, 26)
        out = chr(65 + d) + out
    return out


@tool('doc.xlsx_create', 'Create an Excel XLSX workbook with filters, frozen headers and typed literal cells.',
      _TABLE, {'rows': 2, 'columns': 2, 'range': 'A1:B3'})
def xlsx_create(headers: list[str], rows: list, sheet: str = 'Data') -> dict:
    rows = _check_table(headers, rows)
    require(sheet.strip() and len(sheet.encode('utf-16-le')) <= 62 and not re.search(r'[\\/?*:\[\]\x00-\x1f]', sheet)
            and not sheet.startswith("'") and not sheet.endswith("'") and sheet.casefold() != 'history',
            'Use a valid Excel worksheet name up to 31 characters')
    def literal(x):
        return _esc(re.sub(r'_(?=[xX][0-9a-fA-F]{4}_)', '_x005F_', x)).replace('\r', '&#13;')
    book = (f'<workbook xmlns="{_XL}" xmlns:r="{_OFFICE}"><sheets>'
            f'<sheet name="{literal(sheet)}" sheetId="1" r:id="rId1"/></sheets></workbook>')
    def cell(r, x):
        if x is None:
            return f'<c r="{r}"/>'
        if isinstance(x, str):
            return f'<c r="{r}" t="inlineStr"><is><t xml:space="preserve">{literal(x)}</t></is></c>'
        if type(x) is bool:
            return f'<c r="{r}" t="b"><v>{int(x)}</v></c>'
        return f'<c r="{r}" t="n"><v>{x}</v></c>'
    grid = [headers, *rows]
    cols = ''
    for j, values in enumerate(zip(*grid), 1):
        width = min(55, max(12, max(len(str(x)) for x in values) + 4))
        cols += f'<col min="{j}" max="{j}" width="{width}" customWidth="1"/>'
    data = []
    for i, row in enumerate(grid, 1):
        values = ''.join(cell(_column(j) + str(i), x) for j, x in enumerate(row, 1))
        data.append(f'<row r="{i}">{values}</row>')
    span = 'A1:' + _column(len(headers)) + str(len(grid))
    page = (f'<worksheet xmlns="{_XL}"><dimension ref="{span}"/><sheetViews><sheetView workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            f'<cols>{cols}</cols><sheetData>{"".join(data)}</sheetData><autoFilter ref="{span}"/></worksheet>')
    mime = _OO + 'spreadsheetml.sheet'
    return artifact('data.xlsx', mime, _office(mime, 'xl/workbook.xml', book, page),
                    sheet=sheet, rows=len(rows), columns=len(headers), range=span)


def _opendoc(kind, body):
    mime = _OD + kind
    ns = 'urn:oasis:names:tc:opendocument:xmlns:'
    manifest = (_XML + f'<manifest:manifest xmlns:manifest="{ns}manifest:1.0" manifest:version="1.2">'
                f'<manifest:file-entry manifest:full-path="/" manifest:media-type="{mime}"/>'
                '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
                '</manifest:manifest>')
    content = (_XML + f'<office:document-content xmlns:office="{ns}office:1.0" office:version="1.2" '
               f'xmlns:text="{ns}text:1.0" xmlns:table="{ns}table:1.0"><office:body><office:{kind}>{body}'
               f'</office:{kind}></office:body></office:document-content>')
    return mime, _pack({'mimetype': mime, 'META-INF/manifest.xml': manifest, 'content.xml': content})


def _od_text(s):
    s = _esc(s).replace('\r\n', '\n').replace('\r', '\n')
    s = re.sub(r' {2,}|^ | $', lambda m: f'<text:s text:c="{len(m[0])}"/>', s)
    return s.replace('\n', '<text:line-break/>').replace('\t', '<text:tab/>')


@tool('doc.odt_create', 'Build a LibreOffice Writer ODT manuscript with named sections and body paragraphs.',
      {'sections': {'Introduction': 'First line.\nSecond line.', 'Results': 'A finding.'}},
      {'sections': 2, 'paragraphs': 3})
def odt_create(sections: dict) -> dict:
    require(sections and all(k.strip() and type(v) is str and v.strip() for k, v in sections.items()),
            'Map heading names to text')
    parts, count = [], 0
    for name, body in sections.items():
        parts.append(f'<text:h text:outline-level="1">{_od_text(name)}</text:h>')
        for line in body.splitlines():
            parts.append(f'<text:p>{_od_text(line)}</text:p>')
            count += 1
    return artifact('manuscript.odt', *_opendoc('text', ''.join(parts)), sections=len(sections), paragraphs=count)


@tool('doc.ods_create', 'Create an OpenDocument ODS spreadsheet with typed numbers, booleans and literal strings.',
      _TABLE, {'rows': 2, 'numeric': 2})
def ods_create(headers: list[str], rows: list) -> dict:
    rows = _check_table(headers, rows)
    def cell(v):
        if v is None:
            return '<table:table-cell/>'
        if type(v) is bool:
            v = str(v).lower()
            attr = f'office:value-type="boolean" office:boolean-value="{v}"'
        elif type(v) is str:
            attr = 'office:value-type="string"'
        else:
            attr = f'office:value-type="float" office:value="{v}"'
        return f'<table:table-cell {attr}><text:p>{_od_text(v)}</text:p></table:table-cell>'
    data = ''.join('<table:table-row>' + ''.join(map(cell, row)) + '</table:table-row>' for row in [headers, *rows])
    table = (f'<table:table table:name="Data"><table:table-column table:number-columns-repeated="{len(headers)}"/>'
             f'{data}</table:table>')
    return artifact('data.ods', *_opendoc('spreadsheet', table), rows=len(rows), columns=len(headers),
                    numeric=sum(type(x) in (int, float) for row in rows for x in row))


@tool('doc.rtf_create', 'Produce a Unicode Rich Text Format letter with address, salutation, body and signature.',
      {'recipient': 'Alex', 'body': ['Thank you for the field notes.'], 'sender': 'Jo'},
      {'paragraphs': 1, 'recipient': 'Alex'})
def rtf_create(recipient: str, body: list[str], sender: str, address: str = '') -> dict:
    _check_lines([recipient, sender, *body])
    require(body, 'Provide letter content')
    def rtf(s):
        pieces = []
        for (n,) in struct.iter_unpack('<h', s.replace('\r\n', '\n').encode('utf-16-le')):
            if 32 <= n < 127:
                pieces.append(('\\' if chr(n) in '{}\\' else '') + chr(n))
            elif n in (10, 13):
                pieces.append(r'\line ')
            else:
                pieces.append(r'\u%d?' % n)
        return ''.join(pieces)
    lines = ([address] if address else []) + ['Dear ' + recipient + ',', *body, 'Sincerely,\n' + sender]
    data = r'{\rtf1\ansi\uc1{\fonttbl{\f0 Arial;}}\f0\fs24\sa220 ' + r'\par '.join(map(rtf, lines)) + '}'
    return artifact('letter.rtf', 'application/rtf', data, paragraphs=len(body), recipient=recipient)


@tool('doc.pdf_create', 'Typeset a paginated PDF text report in Courier with automatic word wrap and Windows-1252 text.',
      _SAMPLE, {'pages': 1, 'lines': 3})
def pdf_create(title: str, paragraphs: list[str]) -> dict:
    _check_lines([title, *paragraphs])
    require(paragraphs and len(title) <= 42, 'Provide body and a title up to 42 characters')
    def literal(s):
        try:
            return s.encode('cp1252').hex()
        except UnicodeError:
            require(False, 'PDF text must fit Windows-1252')
    lines = []
    for p in paragraphs:
        if lines:
            lines.append('')
        for line in p.splitlines():
            lines.extend(textwrap.wrap(line, 78) or [''])
    pages = [lines[i:i+43] for i in range(0, len(lines), 43)]
    require(len(pages) <= 24, 'Report exceeds 24 pages')
    kids = ' '.join(f'{4+i*2} 0 R' for i in range(len(pages)))
    objects = ['<< /Type /Catalog /Pages 2 0 R >>', f'<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>',
               '<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>']
    for i, page in enumerate(pages):
        objects.append('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] '
                       f'/Resources << /Font << /F 3 0 R >> >> /Contents {5+i*2} 0 R >>')
        data = f'BT /F 18 Tf 0.06 0.24 0.32 rg 46 735 Td <{literal(title)}> Tj\n'
        data += '0.12 g /F 11 Tf 0 -34 Td 15 TL\n'
        data += ''.join(f'<{literal(line)}> Tj T*\n' for line in page)
        data += f'ET BT /F 9 Tf 46 35 Td (Page {i+1} of {len(pages)}) Tj ET\n'
        objects.append(f'<< /Length {len(data)} >>\nstream\n{data}endstream')
    out, xref = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'), ['0000000000 65535 f \n']
    for i, obj in enumerate(objects, 1):
        xref.append(f'{len(out):010d} 00000 n \n')
        out.extend(f'{i} 0 obj\n{obj}\nendobj\n'.encode('ascii'))
    start = len(out)
    out.extend((f'xref\n0 {len(xref)}\n' + ''.join(xref) +
                f'trailer\n<< /Size {len(xref)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n').encode('ascii'))
    return artifact('report.pdf', 'application/pdf', bytes(out), pages=len(pages), lines=len(lines))


@tool('doc.epub_create', 'Build a reflowable EPUB 3 English book with chapters, navigation and a reading order.',
      {'title': 'A walk', 'chapters': [['Dawn', 'Light filled the valley.'], ['Noon', 'We reached the ridge.']]},
      {'chapters': 2, 'first': 'Dawn'})
def epub_create(title: str, chapters: list, author: str = '') -> dict:
    import hashlib
    require(title.strip() and 1 <= len(chapters) <= 60 and all(
        type(row) is list and len(row) == 2 and all(type(s) is str and s.strip() for s in row)
        for row in chapters), 'Supply a title and 1–60 chapter pairs of heading and text')
    def xhtml(name, body):
        return (_XML + '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en">'
                f'<head><title>{_esc(name)}</title></head><body>{body}</body></html>')
    mime = 'application/epub+zip'
    files = {'mimetype': mime, 'META-INF/container.xml': _XML +
             '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
             '<rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'}
    nav, manifest, spine = [], [], []
    for i, (name, body) in enumerate(chapters, 1):
        path = f'c{i}.xhtml'
        content = f'<h1>{_esc(name)}</h1>' + ''.join(f'<p>{_esc(s)}</p>' for s in body.splitlines())
        files[path] = xhtml(name, content)
        nav.append(f'<li><a href="{path}">{_esc(name)}</a></li>')
        manifest.append(f'<item id="c{i}" href="{path}" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="c{i}"/>')
    files['nav.xhtml'] = xhtml(title, f'<nav epub:type="toc"><h1>{_esc(title)}</h1><ol>{"".join(nav)}</ol></nav>')
    uid = hashlib.sha256(repr((title, author, chapters)).encode()).hexdigest()
    creator = f'<dc:creator>{_esc(author)}</dc:creator>' if author else ''
    files['book.opf'] = (_XML + '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<dc:identifier id="uid">{uid}</dc:identifier><dc:title>{_esc(title)}</dc:title>{creator}'
        '<dc:language>en</dc:language><meta property="dcterms:modified">2000-01-01T00:00:00Z</meta></metadata>'
        '<manifest><item id="toc" properties="nav" href="nav.xhtml" media-type="application/xhtml+xml"/>'
        + ''.join(manifest) + '</manifest><spine>' + ''.join(spine) + '</spine></package>')
    return artifact('book.epub', mime, _pack(files), chapters=len(chapters), first=chapters[0][0])


def _page(name, title, body, extra_css='', **meta):
    _check_lines([title])
    css = """*{box-sizing:border-box}body{font:16px/1.5 system-ui;color:#1f3449;margin:5% auto;
    max-width:900px;padding:1em}h1,h2{line-height:1.15}h2,th,summary{color:#146b62}
    td,th{padding:.6em;text-align:left;border-bottom:1px solid #bfcfd2;vertical-align:top}
    table{width:100%;border-collapse:collapse}tr:nth-child(even){background:#f2f6f8}
    tr,li,details{break-inside:avoid}main{overflow-wrap:anywhere}summary{cursor:pointer;font-weight:bold}
    @media print{body{margin:0;padding:0}h2{break-after:avoid}}"""
    page = ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" '
            'content="default-src \'none\'; style-src \'unsafe-inline\'">'
            f'<title>{_esc(title)}</title><style>{css}{extra_css}</style><body><main>'
            f'<h1>{_esc(title)}</h1>{body}</main></body></html>')
    return artifact(name + '.html', 'text/html;charset=utf-8', page, **meta)


@tool('doc.web_table', 'Turn rows into an accessible printable HTML data table with scoped column headers.',
      {'title': 'Census', **_TABLE}, {'cells': 4})
def web_table(title: str, headers: list[str], rows: list) -> dict:
    rows = _check_table(headers, rows)
    head = ''.join(f'<th scope="col">{_esc(k)}</th>' for k in headers)
    data = ''.join('<tr>' + ''.join(f'<td>{_esc(v) if v is not None else ""}</td>' for v in row) +
                   '</tr>' for row in rows)
    return _page('table', title, f'<table><thead><tr>{head}</tr></thead><tbody>{data}</tbody></table>',
                 cells=len(rows) * len(headers))


@tool('doc.slide_deck', 'Create a printable HTML slide deck with a title slide and a heading plus bullets per slide.',
      {'title': 'Research', 'slides': [['Findings', 'Rapid growth', 'Low noise'], ['Next', 'Retest']]},
      {'slides': 3, 'bullets': 3})
def slide_deck(title: str, slides: list) -> dict:
    require(1 <= len(slides) <= 60 and len(title) <= 60, 'Use 1–60 slides and a short title')
    body, count = [], 0
    for i, slide in enumerate(slides, 1):
        require(type(slide) is list and 2 <= len(slide) <= 6 and all(
            type(s) is str and s.strip() and len(s) <= 60 for s in slide),
            'Use a heading and 1–5 bullets of up to 60 characters each')
        bullets = ''.join(f'<li>{_esc(s)}</li>' for s in slide[1:])
        body.append(f'<section><small>{i:02d} / {len(slides):02d}</small><h2>{_esc(slide[0])}</h2><ul>{bullets}</ul></section>')
        count += len(slide)-1
    css = """@page{size:landscape}section,h1{padding:6%;border-top:6px solid #146b62;
    min-height:60vh;break-before:page;margin:0}h1{font-size:3em;break-before:auto}li{font-size:1.2em;margin:.45em 0}
    @media screen{section,h1{box-shadow:0 1px 15px #0002;margin-bottom:2em}}"""
    return _page('slides', title, ''.join(body), css, slides=len(slides)+1, bullets=count)


@tool('doc.opml_create', 'Export an outline to OPML 2.0 from ordered depth and topic pairs starting at zero.',
      {'topics': [[0, 'Project'], [1, 'Goals'], [2, 'Quality'], [0, 'Team']]},
      {'levels': 3, 'roots': 2})
def opml_create(topics: list, title: str = 'Outline') -> dict:
    require(topics, 'Supply outline topics')
    depth = levels = roots = 0
    body = []
    for row in topics:
        require(type(row) is list and len(row) == 2 and type(row[0]) is int and 0 <= row[0] <= min(depth, 12)
                and type(row[1]) is str and row[1].strip(), 'Start at zero and indent one level at a time, up to 12')
        d, topic = row
        roots += d == 0
        body.append('</outline>' * (depth-d) + f'<outline text="{_esc(topic)}">')
        depth = d+1
        levels = max(levels, depth)
    data = (_XML + f'<opml version="2.0"><head><title>{_esc(title)}</title></head><body>' +
            ''.join(body) + '</outline>' * depth + '</body></opml>')
    return artifact('outline.opml', 'text/x-opml', data, levels=levels, roots=roots, topics=len(topics))


@tool('doc.markdown_table', 'Write a Markdown pipe table, escaping literal punctuation and preserving line breaks.',
      _TABLE, {'rows': 2, 'columns': 2})
def markdown_table(headers: list[str], rows: list) -> dict:
    rows = _check_table(headers, rows)
    def cell(v):
        if v is None:
            return ''
        return '<br>'.join(re.sub(r'([\\|`*~_\[\]])', r'\\\1', _esc(line)) for line in str(v).splitlines())
    lines = ['| ' + ' | '.join(map(cell, row)) + ' |' for row in [headers, *rows]]
    lines.insert(1, '| ' + ' | '.join(['---'] * len(headers)) + ' |')
    return artifact('table.md', 'text/markdown', '\n'.join(lines) + '\n', rows=len(rows), columns=len(headers))


def _md(text):
    require(text.strip(), 'Supply Markdown text')
    marker, start = '', None
    for i, line in enumerate(text.splitlines(), 1):
        if marker:
            stripped = line.lstrip(' ')
            if len(line)-len(stripped) <= 3 and stripped.rstrip() and set(stripped.rstrip()) == {marker[0]} and len(stripped.rstrip()) >= len(marker):
                yield 'close', i, ''
                marker = ''
            else:
                yield 'code', i, line
            continue
        m = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)', line)
        if m:
            marker, start = m[1], i
            yield 'open', start, m[2].strip()
        else:
            yield 'line', i, line
    if marker:
        yield 'unfinished', start, ''


@tool('doc.markdown_outline', 'Index Markdown ATX headings with line numbers and level jumps, skipping fenced code.',
      {'text': '# Plan\n~~~\n# ignore\n~~~\n### Goals'}, {'headings': 2, 'skippedLevelsAt': [5]})
def markdown_outline(text: str) -> dict:
    headings, jumps, prev = [], [], 0
    for kind, number, line in _md(text):
        m = re.match(r'^ {0,3}(#{1,6})[ \t]+(.+)', line)
        if kind == 'line' and m:
            depth = len(m[1])
            if depth > prev + 1:
                jumps.append(number)
            prev = depth
            title = m[2].rstrip()
            while title.endswith('#') and title.rstrip('#').endswith((' ', '\t')):
                title = title.rstrip('#').rstrip()
            headings.append({'level': depth, 'line': number, 'title': title})
    return {'headings': len(headings), 'outline': headings, 'skippedLevelsAt': jumps}


@tool('doc.markdown_tasks', 'Collect Markdown checklist items by completion state, excluding fenced examples.',
      {'text': '- [x] Pack\n- [ ] Label'}, {'done': 1, 'remaining': ['Label']})
def markdown_tasks(text: str) -> dict:
    done, pending = [], []
    for kind, _, line in _md(text):
        m = re.match(r'^\s*(?:[-+*]|\d+[.)])\s+\[([xX ])\]\s+(.+)', line)
        if kind == 'line' and m:
            (pending if m[1] == ' ' else done).append(m[2].strip())
    return {'done': len(done), 'completed': done, 'remaining': pending, 'total': len(done)+len(pending)}


@tool('doc.markdown_fences', 'Extract fenced Markdown samples as inert text with language tags and unclosed block flags.',
      {'text': '~~~txt\nfirst\n~~~\n~~~csv\nA,B'}, {'blocks': 2, 'unclosed': [4]})
def markdown_fences(text: str) -> dict:
    items, open_lines, body = [], [], []
    for kind, number, line in _md(text):
        if kind == 'open':
            current, body = {'line': number, 'info': line}, []
        elif kind == 'code':
            body.append(line)
        elif kind in ('close', 'unfinished'):
            items.append({**current, 'text': '\n'.join(body)})
            if kind == 'unfinished':
                open_lines.append(number)
    return {'blocks': len(items), 'samples': items, 'unclosed': open_lines}

import lab_files_time
import lab_files_exchange
import lab_files_color
import lab_files_raster
import lab_files_plot
import lab_files_study
