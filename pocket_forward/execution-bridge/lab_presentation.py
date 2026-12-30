"""Editable 16:9 PresentationML. All package paths, relationships and formulas
are fixed here. Caller text is literal, including inside chart workbooks.
"""
import base64
import math
import re
import unicodedata
from typing import NamedTuple

from lab_core import artifact, require, tool
from lab_files import _esc, _pack, _XML, _OFFICE, _OO, xlsx_create

_P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
_A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
_C = 'http://schemas.openxmlformats.org/drawingml/2006/chart'
_NS = f'xmlns:p="{_P}" xmlns:a="{_A}" xmlns:r="{_OFFICE}"'
_MIME = _OO + 'presentationml.presentation'
_EMPTY_TREE = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
               '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
               '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')
_COLOR_MAP = ('<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
              'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" '
              'hlink="hlink" folHlink="folHlink"/>')
_INHERIT = '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
_NO_LINE = '<a:ln><a:noFill/></a:ln>'
_FONT = 'Arial'


class _Theme(NamedTuple):
    ink: str
    paper: str
    accent: str
    light: str
    wash: str
    muted: str
    second: str
    third: str


_THEMES = {
    'coast': _Theme('103543', 'FAFBF6', '007265', 'D5EF83', 'D7EBE3', '455F64', 'CB5721', '5553A7'),
    'ember': _Theme('451E29', 'FFF9F1', 'A83221', 'FFBF78', 'F7DFD2', '79534F', '266A75', '8554A5'),
    'dusk': _Theme('201E48', 'FBFAFF', '5544B7', 'CFBFFF', 'E7E4F4', '59557A', '00827A', 'C34B31'),
}


def _emu(pt):
    return round(pt * 12700)


def _fill(color):
    return f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>' if color else '<a:noFill/>'


def _line(color, width=1):
    return f'<a:ln w="{_emu(width)}">{_fill(color)}<a:prstDash val="solid"/></a:ln>'


def _coords(x, y, w, h):
    return f'<a:off x="{_emu(x)}" y="{_emu(y)}"/><a:ext cx="{_emu(w)}" cy="{_emu(h)}"/>'


def _text(value, limit, *, multi=False):
    require(type(value) is str and value.strip() and len(value) <= limit,
            f'Use nonempty text up to {limit} characters')
    require(not re.search(r'[\x00-\x09\x0b-\x1f\ud800-\udfff\ufffe\uffff]', value)
            and (multi or '\n' not in value), 'Use printable text without control characters')
    return value


def _number(x):
    return type(x) in (int, float) and abs(x) <= 10**12 and math.isfinite(x)


def _width(s):
    """Conservative Arial em estimates, treating full-width scripts separately."""
    def advance(c):
        if unicodedata.combining(c):
            return 0
        if unicodedata.east_asian_width(c) in 'WF':
            return 1.05
        if c in " ilIjt.!,:;|'":
            return .34
        if c in 'MW@%mw&':
            return .96
        return .75 if c.isupper() else .61
    return sum(map(advance, s))


def _fit(s, w, h, size, minimum=12):
    """Reject material too dense to fit at a readable size. Also enable native
    autofit in text boxes for small differences in platform font metrics.
    """
    paragraphs = [[_width(word) for word in row.split(' ')] for row in s.split('\n')]
    for pt in range(size, minimum - 1, -1):
        lines = 0
        available = w / pt
        for words in paragraphs:
            lines += 1
            used = 0
            for word in words:
                if used and used + .34 + word > available:
                    lines += 1
                    used = 0
                used += (.34 if used else 0) + word
                if used > available:
                    extra = math.ceil(used / available) - 1
                    lines += extra
                    used -= extra * available
        if lines * pt * 1.27 <= h:
            return pt
    require(False, 'Text would overflow its slide area. Shorten the heading, label or body.')


def _paragraphs(s, size, color, bold=False, align='l', font=_FONT):
    props = (f'<a:rPr lang="en-US" sz="{size*100}" b="{int(bold)}">{_fill(color)}'
             f'<a:latin typeface="{font}"/></a:rPr>')
    return ''.join(f'<a:p><a:pPr algn="{align}"><a:buNone/></a:pPr>'
                   f'<a:r>{props}<a:t>{_esc(line)}</a:t></a:r></a:p>' for line in s.split('\n'))


