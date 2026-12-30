"""Original offline SVG production.

The inert jankovicsandras/imagetracerjs selection suggested color-layer
tracing. These paths instead follow directed unit lattice edges, without
curve fitting or quantization. The rolyatmax/watercolor-canvas selection
inspired overlapping translucent pigment layers. The ridges, shoreline,
trees, flowers, leaves and other artwork here are procedural vector geometry.
"""
import math
import random
from collections import Counter
from html import escape
from lab_core import artifact, require, tool
from lab_files_color import _hex, _lum, _rgb


def _num(x):
    return f'{x:.3f}'.rstrip('0').rstrip('.') or '0'


def _document(filename, title, box, size, content, **metadata):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{size[0]}" height="{size[1]}" viewBox="{box}" role="img">'
           f'<title>{escape(title)}</title>{"".join(content)}</svg>')
    return artifact(filename+'.svg', 'image/svg+xml', svg, **metadata)


def _grid(pixels, palette, transparent):
    require(pixels and pixels[0] and len(pixels)*len(pixels[0]) <= 4096 and
            all(len(row) == len(pixels[0]) for row in pixels),
            'Supply a rectangular image of 1–4096 pixels')
    if palette:
        require(len(palette) <= 256 and all(type(i) is int and 0 <= i < len(palette)
                                           for row in pixels for i in row),
                'Use valid indices into a palette of up to 256 colors')
        colors = [_hex(_rgb(c)) for c in palette]
    else:
        # In first-seen order, so callers can use the same layer controls
        # on literal hex matrices and on indexed quantizer output.
        index = {}
        pixels = [[index.setdefault(_hex(_rgb(c)), len(index)) for c in row] for row in pixels]
        require(len(index) <= 256, 'Reduce to 256 colors first')
        colors = list(index)
    require(-1 <= transparent < len(colors), 'Use -1 or a valid transparent index')
    counts = Counter(i for row in pixels for i in row if i != transparent)
    require(counts, 'Image has no visible pixels')
    return pixels, colors, counts


def _boundaries(pixels, transparent):
    """Visit each interface once. Direct each exposed side so its interior
    lies to the right, in screen coordinates with y increasing downward.
    """
    height, width = len(pixels), len(pixels[0])
    for y in range(height+1):
        for x in range(width+1):
            if x < width:
                above = pixels[y-1][x] if y else transparent
                below = pixels[y][x] if y < height else transparent
                if below != above:
                    yield (x, y), (x+1, y), below, above
            if y < height:
                left = pixels[y][x-1] if x else transparent
                right = pixels[y][x] if x < width else transparent
                if left != right:
                    yield (x, y), (x, y+1), left, right


def _corners(points, closed):
    compressed = []
    for i, (x, y) in enumerate(points):
        if closed or 0 < i < len(points)-1:
            a, b = points[i-1], points[(i+1) % len(points)]
            if a[0] == x == b[0] or a[1] == y == b[1]:
                continue
        compressed.append((x, y))
    return compressed


def _path(points, closed):
    x, y = points[0]
    commands = [f'M{x} {y}']
    for u, v in points[1:]:
        commands.append(f'V{v}' if x == u else f'H{u}')
        x = u
    if closed:
        commands.append('Z')
    return ''.join(commands)


def _area(loop):
    return sum(x*v-y*u for (x, y), (u, v) in zip(loop, loop[1:]+loop[:1]))//2


def _loops(edges):
    # At a diagonal contact we turn right, keeping four-connected objects
    # distinct. A loop may revisit the contact, so stop on the starting edge.
    outgoing = {}
    for a, b in edges:
        outgoing.setdefault(a, []).append(b)
    visited = set()
    for start in edges:
        if start in visited:
            continue
        edge = start
        points = []
        while edge not in visited:
            visited.add(edge)
            a, b = edge
            points.append(a)
            choices = outgoing[b]
            if len(choices) == 1:
                c = choices[0]
            else:
                c = b[0]-(b[1]-a[1]), b[1]+(b[0]-a[0])
            edge = b, c
        require(edge == start, 'Contour could not be closed')
        yield _corners(points, True)


_RING = {'pixels': [[1, 1, 1], [1, 0, 1], [1, 1, 1]], 'palette': ['#FFF1D6', '#0A6464'], 'transparent': 0}


@tool('art.trace_svg',
      'Trace exact vector color layers with transparent holes, preserving four-connected regions. Use a '
      '#RRGGBB matrix in pixels or integer pixels with a palette. Optional order lists visible color indices.',
      _RING, {'layers': 1, 'holes': 1, 'regions': 1, 'vertices': 8, 'visiblePixels': 8})
