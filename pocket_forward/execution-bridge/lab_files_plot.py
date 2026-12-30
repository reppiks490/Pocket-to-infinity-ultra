"""Static, accessible SVG charts. No user markup, scripts, styles or links."""
import math
from lab_core import artifact, require, tool
from lab_files import _esc
from lab_files_color import _rgb, _hex, _lum

_INK = '#182D46'
_TEAL = '#0A786C'
_GOLD = '#C77C16'
_RED = '#B5423E'
_MUTED = '#53677C'
_GRID = '#D6E1EB'
_COLORS = [_TEAL, '#4964B0', _GOLD, '#96487C', '#427F9E', '#6A8032', '#AB5847', '#684AA1']
_SERIES = {'labels': ['North', 'South', 'West'], 'values': [30, 20, 50]}
_MATRIX = {'rows': ['Oak', 'Pine'], 'columns': ['A', 'B', 'C'], 'values': [[1, 4, 6], [4, 2, 1]]}


def _num(x):
    return f'{x:.4g}'


def _check(labels, n, limit=12, chars=18):
    require(1 <= n <= limit and len(labels) == n and all(s.strip() and len(s) <= chars and s.isprintable() for s in labels),
            f'Use 1–{limit} matching labels, each up to {chars} characters')


def _label(x, y, value, size=13, fill=_INK, anchor='start', weight=400):
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{_esc(value)}</text>')


def _rect(x, y, w, h, fill, r=0):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" rx="{r}"/>'


def _line(x, y, a, b, color=_GRID, width=1):
    return f'<path d="M{x:.2f} {y:.2f}L{a:.2f} {b:.2f}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def _dot(x, y, r, color, opacity=1):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{color}" opacity="{opacity}"/>'


def _svg(name, title, subtitle, items, height=510, **metadata):
    require(title.strip() and len(title) <= 48 and title.isprintable(), 'Use a title of 1–48 characters')
    canvas = (f'<svg xmlns="http://www.w3.org/2000/svg" role="img" width="880" height="{height}" '
              f'viewBox="0 0 880 {height}" font-family="DejaVu Sans, sans-serif">'
              f'<title>{_esc(title)}</title><desc>{_esc(subtitle)}</desc>' +
              _rect(0, 0, 880, height, '#FFFFFF') + _rect(32, 28, 5, 42, _TEAL, 2) +
              _label(49, 45, title, 24, weight=700) + _label(49, 68, subtitle, 13, _MUTED) +
              ''.join(items) + '</svg>')
    return artifact(name + '.svg', 'image/svg+xml', canvas, **metadata)


def _scale(low, high, start, end):
    if low == high:
        return lambda x: (start+end)/2
    return lambda x: start + (x-low)/(high-low)*(end-start)


def _ticks(low, high):
    if high == low:
        return [low]
    return [low + i*(high-low)/4 for i in range(5)]


def _axis(out, lo, hi, left=108, right=834):
    y = _scale(lo, hi, 441, 106)
    for v in _ticks(lo, hi):
        out.extend([_line(left, y(v), right, y(v)), _label(left-9, y(v)+4, _num(v), 12, _MUTED, 'end')])
    return y


@tool('plot.donut', 'Render a labeled SVG donut chart with percentages and a total for up to eight positive parts.',
      _SERIES, {'total': 100, 'percent': [30, 20, 50]})
def donut(labels: list[str], values: list[float], title: str = 'Composition') -> dict:
    _check(labels, len(values), 8, 22)
    require(min(values) > 0, 'Supply positive values')
    total = sum(values)
    out = [_label(241, 295, _num(total), 26, _INK, 'middle', 700),
           _label(241, 319, 'TOTAL', 12, _MUTED, 'middle')]
    p = 0
    for i, (s, v) in enumerate(zip(labels, values)):
        frac = v/total
        angle = 360*p - 90
        c = _COLORS[i]
        y = 290 + (i-(len(values)-1)/2)*42
        out.extend([f'<circle cx="241" cy="289" r="137" fill="none" stroke="{c}" stroke-width="65" '
                    f'stroke-dasharray="{math.tau*137*frac:.5f} 1000" transform="rotate({angle:.5f} 241 289)"/>',
                    _rect(469,y-12,14,14,c,3), _label(496,y,s,15),
                    _label(830,y,f'{frac:.1%}',15,_INK,'end',700)])
        p += frac
    return _svg('donut', title, 'Share of the total', out, total=total, percent=[100*v/total for v in values])