class _Page:
    """Slide canvas in points. IDs are unique within each drawing."""
    def __init__(self, theme, background):
        self.theme = theme
        self.background = background
        self.objects = []

    def shape(self, name, box, fill='', geom='rect', stroke='', rotation=0, text='', placeholder=''):
        xfrm = f'<a:xfrm rot="{rotation*60000}">{_coords(*box)}</a:xfrm>'
        outline = _line(stroke, 1.35) if stroke else _NO_LINE
        txt = ' txBox="1"' if text and not placeholder else ''
        self.objects.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{len(self.objects)+2}" name="{_esc(name)}"/>'
            f'<p:cNvSpPr{txt}/><p:nvPr>{placeholder}</p:nvPr></p:nvSpPr>'
            f'<p:spPr>{xfrm}<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>{_fill(fill)}'
            f'{outline}</p:spPr>{text}</p:sp>')

    def label(self, name, s, box, size, color, bold=False, align='l', anchor='ctr', font=_FONT, minimum=12):
        pt = _fit(s, box[2], box[3], size, minimum)
        paras = _paragraphs(s, pt, color, bold, align, font)
        body = (f'<p:txBody><a:bodyPr wrap="square" anchor="{anchor}" lIns="0" rIns="0" tIns="0" bIns="0">'
                f'<a:normAutofit/></a:bodyPr><a:lstStyle/>{paras}</p:txBody>')
        self.shape(name, box, text=body, placeholder='<p:ph type="title"/>' if name == 'Title' else '')

    def graphic(self, name, box, uri, body):
        self.objects.append(
            f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{len(self.objects)+2}" name="{name}"/>'
            f'<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm>{_coords(*box)}</p:xfrm>'
            f'<a:graphic><a:graphicData uri="{uri}">{body}</a:graphicData></a:graphic></p:graphicFrame>')

    def content(self):
        return (f'<p:cSld><p:bg><p:bgPr>{_fill(self.background)}</p:bgPr></p:bg>'
                f'<p:spTree>{_EMPTY_TREE}{"".join(self.objects)}</p:spTree></p:cSld>')

    def xml(self):
        return f'{_XML}<p:sld {_NS}>{self.content()}{_INHERIT}</p:sld>'


def _cover(theme, title, subtitle):
    page = _Page(theme, theme.ink)
    # Twelve rotated ellipses form an editable guilloche around a small sun.
    for i in range(12):
        page.shape(f'Orbit {i+1}', (575, 202, 326, 136), geom='ellipse',
                   stroke=theme.light if i % 3 == 0 else theme.wash, rotation=i*15)
    page.shape('Sun', (692, 224, 92, 92), theme.light, 'ellipse')
    page.shape('Accent', (54, 79, 67, 6), theme.light)
    page.label('Title', title, (52, 107, 488, 202 if subtitle else 310), 54, theme.paper, True, minimum=25)
    if subtitle:
        page.label('Subtitle', subtitle, (55, 325, 458, 115), 22, theme.wash, anchor='t', minimum=15)
    return page


def _frame(theme, slide, number, total):
    page = _Page(theme, theme.paper)
    page.shape('Accent', (54, 37, 36, 5), theme.accent)
    if 'section' in slide:
        page.label('Section', _text(slide['section'], 60), (102, 26, 653, 26), 13, theme.accent, True)
    page.label('Title', slide['title'], (52, 56, 856, 89), 34, theme.ink, True, minimum=19)
    page.shape('Footer rule', (54, 475, 852, 1), theme.wash)
    page.shape('Progress', (54, 475, 852 * number / total, 1.5), theme.accent)
    if 'source' in slide:
        page.label('Source', _text(slide['source'], 125), (54, 487, 748, 30), 12, theme.muted, minimum=10)
    page.label('Page', f'{number:02d}  /  {total:02d}', (804, 486, 102, 30), 13, theme.muted, True, 'r')
    return page


def _bullets(page, items):
    t = page.theme
    require(type(items) is list and 1 <= len(items) <= 6, 'Use 1–6 bullets')
    h = 300 / len(items)
    for i, item in enumerate(items):
        y = 152 + i*h
        if i:
            page.shape('Row rule', (54, y, 852, 1), t.wash)
        page.label('Index', f'{i+1:02d}', (54, y+2, 49, h-4), 17, t.accent, True)
        page.label('Point', _text(item, 180, multi=True), (115, y+4, 790, h-8), 23, t.ink, minimum=14)