def trace_svg(pixels: list[list], palette: list[str] = [], transparent: int = -1, order: list[int] = [],
              scale: int = 24) -> dict:
    grid, colors, counts = _grid(pixels, palette, transparent)
    require(1 <= scale <= 128, 'Use a scale of 1–128 pixels per cell')
    order = order or sorted(counts)
    require(len(order) == len(counts) and set(order) == counts.keys(), 'List each visible layer index exactly once')
    edges = {i: [] for i in counts}
    for a, b, front, back in _boundaries(grid, transparent):
        if front != transparent:
            edges[front].append((a, b))
        if back != transparent:
            edges[back].append((b, a))
    layers, holes, regions, vertices = [], 0, 0, 0
    for i in order:
        paths = []
        area = 0
        for loop in _loops(edges[i]):
            signed = _area(loop)
            area += signed
            holes += signed < 0
            regions += signed > 0
            vertices += len(loop)
            paths.append(_path(loop, True))
        require(area == counts[i], 'Traced area differs from source')
        layers.append(f'<path id="layer-{i}" fill="{colors[i]}" d="{"".join(paths)}"/>')
    w, h = len(grid[0]), len(grid)
    content = ['<g fill-rule="evenodd" shape-rendering="crispEdges">', *layers, '</g>']
    return _document('traced', 'Traced color layers', f'0 0 {w} {h}', (w*scale, h*scale), content,
                     layers=len(layers), holes=holes, regions=regions, vertices=vertices,
                     visiblePixels=sum(counts.values()), order=order, palette=colors,
                     areas=[counts[i] for i in order], width=w, height=h)


def _trails(edges):
    """Hierholzer walks with a virtual hub splitting odd-degree components
    into the minimum number of open trails. Even components need one each.
    """
    graph = {}
    for a, b in edges:
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    hub = (-1, -1)
    odd = [v for v in graph if len(graph[v]) % 2]
    graph[hub] = set(odd)
    for v in odd:
        graph[v].add(hub)
    # Pop from the already ordered odd list so the hub never needs sorting.
    for start in [hub, *sorted(graph)]:
        if not graph[start]:
            continue
        stack, walk = [start], []
        while stack:
            a = stack[-1]
            if not graph[a]:
                walk.append(stack.pop())
                continue
            if a == hub:
                while odd[-1] not in graph[hub]:
                    odd.pop()
                b = odd.pop()
            else:
                # Prefer straight continuation, then real edges in grid order.
                straight = ((2*a[0]-stack[-2][0], 2*a[1]-stack[-2][1])
                            if len(stack) > 1 and stack[-2] != hub else None)
                b = straight if straight in graph[a] else min(graph[a], key=lambda x: (x == hub, x))
            graph[a].remove(b)
            graph[b].remove(a)
            stack.append(b)
        trail = []
        for v in walk:
            if v == hub:
                if trail:
                    yield trail
                    trail = []
            else:
                trail.append(v)
        if trail:
            yield trail


@tool('art.plotter_svg',
      'Create physical-size pen plotter SVG paths from hex or indexed pixels. Draw shared boundaries once, '
      'or silhouette only. Use a minimum number of continuous trails and report pen-down length in mm.',
      {'pixels': [[0, 1]], 'palette': ['#093A4D', '#D45738'], 'pitch_mm': 5},
      {'edgeUnits': 7, 'ink_mm': 35, 'trails': 1, 'penLifts': 0})
def plotter_svg(pixels: list[list], palette: list[str] = [], transparent: int = -1, silhouette: bool = False,
                pitch_mm: float = 4, pen_mm: float = .3, ink: str = '#1E3642') -> dict:
    grid, _, _ = _grid(pixels, palette, transparent)
    require(.25 <= pitch_mm <= 50 and .05 <= pen_mm <= min(5, pitch_mm), 'Use pitch 0.25–50 mm and a narrower pen')
    color = _hex(_rgb(ink))
    edges = [(a, b) for a, b, front, back in _boundaries(grid, transparent)
             if not silhouette or transparent in (front, back)]
    paths = []
    traversed = 0
    for trail in _trails(edges):
        closed = trail[0] == trail[-1]
        traversed += len(trail)-1
        paths.append(_path(_corners(trail[:-1] if closed else trail, closed), closed))
    require(traversed == len(edges), 'Plotter walk did not cover every edge')
    w, h = len(grid[0])+2, len(grid)+2
    body = [f'<path d="{"".join(paths)}" fill="none" stroke="{color}" stroke-width="{_num(pen_mm/pitch_mm)}" '
            'stroke-linecap="round" stroke-linejoin="round"/>']
    size = (_num(w*pitch_mm)+'mm', _num(h*pitch_mm)+'mm')
    return _document('outlines', 'Single-pass pixel boundaries', f'-1 -1 {w} {h}', size, body,
                     edgeUnits=len(edges), ink_mm=len(edges)*pitch_mm, trails=len(paths), penLifts=len(paths)-1,
                     sheet_mm=[w*pitch_mm, h*pitch_mm])