@tool('plot.treemap', 'Create an area-proportional SVG treemap with recursive long-side partitioning and tooltips.',
      _SERIES, {'largest': 'West', 'tiles': 3})
def treemap(labels: list[str], values: list[float], title: str = 'Relative size') -> dict:
    _check(labels, len(values), 48)
    require(min(values) > 0, 'Treemap sizes must be positive')
    out = []
    def draw(indices, x, y, w, h):
        if len(indices) == 1:
            i = indices[0]
            c = _COLORS[i%8]
            out.extend([f'<g><title>{_esc(labels[i])} · {values[i]}</title>', _rect(x,y,max(0,w-2),max(0,h-2),c,3)])
            if w >= max(100, 10*len(labels[i])+20) and h >= 58:
                out.extend([_label(x+10,y+24,labels[i],15,'white',weight=700),
                            _label(x+10,y+45,_num(values[i]),13,'white')])
            out.append('</g>')
            return
        total = sum(values[i] for i in indices)
        cut = min(range(1, len(indices)), key=lambda k: abs(total/2 - sum(values[i] for i in indices[:k])))
        frac = min(1, sum(values[i] for i in indices[:cut])/total)
        if w >= h:
            draw(indices[:cut], x, y, w*frac, h)
            draw(indices[cut:], x+w*frac, y, w*(1-frac), h)
        else:
            draw(indices[:cut], x, y, w, h*frac)
            draw(indices[cut:], x, y+h*frac, w, h*(1-frac))
    indices = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    draw(indices, 34, 96, 814, 382)
    return _svg('treemap', title, 'Area represents value · hover for exact values', out,
                largest=labels[indices[0]], tiles=len(labels))


@tool('plot.heatmap', 'Visualize a rectangular matrix as an annotated SVG heat map with a continuous color scale.',
      _MATRIX, {'min': 1, 'max': 6, 'cells': 6})
def heatmap(rows: list[str], columns: list[str], values: list[list[float]], title: str = 'Heat map') -> dict:
    _check(rows, len(values), 24, 15)
    _check(columns, len(values[0]), 10, 7)
    require(all(len(row) == len(columns) for row in values), 'Use a rectangular matrix')
    lo, hi = min(map(min, values)), max(map(max, values))
    norm = _scale(lo, hi, 0, 1)
    size = 680/len(columns)
    out = [_label(160+(j+.5)*size, 110, s, 12, _MUTED, 'middle') for j,s in enumerate(columns)]
    for i, row in enumerate(values):
        y = 124 + 39*i
        out.append(_label(151, y+23, rows[i], 13, _INK, 'end'))
        for j, value in enumerate(row):
            x = 160 + j*size
            col = _hex(a+(b-a)*norm(value) for a,b in zip((232,246,246),(7,83,90)))
            ink = _INK if _lum(_rgb(col)) > .3 else 'white'
            out.extend([_rect(x,y,size-2,37,col,3), _label(x+size/2,y+23,_num(value),11,ink,'middle')])
    return _svg('heatmap', title, f'Light {_num(lo)} to dark {_num(hi)}', out, 154+39*len(rows),
                min=lo, max=hi, cells=len(rows)*len(columns))


@tool('plot.boxplot', 'Compare distributions with SVG box plots, interpolated quartiles, Tukey whiskers and outlier markers.',
      {'labels': ['A'], 'groups': [[1, 2, 3, 4, 20]]}, {'medians': [3], 'outliers': [1]})
def boxplot(labels: list[str], groups: list[list[float]], title: str = 'Distributions') -> dict:
    _check(labels, len(groups), 16)
    require(all(groups) and sum(map(len, groups)) <= 700, 'Use nonempty groups up to 700 total values')
    lo, hi = min(map(min, groups)), max(map(max, groups))
    x = _scale(lo, hi, 204, 818)
    out, medians, outliers = [], [], []
    for v in _ticks(lo, hi):
        out.extend([_line(x(v),108,x(v),120+len(groups)*50), _label(x(v),100,_num(v),12,_MUTED,'middle')])
    for i, group in enumerate(groups):
        g, y = sorted(group), 139+50*i
        def q(t):
            p = t*(len(g)-1)
            return g[int(p)] + (p-int(p))*(g[math.ceil(p)]-g[int(p)])
        a, b, c = q(.25), q(.5), q(.75)
        half = 1.5*(c-a)
        inside = [v for v in g if a-half <= v <= c+half]
        medians.append(b)
        outliers.append(len(g)-len(inside))
        out.extend([_label(174,y+4,labels[i],13,_INK,'end'), _line(x(inside[0]),y,x(inside[-1]),y,_INK,2),
                    _rect(x(a),y-12,x(c)-x(a),24,'#7CCFC5'), _line(x(b),y-12,x(b),y+12,_INK,3)])
        for v in [inside[0],inside[-1]]:
            out.append(_line(x(v), y-7, x(v), y+7,_INK,2))
        out.extend(_dot(x(v),y,3,_RED) for v in g if v < a-half or v > c+half)
    return _svg('boxplot', title, 'Whiskers span data within 1.5 IQR · red points are outliers', out,
                145+len(groups)*50, medians=medians, outliers=outliers)