def _pairs(rows, lo, hi, left, right):
    require(type(rows) is list and lo <= len(rows) <= hi and
            all(type(pair) is list and len(pair) == 2 for pair in rows),
            f'Use {lo}–{hi} pairs of text strings')
    for a, b in rows:
        _text(a, left)
        _text(b, right, multi=True)


def _metrics(page, metrics):
    _pairs(metrics, 1, 4, 18, 86)
    t = page.theme
    width = 852 / len(metrics)
    for i, (value, label) in enumerate(metrics):
        x = 54 + i*width
        if i:
            page.shape('Separator', (x, 183, 1.5, 226), t.wash)
        page.label('Metric', value, (x+9, 182, width-18, 112), 65, t.accent, True, 'ctr', minimum=18)
        page.label('Measure', label, (x+12, 303, width-24, 110), 20, t.ink, False, 'ctr', 't', minimum=13)


def _comparison(page, columns):
    _pairs(columns, 2, 2, 50, 280)
    t = page.theme
    for i, (heading, body) in enumerate(columns):
        x = 54 + i * 438
        color = t.ink if not i else t.accent
        page.shape('Column rule', (x, 164, 414, 5), color)
        page.label('Heading', heading, (x, 184, 407, 75), 24, color, True, minimum=15)
        page.label('Detail', body, (x, 274, 406, 175), 19, t.ink, anchor='t', minimum=13)


def _timeline(page, events):
    _pairs(events, 2, 5, 32, 110)
    t = page.theme
    width = 852 / len(events)
    page.shape('Time axis', (54+width/2, 259, 852-width, 3), t.accent)
    for i, (when, detail) in enumerate(events):
        x = 54 + i*width
        page.label('Date', when, (x+6, 169, width-12, 65), 20, t.accent, True, 'ctr', minimum=13)
        page.shape('Marker', (x+width/2-12, 248.5, 24, 24), t.accent, 'ellipse')
        page.shape('Center', (x+width/2-5, 255.5, 10, 10), t.light, 'ellipse')
        page.label('Milestone', detail, (x+8, 296, width-16, 148), 17, t.ink, False, 'ctr', 't', minimum=12)


def _quote(page, quote, attribution):
    t = page.theme
    page.shape('Quotation field', (54, 157, 852, 293), t.ink)
    page.label('Opening mark', '“', (81, 175, 86, 107), 78, t.light, True, font='Georgia')
    page.label('Quotation', _text(quote, 300, multi=True), (170, 182, 697, 181),
               30, t.paper, font='Georgia', minimum=16)
    page.label('Attribution', _text(attribution, 90), (170, 376, 685, 55), 16, t.light, True)


def _grid(headers, rows, chart):
    require(type(headers) is list and 2 <= len(headers) <= (4 if chart else 6),
            'Use 2–4 chart columns or 2–6 table columns')
    for name in headers:
        _text(name, 30 if chart else 45)
    require(type(rows) is list and 1 <= len(rows) <= (12 if chart else 7) and
            all(type(row) is list and len(row) == len(headers) for row in rows),
            'Supply complete rows, up to 12 chart categories or 7 table rows')
    for row in rows:
        if chart:
            _text(row[0], 30)
            require(all(_number(x) for x in row[1:]), 'Each category needs numeric series values')
        else:
            for x in row:
                if not _number(x):
                    _text(x, 85, multi=True)


def _table(page, headers, rows):
    _grid(headers, rows, False)
    t = page.theme
    grid = [headers] + rows
    # Allocate extra space according to the square root of label width.
    weights = [math.sqrt(max(1, *(_width(str(v)) for v in col))) for col in zip(*grid)]
    widths = [84 + (852-84*len(headers))*w/sum(weights) for w in weights]
    height = 300 / len(grid)
    right = [all(_number(x) for x in col) for col in zip(*rows)]
    body = ['<a:tbl><a:tblPr firstRow="1" bandRow="1"/><a:tblGrid>']
    body.extend(f'<a:gridCol w="{_emu(w)}"/>' for w in widths)
    body.append('</a:tblGrid>')
    for i, row in enumerate(grid):
        bg = t.ink if i == 0 else t.paper if i % 2 == 0 else t.wash
        body.append(f'<a:tr h="{_emu(height)}">')
        for j, v in enumerate(row):
            s = str(v)
            size = _fit(s, widths[j]-20, height-8, 17, 11)
            text = _paragraphs(s, size, t.paper if not i else t.ink, i == 0, 'r' if right[j] else 'l')
            body.append('<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>' + text + '</a:txBody>'
                        '<a:tcPr marL="127000" marR="127000" marT="50800" marB="50800" anchor="ctr">'
                        + _fill(bg) + '</a:tcPr></a:tc>')
        body.append('</a:tr>')
    body.append('</a:tbl>')
    page.graphic('Data table', (54, 156, 852, 300), 'http://schemas.openxmlformats.org/drawingml/2006/table', ''.join(body))