def _text(x, y, text, size, color='#1D3A3C', align='start', weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{align}" fill="{color}">{escape(str(text))}</text>')


_BLOOM = {
    'pixels': [[int(i) for i in row] for row in
               ('000202000', '002222200', '022333220', '002232200', '000121000', '010010010',
                '011111110', '001111100', '000010000', '000010000')],
    'palette': ['#FFFAED', '#28695A', '#B23D43', '#F3B03B'], 'transparent': 0,
}


@tool('art.cross_stitch',
      'Produce a printable counted cross-stitch SVG grid and thread key for a hex or indexed design up to '
      '32×32 stitches and 16 visible colors. Fabric count is full crosses per inch. Optional monochrome chart.',
      _BLOOM, {'width': 9, 'height': 10, 'threads': 3, 'stitches': 39})
def cross_stitch(pixels: list[list], palette: list[str] = [], transparent: int = -1, fabric_count: int = 14,
                 border_cm: float = 5, monochrome: bool = False, title: str = 'Cross-stitch sampler') -> dict:
    grid, colors, counts = _grid(pixels, palette, transparent)
    w, h = len(grid[0]), len(grid)
    require(max(w, h) <= 32 and len(counts) <= 16, 'Limit to 32 stitches per side and 16 thread colors')
    require(5 <= fabric_count <= 40 and 0 <= border_cm <= 50, 'Use 5–40 stitches per inch and a 0–50 cm border')
    require(title.strip() and title.isprintable() and len(title) <= 28, 'Use a short printable title')
    finished = [round(n*25.4/fabric_count, 2) for n in (w, h)]
    cut = [math.ceil(n*25.4/fabric_count + 20*border_cm) for n in (w, h)]
    threads = sorted(counts)
    symbols = {i: letter for i, letter in zip(threads, 'ABCDEFGHJKLMNPRT')}
    pitch = min(39, 720//max(w, h))
    key_x = max(462, 108 + pitch*w)
    height = max(378, 237+pitch*h, 253+len(counts)*34)
    width = key_x + 268
    body = ['<g font-family="DejaVu Sans,sans-serif">', '<defs>']
    for i in threads:
        fill = 'white' if monochrome else colors[i]
        ink = '#101319' if monochrome or _lum(_rgb(colors[i])) >= .19 else '#FFFFFF'
        glyph = _text(pitch/2, round(pitch*.70), symbols[i], round(pitch*.56), ink, 'middle', 700)
        body.append(f'<g id="thread-{i}"><rect width="{pitch}" height="{pitch}" fill="{fill}"/>{glyph}</g>')
    body += ['</defs>', '<rect width="100%" height="100%" fill="#FFFFFF"/>',
             _text(38, 49, title, 24, weight=700),
             _text(39, 78, f'{w} × {h}  ·  {sum(counts.values())} full crosses  ·  {fabric_count} stitches per inch', 15),
             f'<path d="M39 99H{width-36}" stroke="#1B5C58" stroke-width="2"/>',
             _text(key_x, 141, 'Thread key', 18, weight=700),
             _text(width-38, 141, 'Stitches', 13, align='end')]
    for k, i in enumerate(threads):
        y = 177+34*k
        body += [_text(key_x, y, symbols[i], 16, weight=700),
                 f'<rect x="{key_x+27}" y="{y-16}" width="32" height="20" fill="{colors[i]}" stroke="#A0A5A4"/>',
                 _text(key_x+73, y, colors[i], 14), _text(width-38, y, counts[i], 15, align='end', weight=700)]
    body.append('<g transform="translate(59 154)">')
    for y, row in enumerate(grid):
        for x, i in enumerate(row):
            if i != transparent:
                body.append(f'<use x="{x*pitch}" y="{y*pitch}" xlink:href="#thread-{i}"/>')
    for vertical, count in [(True, w), (False, h)]:
        for i in range(count+1):
            pos = i*pitch
            major = i == count or i % 10 == 0
            path = f'M{pos} 0V{pitch*h}' if vertical else f'M0 {pos}H{pitch*w}'
            color = '#233946' if major else '#85969B'
            body.append(f'<path d="{path}" stroke="{color}" stroke-width="{1.6 if major else .65}"/>')
            if i == 1 or (i and i % 5 == 0):
                at = pos-pitch/2
                body.append(_text(at if vertical else -12, -10 if vertical else at+4,
                                  i, 12, align='middle' if vertical else 'end'))
    body += [f'<path fill="#AA3843" d="M{w*pitch/2} -1l-5 -6h10zM-1 {h*pitch/2}l-6 -5v10z"/>', '</g>',
             _text(39, height-48, f'Design  {finished[0]:g} × {finished[1]:g} mm', 16, weight=700),
             _text(39, height-24, f'Cut at least {cut[0]} × {cut[1]} mm for a {border_cm:g} cm border on each side.', 14),
             '</g>']
    return _document('stitch-chart', title, f'0 0 {width} {height}', (width, height), body,
                     width=w, height=h, stitches=sum(counts.values()), threads=len(counts),
                     finished_mm=finished, cut_mm=cut,
                     key=[dict(index=i, symbol=symbols[i], color=colors[i], count=counts[i]) for i in threads])


def _mix(a, b, amount):
    return _hex(x + amount*(y-x) for x, y in zip(_rgb(a), _rgb(b)))


def _coords(points):
    return ' '.join(f'{round(x)} {round(y)}' for x, y in points)


def _path_fill(path, color, opacity=1, gradient=''):
    # Inline style takes precedence in SVG readers. The solid presentation
    # attribute retains color when simple converters ignore paint servers.
    paint = f' style="fill:url(#{gradient})"' if gradient else ''
    return f'<path d="{path}"{paint} fill="{color}" opacity="{_num(opacity)}"/>'


def _stroke(path, color, width=1, opacity=1):
    return (f'<path d="{path}" stroke="{color}" fill="none" stroke-width="{_num(width)}" '
            f'opacity="{_num(opacity)}" stroke-linecap="round" stroke-linejoin="round"/>')


def _wash(rng, x, y, w, h, roughness=.1, samples=32):
    """Closed, low-frequency irregular pigment footprint with feathered edges."""
    phase = rng.uniform(0, math.tau)
    points = []
    for i in range(samples):
        t = i*math.tau/samples
        r = 1 + roughness*(math.sin(t*3+phase)*.5 + rng.uniform(-.75, .75))
        points.append((x+w*r*math.cos(t), y+h*r*math.sin(t)))
    return 'M' + _coords(points) + 'Z'


def _paper(width, height, paper, seed):
    rng = random.Random(seed*31+794)
    # Reusable, static granulation. Short vector marks avoid browser-specific
    # turbulence filters and do not require a raster texture.
    dots = []
    for color, opacity in [('#2C3344', .12), ('#FFFFFF', .45)]:
        d = ''.join(f'M{rng.randrange(127)} {rng.randrange(137)}l{rng.choice([1,2,3])} -1' for _ in range(60))
        dots.append(_stroke(d, color, .85, opacity))
    return (f'<rect width="{width}" height="{height}" fill="{paper}"/>'
            '<defs><pattern id="grain" width="127" height="137" patternUnits="userSpaceOnUse">'
            f'{"".join(dots)}</pattern></defs>')


def _gradient(name, colors):
    stops = ''.join(f'<stop offset="{_num(i/(len(colors)-1))}" stop-color="{color}"/>'
                    for i, color in enumerate(colors))
    return f'<linearGradient id="{name}" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient>'


def _deckle(rng):
    # Torn edges of the taped painting on the paper.
    points = [(x, rng.uniform(32, 38)) for x in range(35, 1166, 10)]
    points += [(rng.uniform(1162, 1168), y) for y in range(43, 762, 11)]
    points += [(x, rng.uniform(762, 768)) for x in range(1165, 34, -10)]
    points += [(rng.uniform(32, 38), y) for y in range(758, 37, -11)]
    return f'<clipPath id="edge"><path d="M{_coords(points)}Z"/></clipPath>'


_SCENES = {
    # High sky, horizon, sun, distant ink, close ink, shallows, paper.
    'alpine': ('#79ADB1', '#FFE6BE', '#E77B47', '#7A8398', '#103B42', '#6F9D9B', '#F9F3E6'),
    'apricot': ('#D99184', '#FFE4AF', '#FFF3CD', '#B86666', '#372B47', '#9E7374', '#FFF4DD'),
    'fjord': ('#5B82A1', '#E8EDF0', '#FFF9D5', '#627A9E', '#112C49', '#527E94', '#F9F9F4'),
    'indigo': ('#252B52', '#D89598', '#FFE9B4', '#87668F', '#141B38', '#464368', '#EFE6DC'),
}


def _sky(t, seed, sun_x, bird_count):
    sky, glow, sun, _, dark, _, paper = t
    rng = random.Random(seed*23+202)
    out = [f'<g id="sky"><rect width="1200" height="580" style="fill:url(#sky-wash)" fill="{_mix(sky, glow, .52)}"/>']
    # Broad and fine overlapping clouds, leaving a quiet opening around the sun.
    for row in range(8):
        x = rng.randint(70, 1120)
        y = rng.randint(50, 295)
        w, h = rng.randint(110, 415), rng.randint(7, 30)
        for _ in range(3):
            path = _wash(rng, x+rng.randint(-70, 70), y+rng.randint(-9, 9), w, h, .28, 27)
            out.append(_path_fill(path, paper if row % 3 else sky, .11))
    for radius, alpha in [(141, .05), (102, .09), (78, .13), (65, .43), (63, .9)]:
        d = _wash(rng, sun_x, 181, radius, radius, .085 if radius > 70 else .02, 44)
        out.append(_path_fill(d, sun, alpha))
    for i in range(7):
        path = _wash(rng, sun_x+rng.randint(-168, 168), rng.randint(183, 250),
                     rng.randint(60, 224), rng.randint(2, 8), .48, 18)
        out.append(_path_fill(path, glow, .3))
    flock = 846 if sun_x < 600 else 343
    for i in range(bird_count):
        x, y = flock+rng.randint(-129, 129), rng.randint(105, 220)
        k = rng.uniform(.45, 1.4)
        angle = rng.randrange(-23, 24)
        out.append(f'<path transform="translate({x} {y}) rotate({angle}) scale({_num(k)})" '
                   f'd="M-14 -5Q-6 -6 0 0Q4 -7 14 -9Q5 -4 0 4Q-5 -3 -14 -5" fill="{dark}" opacity=".83"/>')
    out.append('</g>')
    return out


def _ridge(rng, fraction, roughness):
    """A broad mountain silhouette with fractal residuals around the skyline."""
    phase = rng.uniform(0, math.tau)
    peaks = [(rng.uniform(135, 389), rng.uniform(82, 178)), (rng.uniform(765, 1080), rng.uniform(88, 175))]
    y0 = 358+168*fraction
    points = []
    for x in range(0, 1201, 15):
        peak = sum(max(0., 1-abs(x-center)/335)*height for center, height in peaks)
        base = y0-peak*(.98-.51*fraction)+27*math.sin(x/259+phase)
        base -= (abs(x-600)/600)**1.75*(30+90*fraction)
        points.append([x, base])
    for step in (16, 8, 4, 2, 1):
        offsets = [rng.uniform(-1, 1)*roughness*step**.67*4.9 for _ in range(len(points)//step+2)]
        for i, point in enumerate(points):
            j, rem = divmod(i, step)
            point[1] += offsets[j]+(offsets[j+1]-offsets[j])*rem/step
    return [(x, min(522, max(161, y))) for x, y in points]


def _ranges(t, seed, layers, roughness, mist):
    _, glow, _, far, dark, _, paper = t
    rng = random.Random(seed*11+3841)
    out = ['<g id="mountain-ranges">']
    for i in range(layers):
        fraction = i/(layers-1)
        points = _ridge(rng, fraction, roughness)
        color = _mix(far, dark, fraction)
        fog = _mix(paper, glow, .16)
        top = _mix(color, fog, .34*(1-fraction))
        bottom = _mix(color, fog, mist*.86)
        out.append(f'<defs>{_gradient("ridge"+str(i), (top, bottom))}</defs>')
        for stroke in range(4):
            jitter = [10, 6, 3.5, 2][stroke]
            ridge = [(x+rng.uniform(-3, 3), y+rng.uniform(-jitter, jitter)) for x, y in points]
            d = 'M' + _coords(ridge) + 'V544H0Z'
            out.append(_path_fill(d, _mix(top, bottom, .38), (.22, .4, .53, .57)[stroke], f'ridge{i}'))
        # Dry pigment streaks follow the shadowed flanks.
        shade = []
        for j in range(1, len(points)-1):
            x, y = points[j]
            if y > 488 or points[j-1][1] > y or rng.random() < .37:
                continue
            length = min(519-y, rng.randint(21, 88))
            shade.append(f'M{x} {round(y)}l{round(length*.8)} {round(length)}'
                         f'l{-round(length*.58)} {-round(length*.63)}Z')
        if shade:
            out.append(_path_fill(''.join(shade), dark, .11))
        for _ in range(3):
            d = _wash(rng, rng.randint(30, 1170), rng.randint(468, 519), rng.randint(198, 511),
                      rng.randint(8, 41), .24, 23)
            out.append(_path_fill(d, fog, mist*.24))
    out.append('</g>')
    return out


def _water(t, seed, sun_x, boat):
    _, glow, sun, _, dark, water, paper = t
    rng = random.Random(seed*19+4489)
    out = [f'<g id="lake"><rect x="0" y="529" width="1200" height="271" '
           f'style="fill:url(#lake-wash)" fill="{_mix(water, glow, .48)}"/>']
    for i in range(22):
        x, y = rng.choice([100, 1090]), rng.randint(537, 654)
        length = (750-y)*rng.uniform(1.1, 2.15)
        d = _wash(rng, x, y, length, rng.uniform(6, 29), .24, 23)
        out.append(_path_fill(d, dark if i % 3 else water, .078))
    for i in range(4):
        streams = []
        for _ in range(58):
            y = rng.randint(532, 768)
            spread = 28+(y-529)*.52
            x = rng.randrange(24, 1165) if i < 3 else round(sun_x+rng.uniform(-spread, spread))
            width = round(rng.uniform(8, 128)*(1 if i < 3 else .58))
            streams.append(f'M{x} {y}l{width} {rng.choice([-1,0,0,0,1])}')
        out.append(_stroke(''.join(streams), [dark, water, paper, glow][i],
                           [1.4, 2.2, 1.5, 2.7][i], [.23, .43, .54, .82][i]))
    if boat:
        x = 721 if sun_x < 600 else 505
        out.append(f'<g id="sailboat" transform="translate({x} 617)">')
        out.append(_path_fill('M-31 0Q-4 3 29 -2L20 6H-23Z', dark))
        out.append(_stroke('M-1 2V-69', dark, 1.8))
        out.append(_path_fill('M2 -64L3 -4L29 -7Q8 -36 2 -64', paper))
        out.append(_path_fill('M-4 -56L-4 -5L-25 -5Q-10 -29 -4 -56', sun))
        out.append(_stroke('M-26 10h52M-19 14h39M-9 20h20', dark, 2.4, .4))
        out.append(_stroke('M-12 18h30M-14 23h24M-7 29h15M0 36h6M-5 44h7', paper, 3, .45))
        out.append('</g>')
    out.append('</g>')
    return out


def _pine(rng, x, y, h):
    """Asymmetric branch tiers around a slightly leaning trunk."""
    lean = rng.uniform(-.07, .07)*h
    d = [f'M{x} {y}l{round(lean-h*.012)} {-h}l{round(-lean+h*.033)} {h}Z']
    levels = max(5, min(13, h//14))
    for i in range(levels):
        f = (i+.4)/levels
        by = y-h*(1-.77*f)
        bx = x+lean*(1-f)
        for direction in (-1, 1):
            reach = direction*h*(.034+.15*f)*rng.uniform(.7, 1.2)
            drop = h*rng.uniform(.085, .16)
            d.append(f'M{round(bx)} {round(by)}l{round(reach*.48)} {round(drop*.55)}'
                     f'l{round(reach*.54)} {round(drop*.28)}l{-round(reach*.5)} 0'
                     f'l{round(reach*.38)} {round(drop*.49)}L{round(bx)} {round(by+drop)}Z')
    return ''.join(d)


def _shore(t, seed, count):
    dark, water = t[4], t[5]
    rng = random.Random(seed*3+3933)
    out = ['<g id="banks">']
    for side, (edge, width, y) in enumerate([(1200, 342, 605), (0, 390, 725)]):
        color = _mix(dark, water, .2 if side == 0 else .02)
        sign = 1 if side else -1
        bank = [(edge+sign*x, y-52+52*(x/width)**.68+rng.uniform(-4, 4)) for x in range(0, width, 10)]
        out.append(_path_fill('M'+_coords(bank)+f'L{edge} {y+29}Z', color))
        reflection = []
        for j in range(19):
            x = edge+sign*rng.randrange(width-80)
            reflection.append(f'M{x} {y+rng.randint(0,32)}h{sign*rng.randrange(10,98)}')
        out.append(_stroke(''.join(reflection), color, 2.7, .62))
        n = count//2 if not side else count-count//2
        trees = []
        for i in range(n):
            j = rng.randint(4, len(bank)-3)
            x, base = bank[j]
            height = round((1-j/len(bank))**.6*rng.uniform(66, 168))
            if side and not i:
                x, base = 143, y-21
                height = 243
            trees.append(_pine(rng, x, round(base)+7, height))
        if trees:
            out.append(_path_fill(''.join(trees), color))
    out.append('</g>')
    return out


@tool('art.watercolor',
      'Paint a seeded landscape SVG with layered watercolor mountain washes, a reflecting lake and pines. '
      'Palettes alpine, apricot, fjord or indigo. Set layers 3–6, roughness and mist 0–1, sun_x 0.2–0.8, '
      'trees 0–26, birds 0–12 and an optional sailboat.',
      {'seed': 47, 'palette': 'alpine', 'layers': 5, 'trees': 20},
      {'seed': 47, 'layers': 5, 'trees': 20, 'width': 1200, 'height': 800})
def watercolor(seed: int, palette: str = 'alpine', layers: int = 5, roughness: float = .73, mist: float = .6,
               sun_x: float = .68, trees: int = 18, birds: int = 5, boat: bool = True) -> dict:
    require(palette in _SCENES and 3 <= layers <= 6 and 0 <= roughness <= 1 and 0 <= mist <= 1,
            'Choose a listed palette, 3–6 mountain layers and 0–1 mist and roughness')
    require(.2 <= sun_x <= .8 and 0 <= trees <= 26 and 0 <= birds <= 12, 'Check sun, bird and tree settings')
    t = _SCENES[palette]
    sky, glow, _, _, _, water, paper = t
    x = round(1200*sun_x)
    body = [_paper(1200, 800, paper, seed), '<defs>', _deckle(random.Random(seed)),
            _gradient('sky-wash', [sky, glow, paper]), _gradient('lake-wash', [_mix(glow, paper, .45), water]),
            '</defs><g clip-path="url(#edge)">', *_sky(t, seed, x, birds), *_ranges(t, seed, layers, roughness, mist),
            *_water(t, seed, x, boat), *_shore(t, seed, trees), '</g>',
            '<rect width="1200" height="800" style="fill:url(#grain)" fill="none"/>']
    return _document('watercolor', 'Mountain lake at twilight', '0 0 1200 800', (1200, 800), body,
                     seed=seed, palette=palette, layers=layers, trees=trees, width=1200, height=800)


# Flower centers and approximate radii for asymmetric portrait compositions.
_BOUQUETS = {
    1: [(427, 317, 189)],
    2: [(306, 306, 156), (598, 474, 135)],
    3: [(402, 247, 142), (228, 505, 119), (630, 416, 136)],
    4: [(350, 237, 137), (624, 338, 117), (196, 500, 126), (486, 587, 118)],
    5: [(356, 214, 124), (628, 306, 110), (193, 464, 111), (440, 507, 127), (653, 638, 85)],
}


def _leaf(rng, x, y, angle, length, color):
    arc = rng.randint(-23, 23)
    scale = _num(length/100)
    w = rng.randint(12, 24)
    edge = f'M0 0Q{-w*2} -44 {arc} -100Q{w*2} -48 0 0Z'
    half = f'M0 0Q{w*2} -48 {arc} -100Q{arc//3} -45 0 0Z'
    axis = f'M0 0Q{arc//3} -45 {arc} -100'
    veins = [axis]
    for j in range(5):
        at = .12+.126*j
        u = round(arc*(.66*at+.34*at**2))
        for sign in (-1, 1):
            width = round(sign*w*(.7-abs(at-.4)*.5))
            veins.append(f'M{u} {-round(100*at)}l{width+round(arc*.1)} -13')
    group = f'<g transform="translate({round(x)} {round(y)}) rotate({angle}) scale({scale})">'
    return (group + _path_fill(edge, color, .84) + _path_fill(half, '#122F37', .22)
            + _stroke(''.join(veins), '#FFF4C5', .79, .54) + '</g>')


def _sprig(rng, root, tip, foliage, bend, leaves):
    x, y = root
    u, v = tip
    cx, cy = (x+u)/2+bend, (y+v)/2
    d = f'M{x} {y}Q{round(cx)} {round(cy)} {u} {v}'
    ink = _mix(foliage, '#14293A', .35)
    out = [_stroke(d, ink, rng.uniform(3, 6), .9), _stroke(d, '#CFD27E', 1.4, .5)]
    for j in range(leaves):
        t = .15 + j*.68/leaves
        px = x*(1-t)**2 + 2*cx*t*(1-t) + u*t*t
        py = y*(1-t) + v*t
        side = -1 if j % 2 else 1
        direction = math.degrees(math.atan2((cx-x)*(1-t)+(u-cx)*t, (y-v)/2))
        angle = round(direction+side*rng.randint(28, 65))
        length = min(rng.randint(82, 170)*(1.05-.25*t), px-48, 832-px)
        color = _mix(foliage, rng.choice(['#132E35', '#BDCC69', '#668D89']), rng.uniform(.09, .66))
        out.append(_leaf(rng, px, py, angle, length, color))
    return out


def _petal(rng, shape, pigment, j):
    # Local units centered on the flower. A narrow root, a broad irregular
    # crown, softly pooled midtone and fine radial veins define each petal.
    w = {'poppy': 65, 'cosmos': 39, 'daisy': 22}[shape] + rng.randint(-4, 4)
    length = rng.randint(90, 111)
    tip = rng.randint(-7, 7)
    if shape == 'daisy':
        edge = (f'M0 0Q{-w} -55 {-w//2} -89Q{tip} {-length-17} {w//2} -89Q{w} -48 0 0Z')
    else:
        b = round(w*.77)
        edge = (f'M0 2C{-w//2} -19 {-w} -40 {-b} -84Q{-w*.63:.0f} {-length-8} {-w//3} {-length+3}'
                f'Q{tip} {-length-10} {w//4} {-length+2}Q{round(w*.68)} {-length-8} {b} -81'
                f'C{w} -45 {w//3} -8 0 2Z')
    wash = f'M0 0Q{-w} -52 {tip} {-length+8}Q{w//3} -54 0 0Z'
    lines = ''.join(f'M0 -8Q{round(w*k/6)} -33 {round(w*k/3)+tip} {-rng.randint(70,89)}'
                    for k in (-1, 0, 1))
    tone = _mix(pigment, '#FEE6AD', rng.uniform(.03, .46))
    return (_path_fill(edge, tone, .87, 'petal'+str(j % 3)) + _path_fill(wash, pigment, .21)
            + _stroke(lines, '#FFF9DC', .85, .33))


def _flower(rng, x, y, radius, shape, pigment, j):
    count = {'poppy': 6, 'cosmos': 8, 'daisy': 13}[shape]
    scale = radius/100
    tilt = rng.randint(-27, 27)
    transform = f'translate({x} {y}) rotate({tilt}) scale({_num(scale)} {_num(scale*rng.uniform(.78,1))})'
    out = [f'<g id="bloom-{j}" transform="{transform}">']
    for _ in range(2):
        out.append(_path_fill(_wash(rng, 0, 0, 96, 96, .13, 40), pigment, .08))
    # Alternate depth rather than layering the petals like a pinwheel.
    for k in sorted(range(count), key=lambda n: n % 2):
        angle = round(k*360/count + rng.uniform(-3.5, 3.5))
        out.append(f'<g transform="rotate({angle})">{_petal(rng, shape, pigment, k)}</g>')
    center = '#342331' if shape == 'poppy' else '#B55220'
    out.append(_path_fill(_wash(rng, 0, 0, 30, 30, .24, 33), center, .76))
    stamens, pollen = [], []
    for k in range(28):
        theta = k*math.tau/28
        r = rng.randint(24, 35)
        a, b = round(r*math.cos(theta)), round(r*math.sin(theta))
        stamens.append(f'M0 0L{a} {b}')
        pollen.append(f'M{a} {b}l1 1')
    out += [_stroke(''.join(stamens), center, 1.8, .88), _stroke(''.join(pollen), '#EFB444', 3.4, .96),
            _path_fill(_wash(rng, 0, 0, 18, 18, .14, 24), '#D58B32' if shape != 'poppy' else '#191E31'),
            _stroke(''.join(f'M{rng.randint(-11,11)} {rng.randint(-11,11)}h1' for _ in range(22)),
                    '#FFE2A0', 2, .7), '</g>']
    return out


def _petal_definitions(pigment):
    deep = _mix(pigment, '#4F1139', .52)
    light = _mix(pigment, '#FFF3C5', .58)
    mid = _mix(pigment, '#FFD9AB', .22)
    return '<defs>' + ''.join(_gradient('petal'+str(i), tones)
        for i, tones in enumerate(((light, pigment, deep), (mid, pigment, deep), (mid, light, pigment)))) + '</defs>'


@tool('art.botanical',
      'Create an original seed-controlled watercolor botanical print as editable SVG with poppy, cosmos or '
      'daisy flowers. Choose 1–5 blooms, stem bend from -1 to 1 and custom #RRGGBB pigment, foliage and paper.',
      {'seed': 123, 'flower': 'poppy', 'blooms': 4},
      {'seed': 123, 'blooms': 4, 'flower': 'poppy', 'width': 880, 'height': 1100})
def botanical(seed: int, flower: str = 'poppy', blooms: int = 4, bend: float = -.24, pigment: str = '#CB3C3A',
              foliage: str = '#326A55', paper: str = '#FBF3DF') -> dict:
    require(flower in ('poppy', 'cosmos', 'daisy') and 1 <= blooms <= 5 and -1 <= bend <= 1,
            'Choose poppy, cosmos or daisy, 1–5 blooms and bend -1 to 1')
    pigment, foliage, paper = [_hex(_rgb(c)) for c in (pigment, foliage, paper)]
    rng = random.Random(43*seed+11)
    out = [_paper(880, 1100, paper, seed), _petal_definitions(pigment), '<g id="wash">']
    for _ in range(8):
        x, y = rng.randint(320, 559), rng.randint(356, 660)
        color = rng.choice([pigment, foliage, '#EAB451'])
        out.append(_path_fill(_wash(rng, x, y, rng.randint(170, 290), rng.randint(205, 306), .22, 44), color, .032))
    for color in (pigment, foliage, '#D58B32'):
        specks = []
        for j in range(55):
            x, y = rng.randint(90, 790), rng.randint(179, 835)
            specks.append(f'M{x} {y}h{rng.randint(0,3)}')
        out.append(_stroke(''.join(specks), color, rng.uniform(1.8, 3.9), .49))
    out += ['</g>', '<g id="stems">']
    heads = [(x+rng.randint(-15, 15), y+rng.randint(-22, 22), r) for x, y, r in _BOUQUETS[blooms]]
    for j, (x, y, _) in enumerate(heads):
        root = rng.randint(389, 500), rng.randint(957, 1031)
        out.extend(_sprig(rng, root, (x, y), foliage, 124*bend+rng.randint(-110, 110), 7 if blooms < 3 else 5))
    for j, (u, v) in enumerate([(162, 672), (733, 236), (711, 762), (162, 326)]):
        x, y = u+rng.randint(-24, 24), v+rng.randint(-39, 39)
        root = rng.randint(383, 483), rng.randint(969, 1023)
        out.extend(_sprig(rng, root, (x, y), foliage, rng.randint(-122, 122)+bend*102, 4))
        angle = rng.choice([-1, 1])*rng.randrange(14, 36)
        out.append(f'<g transform="translate({x} {y}) rotate({angle})">')
        out.append(_path_fill('M0 2Q-30 -18 -11 -49Q0 -68 12 -49Q26 -19 0 2Z', pigment, .92, 'petal1'))
        out.append(_path_fill('M0 5Q-29 -7 -17 -47Q-8 -12 15 -38Q25 -2 0 5', foliage))
        out.append(_stroke('M0 1Q-7 -12 -10 -24', '#DFE594', 1.7, .64))
        out.append('</g>')
    out += ['</g>', '<g id="flowers">']
    for j, (x, y, radius) in enumerate(heads):
        out.extend(_flower(random.Random(seed*139+81*j), x, y, radius, flower, pigment, j))
    out += ['</g>', '<rect width="880" height="1100" style="fill:url(#grain)" fill="none"/>']
    return _document('botanical', flower.capitalize()+' study', '0 0 880 1100', (880, 1100), out,
                     seed=seed, flower=flower, blooms=blooms, width=880, height=1100)