@tool('plot.histogram', 'Draw an equal-width SVG frequency histogram with closed final bin and count axis.',
      {'values': [1, 2, 3, 4, 5], 'bins': 2}, {'counts': [2, 3]})
def histogram(values: list[float], bins: int, title: str = 'Frequency distribution') -> dict:
    require(values and 1 <= bins <= 60 and min(values) < max(values), 'Use nonconstant observations and 1–60 bins')
    lo, hi = min(values), max(values)
    counts, out = [0]*bins, []
    for v in values:
        counts[min(bins-1, int((v-lo)/(hi-lo)*bins))] += 1
    y = _axis(out, 0, max(counts))
    for i, count in enumerate(counts):
        out.append(_rect(108+726*i/bins, y(count), 726/bins-1, 441-y(count), _TEAL))
    for v in _ticks(lo, hi):
        out.append(_label(108+726*((v-lo)/(hi-lo)),465,_num(v),12,_MUTED,'middle'))
    return _svg('histogram', title, f'{len(values)} samples · {bins} equal-width bins', out,
                counts=counts, edges=[lo+(hi-lo)*i/bins for i in range(bins+1)])


@tool('plot.candles', 'Render an SVG candlestick chart from ordered open, high, low and close bars.',
      {'bars': [[12, 17, 10, 16], [16, 20, 11, 14]]}, {'up': 1, 'down': 1, 'high': 20})
def candles(bars: list[list[float]], title: str = 'Price range') -> dict:
    require(1 <= len(bars) <= 100 and all(len(r)==4 and r[2] <= min(r[0],r[3]) <= max(r[0],r[3]) <= r[1]
            for r in bars), 'Use 1–100 valid OHLC bars')
    lo, hi = min(r[2] for r in bars), max(r[1] for r in bars)
    out = []
    y = _axis(out, lo, hi)
    step = 726/len(bars)
    for i, (op, high, low, close) in enumerate(bars):
        x = 108 + (i+.5)*step
        color = _TEAL if close >= op else _RED
        size = min(34, step*.64)
        out.extend([_line(x,y(high),x,y(low),color,1.5), _rect(x-size/2,min(y(op),y(close)),size,
                    max(1.5,abs(y(close)-y(op))),color)])
        if i % math.ceil(len(bars)/12) == 0:
            out.append(_label(x,466,i+1,12,_MUTED,'middle'))
    return _svg('candles', title, 'Open to close · green flat or up · red down · wicks show range', out,
                up=sum(r[3]>r[0] for r in bars), down=sum(r[3]<r[0] for r in bars), high=hi, low=lo)


@tool('plot.waterfall', 'Explain cumulative gains and losses with an SVG waterfall, running connectors and final total.',
      {'labels': ['Sales', 'Cost'], 'changes': [300, -170]}, {'total': 130, 'running': [300, 130]})
def waterfall(labels: list[str], changes: list[float], title: str = 'Changes') -> dict:
    _check(labels, len(changes), 9, 8)
    running = [0]
    for value in changes:
        running.append(running[-1] + value)
    out = []
    y = _axis(out, min(running), max(running))
    step = 726/len(running)
    for i, s in enumerate([*labels, 'Total']):
        x = 108 + (i+.5)*step
        a, b = (running[i], running[i+1]) if i < len(changes) else (0, running[-1])
        color = _INK if i == len(changes) else _TEAL if a <= b else _RED
        out.extend([_rect(x-step*.32, min(y(a),y(b)), step*.64, max(1,abs(y(a)-y(b))),color),
                    _label(x,463,s,12,_INK,'middle'), _label(x,481,_num(b-a),11,color,'middle')])
        if i < len(changes):
            out.append(_line(x+step*.32,y(b),x+step*.68,y(b),_MUTED))
    return _svg('waterfall', title, 'Contributions by step · final column shows net change', out,
                total=running[-1], running=running[1:])