def _data_ref(values, column, *, numeric=False, label=False):
    # Only these static references are emitted. Cached values let readers
    # display charts even when the embedded spreadsheet is unopened.
    kind = 'num' if numeric else 'str'
    col = '$' + column + '$'
    address = f'Data!{col}1' if label else f'Data!{col}2:{col}{len(values)+1}'
    fmt = '<c:formatCode>General</c:formatCode>' if numeric else ''
    points = ''.join(f'<c:pt idx="{i}"><c:v>{_esc(v)}</c:v></c:pt>' for i, v in enumerate(values))
    return (f'<c:{kind}Ref><c:f>{address}</c:f><c:{kind}Cache>{fmt}<c:ptCount val="{len(values)}"/>'
            f'{points}</c:{kind}Cache></c:{kind}Ref>')


def _chart_type(theme, kind, headers, rows):
    line = kind == 'line'
    chart = 'lineChart' if line else 'barChart'
    direction = 'bar' if kind == 'bar' else 'col'
    style = ('<c:grouping val="standard"/>' if line else
             f'<c:barDir val="{direction}"/><c:grouping val="clustered"/>')
    series = []
    categories = _data_ref([r[0] for r in rows], 'A')
    for j, name in enumerate(headers[1:]):
        letter = 'BCD'[j]
        label = _data_ref([name], letter, label=True)
        values = _data_ref([r[j+1] for r in rows], letter, numeric=True)
        color = (theme.accent, theme.second, theme.third)[j]
        fill = _fill(color)
        props = _line(color, 3) if line else fill + _NO_LINE
        marker = (f'<c:marker><c:symbol val="{("circle","square","diamond")[j]}"/><c:size val="7"/>'
                  f'<c:spPr>{fill}{_line(theme.paper)}</c:spPr></c:marker>') if line else ''
        smooth = '<c:smooth val="0"/>' if line else ''
        series.append(f'<c:ser><c:idx val="{j}"/><c:order val="{j}"/><c:tx>{label}</c:tx>'
                      f'<c:spPr>{props}</c:spPr>{marker}<c:cat>{categories}</c:cat>'
                      f'<c:val>{values}</c:val>{smooth}</c:ser>')
    end = ('<c:marker val="1"/><c:smooth val="0"/>' if line else
           '<c:gapWidth val="68"/><c:overlap val="0"/>')
    return (f'<c:{chart}>{style}<c:varyColors val="0"/>{"".join(series)}{end}'
            f'<c:axId val="1"/><c:axId val="2"/></c:{chart}>')


def _chart_text(color):
    return ('<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr>'
            f'<a:defRPr sz="1300">{_fill(color)}<a:latin typeface="{_FONT}"/></a:defRPr>'
            '</a:pPr><a:endParaRPr lang="en-US"/></a:p></c:txPr>')


def _axis(t, category, kind):
    horizontal = kind == 'bar'
    if category:
        tag, ident, pos = 'catAx', 1, 'l' if horizontal else 'b'
        orientation = 'maxMin' if horizontal else 'minMax'
        grid = ''
        line = _line(t.muted)
        end = '<c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/>'
    else:
        tag, ident, pos = 'valAx', 2, 'b' if horizontal else 'l'
        orientation = 'minMax'
        grid = (f'<c:majorGridlines><c:spPr>{_line(t.wash)}</c:spPr></c:majorGridlines>'
                '<c:numFmt formatCode="General" sourceLinked="0"/>')
        line = _NO_LINE
        end = '<c:crossBetween val="midCat"/>' if kind == 'line' else '<c:crossBetween val="between"/>'
    crosses = 'max' if horizontal and not category else 'autoZero'
    return (f'<c:{tag}><c:axId val="{ident}"/><c:scaling><c:orientation val="{orientation}"/></c:scaling>'
            f'<c:delete val="0"/><c:axPos val="{pos}"/>{grid}<c:majorTickMark val="none"/>'
            f'<c:minorTickMark val="none"/><c:tickLblPos val="low"/><c:spPr>{line}</c:spPr>'
            f'{_chart_text(t.muted)}<c:crossAx val="{3-ident}"/><c:crosses val="{crosses}"/>{end}</c:{tag}>')