@tool('plot.slope', 'Compare paired before and after values in a labeled dumbbell plot with signed changes.',
      {'labels': ['A', 'B'], 'before': [4, 7], 'after': [6, 3]}, {'changes': [2, -4]})
def slope(labels: list[str], before: list[float], after: list[float], title: str = 'Before and after') -> dict:
    _check(labels, len(before), 20)
    require(len(after) == len(before), 'Match each pair')
    lo, hi = min(before+after), max(before+after)
    x = _scale(lo, hi, 198, 720)
    out = [_label(x(t),104,_num(t),12,_MUTED,'middle') for t in _ticks(lo,hi)]
    for i,(a,b) in enumerate(zip(before,after)):
        y = 133+37*i
        out.extend([_label(170,y+5,labels[i],13,_INK,'end'), _line(198,y,720,y),
                    _line(x(a),y,x(b),y,_MUTED,2), _dot(x(a),y,8,_GOLD), _dot(x(b),y,6,_TEAL),
                    _label(835,y+4,f'{b-a:+.4g}',13,_INK,'end')])
    return _svg('pairs', title, 'Gold before · teal after · signed change at right', out, 144+37*len(labels),
                changes=[b-a for a,b in zip(before,after)])


@tool('plot.radar', 'Map scores on a common zero-based scale to a labeled SVG radar polygon.',
      _SERIES, {'axes': 3, 'peak': 'West'})
def radar(labels: list[str], values: list[float], maximum: float = 100, title: str = 'Score profile') -> dict:
    _check(labels, len(values), 12, 14)
    require(len(values) >= 3 and maximum > 0 and min(values) >= 0 and max(values) <= maximum,
            'Provide 3–12 nonnegative values within the scale')
    def point(i,r):
        a = i*math.tau/len(values)
        return 440 + r*math.sin(a), 302-r*math.cos(a)
    def poly(radii, color, fill='none'):
        points = ' '.join('%.2f,%.2f'%point(i,r) for i,r in enumerate(radii))
        return f'<polygon points="{points}" stroke="{color}" stroke-width="1.5" fill="{fill}" fill-opacity=".23"/>'
    out = [poly([r]*len(values), _GRID) for r in range(34,171,34)]
    out += [_line(440,302,*point(i,170)) for i in range(len(values))]
    radii = [v/maximum*170 for v in values]
    out.append(poly(radii, _TEAL, _TEAL))
    for i, (s,r) in enumerate(zip(labels,radii)):
        x,y = point(i,201)
        anchor = 'start' if x>441 else 'end' if x<439 else 'middle'
        out.extend([_dot(*point(i,r),4,_TEAL), _label(x,y+4,f'{s} · {_num(values[i])}',13,_INK,anchor)])
    return _svg('radar', title, f'Five rings · scale 0 to {_num(maximum)}', out, 544,
                axes=len(labels), peak=labels[values.index(max(values))])


@tool('plot.gantt', 'Draw a Gantt schedule from task names and ISO date ranges including the final day.',
      {'labels': ['Plan', 'Build'], 'start': ['2026-03-12', '2026-03-14'], 'end': ['2026-03-13', '2026-03-16']},
      {'spanDays': 5, 'durations': [2, 3]})
def gantt(labels: list[str], start: list[str], end: list[str], title: str = 'Schedule') -> dict:
    import datetime
    _check(labels, len(start), 28)
    require(len(end) == len(start), 'Provide task end dates')
    a = [datetime.date.fromisoformat(s).toordinal() for s in start]
    b = [datetime.date.fromisoformat(s).toordinal()+1 for s in end]
    require(all(i < j for i,j in zip(a,b)), 'Each task ends on or after its start date')
    low, high = min(a), max(b)
    x = _scale(low, high, 201, 784)
    out = []
    ticks = sorted({round(v) for v in _ticks(low, high-1)})
    for n in ticks:
        xx = x(n+.5)
        out.extend([_line(xx,115,xx,117+len(a)*35),
                    _label(xx,105,datetime.date.fromordinal(n).isoformat(),11,_MUTED,'middle')])
    for i, (s, l, r) in enumerate(zip(labels,a,b)):
        y = 121 + i*35
        out.extend([_label(185,y+17,s,13,_INK,'end'), _rect(x(l),y,max(1,x(r)-x(l)),23,_COLORS[i%8],3),
                    _label(853,y+17,f'{r-l}d',12,_MUTED,'end')])
    return _svg('gantt', title, 'Calendar dates · inclusive duration at right', out, 145+35*len(a),
                spanDays=high-low, durations=[r-l for l,r in zip(a,b)])


@tool('plot.bubble', 'Plot three measures in SVG with independent x and y scales and circle areas proportional to size.',
      {'points': [[10, 90, 4], [35, 15, 2]]}, {'points': 2, 'largestIndex': 0})
def bubble(points: list[list[float]], title: str = 'Bubble chart') -> dict:
    require(points and all(len(p)==3 and p[2] > 0 for p in points), 'Use x, y, positive size triples')
    xs,ys,zs = zip(*points)
    out = []
    x = _scale(min(xs), max(xs), 125, 805)
    y = _scale(min(ys), max(ys), 424, 137)
    for v in _ticks(min(xs),max(xs)):
        out.extend([_line(x(v),100,x(v),455), _label(x(v),478,_num(v),11,_MUTED,'middle')])
    for v in _ticks(min(ys),max(ys)):
        out.extend([_line(92,y(v),839,y(v)), _label(86,y(v)+4,_num(v),11,_MUTED,'end')])
    for a,b,z in sorted(points,key=lambda p:-p[2]):
        out.extend([f'<g><title>{a}, {b} · {z}</title>', _dot(x(a),y(b),30*math.sqrt(z/max(zs)),_TEAL,.53), '</g>'])
    return _svg('bubble', title, f'Area represents size · maximum {_num(max(zs))}', out,
                points=len(points), largestIndex=zs.index(max(zs)))


@tool('plot.pyramid', 'Compare two population series by age band with a mirrored SVG population pyramid.',
      {'labels': ['Older', 'Younger'], 'left': [55, 80], 'right': [60, 70]}, {'totals': [135, 130]})
def pyramid(labels: list[str], left: list[float], right: list[float], title: str = 'Population pyramid',
            leftName: str = 'Group A', rightName: str = 'Group B') -> dict:
    _check(labels, len(left), 28, 13)
    _check([leftName,rightName],2,2,22)
    require(len(left)==len(right) and min(left+right)>=0 and max(left+right)>0, 'Use two matching nonnegative series')
    peak = max(left+right)
    out = [_label(370,104,leftName,14,_TEAL,'end',700), _label(510,104,rightName,14,_INK,'start',700)]
    for i,(s,a,b) in enumerate(zip(labels,left,right)):
        y = 119+i*29
        w,v = a/peak*262,b/peak*262
        out.extend([_rect(370-w,y,w,23,_TEAL), _rect(510,y,v,23,_INK), _label(440,y+16,s,13,_INK,'middle'),
                    _label(364-w,y+16,_num(a),12,_MUTED,'end'), _label(516+v,y+16,_num(b),12,_MUTED)])
    return _svg('pyramid',title,'Both sides use the same scale',out,151+len(labels)*29, totals=[sum(left),sum(right)])


@tool('plot.network', 'Draw an undirected circular network diagram from named nodes and zero-based edges with degree sizing.',
      {'labels': ['A', 'B', 'C'], 'edges': [[0, 1], [1, 2]]}, {'degree': [1, 2, 1]})
def network(labels: list[str], edges: list[list[int]], title: str = 'Connections') -> dict:
    n = len(labels)
    _check(labels,n,16,12)
    require(len(edges) <= 120 and all(len(e)==2 and 0<=min(e)<max(e)<n for e in edges),
            'Use at most 120 non-loop pairs of zero-based indices')
    require(len(set(tuple(sorted(e)) for e in edges)) == len(edges), 'Repeated edge')
    def point(i, r):
        return (440 + r*math.sin(math.tau*i/n),305 - r*math.cos(math.tau*i/n))
    degree, out = [0]*n, []
    for a,b in edges:
        degree[a] += 1
        degree[b] += 1
        out.append(_line(*point(a,164), *point(b,164), '#AABCCB',1.8))
    for i, label in enumerate(labels):
        x,y = point(i,202)
        anchor = 'middle' if 439<=x<=441 else 'start' if x>441 else 'end'
        out.extend([_dot(*point(i,164),7+degree[i],_TEAL), _label(x,y+4,label,13,_INK,anchor)])
    return _svg('network', title, 'Circle radius increases with number of links', out, 552, degree=degree, links=len(edges))