def _chart(t, kind, headers, rows):
    _grid(headers, rows, True)
    require(kind != 'line' or len(rows) > 1, 'A line chart needs at least two categories')
    require(len(set(headers[1:])) == len(headers)-1, 'Use distinct series names')
    plot = _chart_type(t, kind, headers, rows)
    legend = (f'<c:legend><c:legendPos val="t"/><c:layout/><c:overlay val="0"/>'
              f'{_chart_text(t.ink)}</c:legend>')
    xml = (f'{_XML}<c:chartSpace xmlns:c="{_C}" xmlns:a="{_A}" xmlns:r="{_OFFICE}">'
           '<c:date1904 val="0"/><c:lang val="en-US"/><c:chart><c:autoTitleDeleted val="1"/>'
           f'<c:plotArea><c:layout/>{plot}{_axis(t, True, kind)}{_axis(t, False, kind)}</c:plotArea>'
           f'{legend}<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>'
           f'<c:spPr><a:noFill/>{_NO_LINE}</c:spPr>{_chart_text(t.ink)}'
           '<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>')
    workbook = base64.b64decode(xlsx_create(headers, rows)['file']['base64'], validate=True)
    return xml, workbook


def _theme_xml(t, name):
    palette = dict(dk1=t.ink, lt1=t.paper, dk2=t.muted, lt2=t.wash, accent1=t.accent,
                   accent2=t.second, accent3=t.third, accent4=t.light, accent5=t.wash,
                   accent6=t.muted, hlink=t.accent, folHlink=t.third)
    colors = ''.join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in palette.items())
    fonts = ''.join(f'<a:{level}Font><a:latin typeface="{_FONT}"/><a:ea typeface=""/>'
                    f'<a:cs typeface=""/></a:{level}Font>' for level in ('major', 'minor'))
    scheme = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    lines = ''.join(f'<a:ln w="{width}">{scheme}<a:prstDash val="solid"/></a:ln>'
                    for width in (12700, 25400, 38100))
    effects = '<a:effectStyle><a:effectLst/></a:effectStyle>'*3
    return (f'{_XML}<a:theme xmlns:a="{_A}" name="{name}"><a:themeElements>'
            f'<a:clrScheme name="{name}">{colors}</a:clrScheme>'
            f'<a:fontScheme name="{_FONT}">{fonts}</a:fontScheme>'
            f'<a:fmtScheme name="{name}"><a:fillStyleLst>{scheme*3}</a:fillStyleLst>'
            f'<a:lnStyleLst>{lines}</a:lnStyleLst><a:effectStyleLst>{effects}</a:effectStyleLst>'
            f'<a:bgFillStyleLst>{scheme*3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


def _rels(items):
    entries = ''.join(f'<Relationship Id="rId{i}" Type="{_OFFICE}/{kind}" Target="{target}"/>'
                      for i, (kind, target) in enumerate(items, 1))
    return (_XML + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + entries + '</Relationships>')


def _notes(t, text=None):
    page = _Page(t, 'FFFFFF')
    page.shape('Slide image', (45, 55, 450, 253.125), placeholder='<p:ph type="sldImg" idx="1"/>')
    paras = _paragraphs(text or '', 12, t.ink)
    body = f'<p:txBody><a:bodyPr/><a:lstStyle/>{paras}</p:txBody>'
    page.shape('Notes', (45, 332, 450, 340), text=body, placeholder='<p:ph type="body" idx="2"/>')
    if text is None:
        return f'{_XML}<p:notesMaster {_NS}>{page.content()}{_COLOR_MAP}</p:notesMaster>'
    return f'{_XML}<p:notes {_NS}>{page.content()}{_INHERIT}</p:notes>'


def _masters(t, name):
    page = _Page(t, t.paper)
    page.shape('Title', (52, 56, 856, 89), placeholder='<p:ph type="title"/>')
    master = (f'{_XML}<p:sldMaster {_NS}>{page.content()}{_COLOR_MAP}<p:sldLayoutIdLst>'
              '<p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
              '<p:txStyles><p:titleStyle><a:lvl1pPr><a:defRPr sz="3400" b="1"/></a:lvl1pPr>'
              '</p:titleStyle><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>')
    layout = (f'{_XML}<p:sldLayout {_NS} type="titleOnly" preserve="1">{page.content()}'
              f'{_INHERIT}</p:sldLayout>')
    return {
        '_rels/.rels': _rels([('officeDocument', 'ppt/presentation.xml')]),
        'ppt/theme/theme1.xml': _theme_xml(t, name),
        'ppt/slideMasters/slideMaster1.xml': master,
        'ppt/slideMasters/_rels/slideMaster1.xml.rels': _rels([
            ('slideLayout', '../slideLayouts/slideLayout1.xml'), ('theme', '../theme/theme1.xml')]),
        'ppt/slideLayouts/slideLayout1.xml': layout,
        'ppt/slideLayouts/_rels/slideLayout1.xml.rels': _rels([('slideMaster', '../slideMasters/slideMaster1.xml')]),
    }


def _manifest(parts):
    types = {'presentation': _MIME + '.main+xml', 'theme': _OO + 'theme+xml',
             'chart': _OO + 'drawingml.chart+xml'}
    for stem in ('slideMaster', 'slideLayout', 'slide', 'notesMaster', 'notesSlide'):
        types[stem] = _OO + 'presentationml.' + stem + '+xml'
    entries = []
    for path in parts:
        if path.endswith('.xml'):
            stem = re.sub('[0-9]+$', '', path.split('/')[-1][:-4])
            entries.append(f'<Override PartName="/{path}" ContentType="{types[stem]}"/>')
    return (_XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Default Extension="xlsx" ContentType="{_OO}spreadsheetml.sheet"/>'
            + ''.join(entries) + '</Types>')


_LAYOUTS = {'bullets': ('bullets',), 'comparison': ('columns',), 'timeline': ('events',),
            'metrics': ('metrics',), 'quote': ('quote', 'attribution'), 'table': ('headers', 'rows'),
            'line': ('headers', 'rows'), 'column': ('headers', 'rows'), 'bar': ('headers', 'rows')}


def _slide(data):
    if type(data) is list:
        require(len(data) >= 2, 'Use [title, point, ...] or a slide object')
        data = {'title': data[0], 'bullets': data[1:]}
    require(type(data) is dict, 'Use [title, point, ...] or a slide object')
    kind = data.get('layout', 'bullets')
    require(type(kind) is str and kind in _LAYOUTS, 'Use a layout from ' + ', '.join(_LAYOUTS))
    fields = {'title', *_LAYOUTS[kind]}
    require(fields <= data.keys() <= fields | {'layout', 'section', 'source', 'notes'},
            'Expected ' + ', '.join(sorted(fields)) + ' with optional section, source and notes')
    _text(data['title'], 100)
    if 'notes' in data:
        _text(data['notes'], 1600, multi=True)
    return {**data, 'layout': kind}


def _package(theme, title, subtitle, slides):
    t = _THEMES[theme]
    parts = _masters(t, theme)
    relations = [('slideMaster', 'slideMasters/slideMaster1.xml')]
    notes = sum('notes' in s for s in slides)
    notes_id = ''
    if notes:
        parts['ppt/notesMasters/notesMaster1.xml'] = _notes(t)
        parts['ppt/notesMasters/_rels/notesMaster1.xml.rels'] = _rels([('theme', '../theme/theme1.xml')])
        relations.append(('notesMaster', 'notesMasters/notesMaster1.xml'))
        notes_id = '<p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst>'
    slide_ids = []
    charts = 0
    render = {'bullets': _bullets, 'comparison': _comparison, 'metrics': _metrics,
              'timeline': _timeline, 'quote': _quote, 'table': _table}
    for i, s in enumerate([{'layout': 'cover'}, *slides], 1):
        kind = s['layout']
        rels = [('slideLayout', '../slideLayouts/slideLayout1.xml')]
        if i == 1:
            page = _cover(t, title, subtitle)
        else:
            page = _frame(t, s, i, len(slides)+1)
            args = [s[k] for k in _LAYOUTS[kind]]
            if kind in render:
                render[kind](page, *args)
            else:
                charts += 1
                xml, xlsx = _chart(t, kind, *args)
                parts[f'ppt/charts/chart{charts}.xml'] = xml
                parts[f'ppt/embeddings/data{charts}.xlsx'] = xlsx
                parts[f'ppt/charts/_rels/chart{charts}.xml.rels'] = _rels([
                    ('package', f'../embeddings/data{charts}.xlsx')])
                rels.append(('chart', f'../charts/chart{charts}.xml'))
                page.graphic('Data chart', (52, 148, 856, 316), _C,
                             f'<c:chart xmlns:c="{_C}" r:id="rId{len(rels)}"/>')
        if 'notes' in s:
            parts[f'ppt/notesSlides/notesSlide{i}.xml'] = _notes(t, s['notes'])
            parts[f'ppt/notesSlides/_rels/notesSlide{i}.xml.rels'] = _rels([
                ('notesMaster', '../notesMasters/notesMaster1.xml'), ('slide', f'../slides/slide{i}.xml')])
            rels.append(('notesSlide', f'../notesSlides/notesSlide{i}.xml'))
        parts[f'ppt/slides/slide{i}.xml'] = page.xml()
        parts[f'ppt/slides/_rels/slide{i}.xml.rels'] = _rels(rels)
        relations.append(('slide', f'slides/slide{i}.xml'))
        slide_ids.append(f'<p:sldId id="{255+i}" r:id="rId{len(relations)}"/>')
    parts['ppt/_rels/presentation.xml.rels'] = _rels(relations)
    parts['ppt/presentation.xml'] = (
        f'{_XML}<p:presentation {_NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/>'
        f'</p:sldMasterIdLst>{notes_id}<p:sldIdLst>{"".join(slide_ids)}</p:sldIdLst>'
        '<p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
    parts['[Content_Types].xml'] = _manifest(parts)
    return _pack(parts), charts, notes


_EXAMPLE = {
    'title': 'The kelp nursery', 'subtitle': 'Spring field trial · Illustrative results',
    'slides': [
        {'layout': 'metrics', 'title': 'The trial at a glance', 'section': 'Field work',
         'metrics': [['2', 'Nursery sites'], ['8', 'Weeks in the water'], ['84%', 'Final survival at East Bay']]},
        {'layout': 'line', 'title': 'East Bay retained more seedlings', 'source': 'Sample survival rates (%)',
         'headers': ['Week', 'East Bay', 'West Bay'],
         'rows': [['Start', 100, 100], ['Week 2', 98, 95], ['Week 4', 93, 86], ['Week 8', 84, 70]],
         'notes': 'The final difference was 14 percentage points.'},
        {'layout': 'timeline', 'title': 'Next field season',
         'events': [['March', 'Collect spores'], ['April', 'Set nursery lines'], ['June', 'Count surviving plants']]},
    ],
}


@tool('doc.pptx_create',
      'Build editable widescreen PowerPoint PPTX with cover and 1–24 slides. Use [title, bullet, ...] or '
      'title + layout with bullets, metrics [value,label], comparison columns [heading,body], timeline events '
      '[date,detail], quote + attribution, or table/line/bar/column headers + rows. Charts embed Excel data. '
      'Optional section, source and speaker notes. Themes coast, ember, dusk.',
      _EXAMPLE, {'slides': 4, 'charts': 1, 'notes': 1, 'layouts': ['cover', 'metrics', 'line', 'timeline']})
def pptx_create(title: str, slides: list, subtitle: str = '', theme: str = 'coast') -> dict:
    _text(title, 100)
    if subtitle != '':
        _text(subtitle, 170, multi=True)
    require(theme in _THEMES, 'Use coast, ember or dusk')
    require(1 <= len(slides) <= 24, 'Use 1–24 content slides plus the automatic cover')
    pages = [_slide(s) for s in slides]
    package, charts, notes = _package(theme, title, subtitle, pages)
    return artifact('presentation.pptx', _MIME, package, slides=len(pages)+1, charts=charts,
                    notes=notes, theme=theme, layouts=['cover'] + [s['layout'] for s in pages])