@tool('plot.forest', 'Display point estimates and confidence intervals in an SVG forest plot with reference line.',
      {'labels': ['Study A', 'Study B'], 'intervals': [[.1, .2, .35], [-.2, .1, .25]]},
      {'crossesReference': [False, True]})
def forest(labels: list[str], intervals: list[list[float]], reference: float = 0, title: str = 'Estimates') -> dict:
    _check(labels,len(intervals),28)
    require(all(len(r)==3 and r[0]<=r[1]<=r[2] for r in intervals), 'Use low, estimate and high triples')
    lo = min(reference, min(row[0] for row in intervals))
    hi = max(reference, max(row[2] for row in intervals))
    x = _scale(lo,hi,210,814)
    out = [_label(x(v),105,_num(v),12,_MUTED,'middle') for v in _ticks(lo,hi)]
    out.append(_line(x(reference),116,x(reference),122+35*len(labels),_GOLD,2))
    crossed = []
    for i, (l, est, r) in enumerate(intervals):
        y = 137+i*35
        crossed.append(l <= reference <= r)
        out.extend([_label(178,y+4,labels[i],13,_INK,'end'), _line(x(l),y,x(r),y,_INK,2),
                    _line(x(l),y-5,x(l),y+5,_INK), _line(x(r),y-5,x(r),y+5,_INK),
                    _rect(x(est)-6,y-6,12,12,_TEAL)])
    return _svg('forest',title,f'Squares show estimates · gold line at {_num(reference)}',out,145+35*len(labels),
                crossesReference=crossed)


@tool('plot.pareto', 'Rank contributors and overlay a cumulative percentage curve in a Pareto diagram with 80 percent cutoff.',
      _SERIES, {'order': ['West', 'North', 'South'], 'for80Percent': 2})
def pareto(labels: list[str], values: list[float], title: str = 'Pareto analysis') -> dict:
    _check(labels,len(values),10,8)
    require(min(values)>=0 and max(values)>0, 'Supply nonnegative contributions with a positive total')
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    out = []
    y = _axis(out,0,max(values),right=788)
    acc, total, step, prev = 0,sum(values),680/len(values),None
    cutoff = None
    for i, j in enumerate(order):
        acc += values[j]
        xx = 108 + step*(i+.5)
        yy = 441 - 335*(acc/total)
        if cutoff is None and acc/total >= .8-1e-14:
            cutoff = i+1
        out.extend([_rect(xx-step*.36,y(values[j]),step*.72,441-y(values[j]),'#85CFC2'),
                    _label(xx,467,labels[j],12,_INK,'middle')])
        if prev:
            out.append(_line(*prev,xx,yy,_INK,2))
        out.append(_dot(xx,yy,5,_INK))
        prev = (xx,yy)
    out.append(_line(108,173,788,173,_GOLD,1.5))
    for pct in [0,50,80,100]:
        out.append(_label(799,445-pct*3.35,f'{pct}%',12,_MUTED))
    return _svg('pareto', title, 'Descending amounts · cumulative percentage at right · gold marks 80%', out,
                order=[labels[i] for i in order], for80Percent=cutoff)


@tool('plot.flow', 'Build a two-column Sankey flow diagram from a matrix of nonnegative source to destination amounts.',
      _MATRIX, {'total': 18, 'rowTotals': [11, 7], 'columnTotals': [5, 6, 7]})
def flow(rows: list[str], columns: list[str], values: list[list[float]], title: str = 'Flows') -> dict:
    _check(rows,len(values),8,14)
    _check(columns,len(values[0]),8,14)
    require(all(len(r)==len(columns) and min(r)>=0 for r in values), 'Use nonnegative rectangular amounts')
    left, right = list(map(sum,values)), list(map(sum,zip(*values)))
    require(min(left+right)>0, 'Every source and destination must have positive flow')
    total = sum(left)
    gap = 25
    span = 366 - gap*(max(len(left),len(right))-1)
    def side(totals):
        pos = 100 + (366 - span - gap*(len(totals)-1))/2
        starts = []
        for v in totals:
            starts.append(pos)
            pos += span*(v/total) + gap
        return starts
    a, b = side(left), side(right)
    out, targets = [], b.copy()
    for i, row in enumerate(values):
        start = a[i]
        for j, value in enumerate(row):
            if value == 0:
                continue
            width, end = span*(value/total),targets[j]
            out.append(f'<path d="M181 {start:.3f} C415 {start:.3f} 465 {end:.3f} 699 {end:.3f} '
                       f'v{width:.3f} C465 {end+width:.3f} 415 {start+width:.3f} 181 {start+width:.3f} Z" '
                       f'fill="{_COLORS[i]}" opacity=".55"><title>{value}</title></path>')
            start += width
            targets[j] += width
    for x, positions, totals, labels in [(169,a,left,rows),(699,b,right,columns)]:
        for i, (pos, amt, s) in enumerate(zip(positions,totals,labels)):
            width = span*(amt/total)
            out.extend([_rect(x,pos,12,width,_COLORS[i] if x==169 else _INK),
                        _label(160 if x==169 else 720,pos+width/2+4,s,13,_INK,'end' if x==169 else 'start')])
    return _svg('flows',title,f'Band thickness represents amount · total {_num(total)}',out,
                total=total,rowTotals=left,columnTotals=right)


@tool('plot.ternary', 'Normalize three-part compositions and plot their proportions on a labeled triangular grid.',
      {'labels': ['A', 'B', 'C'], 'samples': [[1, 2, 1]]}, {'fractions': [[.25, .5, .25]]})
def ternary(labels: list[str], samples: list[list[float]], title: str = 'Three-part mixtures') -> dict:
    _check(labels,3,3,18)
    require(samples and all(len(r)==3 and min(r)>=0 and sum(r)>0 for r in samples), 'Use nonnegative nonzero triples')
    def xy(p):
        a,b,c = p
        return (440*a+220*b+660*c,120*a+501*(b+c))
    out, fractions = [], []
    for i in range(3):
        for k in range(5):
            p = [k/5, 1-k/5, 0]
            q = [k/5, 0, 1-k/5]
            out.append(_line(*xy(p[i:]+p[:i]),*xy(q[i:]+q[:i]),_INK if k==0 else _GRID))
    for (x,y),s in zip([(440,105),(220,527),(660,527)],labels):
        out.append(_label(x,y,s,14,_INK,'middle',700))
    for sample in samples:
        parts = [v/sum(sample) for v in sample]
        fractions.append(parts)
        out.append(_dot(*xy(parts),5,_TEAL,.6))
    return _svg('ternary',title,'Each corner is 100% of one part · grid steps of 20%',out,563,
                fractions=fractions, points=len(samples))


@tool('plot.calendar', 'Render daily activity as a full-year SVG calendar heat map with weekdays, month labels and tooltips.',
      {'year': 2024, 'activity': {'2024-02-29': 3, '2024-03-01': 5}}, {'days': 366, 'active': 2, 'peak': 5})
def calendar_map(year: int, activity: dict, title: str = 'Activity') -> dict:
    import calendar
    import datetime
    require(1 <= year <= 9999 and activity and all(type(v) in (int,float) and v>=0 for v in activity.values()),
            'Supply a year and ISO dates with nonnegative values')
    days = 365 + int(calendar.isleap(year))
    first = datetime.date(year,1,1)
    dates = [first+datetime.timedelta(days=i) for i in range(days)]
    require(activity.keys() <= {d.isoformat() for d in dates}, 'Use YYYY-MM-DD dates within the requested year')
    peak = max(activity.values())
    months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    out = [_label(71,136+14*i,s,11,_MUTED,'end') for i,s in enumerate('M T W T F S S'.split())]
    for i,d in enumerate(dates):
        x, y = 80+14*((i+first.weekday())//7),125+14*d.weekday()
        if d.day == 1:
            out.append(_label(x,111,months[d.month-1],12,_INK))
        v = activity.get(d.isoformat(),0)
        c = ['#E7EDF3','#B4E4DB','#67C5B5','#258F80','#095950'][math.ceil(4*(v/peak)) if peak else 0]
        out.append(f'<g><title>{d.isoformat()} · {v}</title>{_rect(x,y,12,12,c,2)}</g>')
    return _svg('activity',title,f'{year:04d} · darker cells indicate more activity · peak {_num(peak)}',out,260,
                days=days,active=sum(v>0 for v in activity.values()),peak=peak)
