"""Perceptual color design and indexed image production, using D65 sRGB.

The CSS normalization and palette-reduction workflows were informed by the
inert bgrins/TinyColor and leeoniya/RgbQuant.js selections. These are separate
implementations with narrower inputs. The quantizer uses a weighted OKLab
variance partition and centroid refinement, not the JavaScript histogram
pruning algorithm. No upstream code is executed.
"""
import bisect
import colorsys
from collections import Counter
import math
import re

from lab_core import artifact, require, tool
from lab_files_color import _encode, _hex, _lab, _linear, _lum, _ratio, _rgb, vision
from lab_files_raster import _png
from lab_files_plot import _label, _rect, _svg

# Small, explicit subset of CSS named colors, including the 16 HTML colors.
_NAMES = dict(zip('black silver gray white maroon red purple fuchsia green lime olive yellow navy blue teal aqua'.split(),
                  '000000 C0C0C0 808080 FFFFFF 800000 FF0000 800080 FF00FF 008000 00FF00 808000 FFFF00 000080 0000FF 008080 00FFFF'.split()))
_NAMES.update(grey='808080', cyan='00FFFF', magenta='FF00FF', transparent='00000000', rebeccapurple='663399')
_TOKEN = re.compile(r'([+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+))(%|deg|grad|rad|turn)?')


def _component(token, limit=1, percent=False):
    match = _TOKEN.fullmatch(token)
    require(match and match[2] in (('%',) if percent else ('%', None)), 'Use decimal numbers or percentages')
    n = float(match[1]) / (100 if match[2] else limit)
    require(0 <= n <= 1, 'CSS channel or alpha is out of range')
    return n


def _angle(token):
    match = _TOKEN.fullmatch(token)
    require(match and match[2] != '%', 'Supply a hue angle')
    turns = float(match[1]) / {None: 360, 'deg': 360, 'grad': 400, 'rad': math.tau, 'turn': 1}[match[2]]
    require(abs(turns) <= 10**6, 'Hue magnitude is too large')
    return turns % 1


def _css(value):
    require(1 <= len(value) <= 120 and value.isascii(), 'Use an ASCII CSS color up to 120 characters')
    s = value.strip().lower()
    if s in _NAMES:
        s = '#' + _NAMES[s]
    if re.fullmatch('#[a-fA-F0-9]{3,8}', s):
        digits = s[1:].upper()
        require(len(digits) in (3, 4, 6, 8), 'Use 3, 4, 6 or 8 hex digits')
        if len(digits) < 6:
            digits = ''.join(c*2 for c in digits)
        return '#' + digits[:6], int(digits[6:] or 'FF', 16) / 255

    match = re.fullmatch(r'(rgba?|hsla?|hwb)\(([^()]*)\)', s)
    require(match, 'Use a hex color, basic keyword, rgb(), hsl() or hwb()')
    kind, body = match.groups()
    if ',' in body:
        parts = [v.strip() for v in body.split(',')]
        require(kind != 'hwb' and len(parts) in (3, 4) and '/' not in body, 'Invalid legacy color syntax')
        if kind.startswith('rgb'):
            require(len({p.endswith('%') for p in parts[:3]}) == 1, 'Use consistent legacy RGB units')
        channels, alpha = parts[:3], parts[3:]
    else:
        channels, *alpha = [v.strip() for v in body.split('/')]
        channels = channels.split()
        require(len(channels) == 3 and len(alpha) <= 1, 'Use three channels with optional / alpha')
    opacity = _component(alpha[0]) if alpha else 1.0
    if kind.startswith('rgb'):
        rgb = [_component(c, 255) for c in channels]
    else:
        hue = _angle(channels[0])
        x, y = [_component(v, percent=True) for v in channels[1:]]
        if kind == 'hwb':
            rgb = ([x/(x+y)]*3 if x+y >= 1 else
                   [x + c*(1-x-y) for c in colorsys.hsv_to_rgb(hue, 1, 1)])
        else:
            rgb = colorsys.hls_to_rgb(hue, y, x)
    return _hex(math.floor(c*255 + .5 + 1e-12) for c in rgb), opacity


@tool('palette.parse_css',
      'Normalize CSS hex, basic HTML keywords, rgb, hsl and hwb colors into sRGB hex, separate opacity and '
      'RGBA hex8. Accept decimal angles with deg/grad/rad/turn. Reject out-of-range channels and CSS expressions.',
      {'colors': ['#8af4', 'rgb(100% 0% 0% / 50%)', 'hsl(.5turn,100%,50%)', 'transparent']},
      {'hex8': ['#88AAFF44', '#FF000080', '#00FFFFFF', '#00000000']})
def parse_css(colors: list[str]) -> dict:
    require(colors, 'Provide CSS colors')
    pairs = [_css(c) for c in colors]
    return {'colors': [c for c, _ in pairs], 'alpha': [a for _, a in pairs],
            'hex8': [c + f'{math.floor(a*255+.5):02X}' for c, a in pairs]}


def _oklab(rgb):
    """Björn Ottosson's linear-sRGB to OKLab transform (2021 matrices)."""
    r, g, b = rgb
    l = (.4122214708*r + .5363325363*g + .0514459929*b)**(1/3)
    m = (.2119034982*r + .6806995451*g + .1073969566*b)**(1/3)
    s = (.0883024619*r + .2817188376*g + .6299787005*b)**(1/3)
    return (.2104542553*l + .7936177850*m - .0040720468*s,
            1.9779984951*l - 2.4285922050*m + .4505937099*s,
            .0259040371*l + .7827717662*m - .8086757660*s)


def _from_oklab(lab):
    light, a, b = lab
    l = (light + .3963377774*a + .2158037573*b)**3
    m = (light - .1055613458*a - .0638541728*b)**3
    s = (light - .0894841775*a - 1.2914855480*b)**3
    return (4.0767416621*l - 3.3077115913*m + .2309699292*s,
            -1.2684380046*l + 2.6097574011*m - .3413193965*s,
            -.0041960863*l - .7034186147*m + 1.7076147010*s)


def _linear_rgb(color):
    return tuple(map(_linear, _rgb(color)))


def _polar(lab):
    light, a, b = lab
    chroma = math.hypot(a, b)
    if chroma < 1e-7:
        return light, 0.0, 0.0
    return light, chroma, math.degrees(math.atan2(b, a)) % 360


def _cartesian(light, chroma, hue):
    radians = math.radians(hue % 360)
    return light, chroma*math.cos(radians), chroma*math.sin(radians)


def _map_gamut(lab):
    """Reduce chroma along a constant hue/lightness ray into the sRGB cube.
    Allow matrix roundoff near a cube face. This is a radial fit, not CSS
    local-MINDE or ICC color management.
    """
    def fits(rgb):
        return min(rgb) >= -2e-7 and max(rgb) <= 1+2e-7

    rgb = _from_oklab(lab)
    if fits(rgb):
        return _hex(map(_encode, rgb)), False
    low, high = 0.0, 1.0
    light, a, b = lab
    for _ in range(26):
        mid = (low + high)/2
        if fits(_from_oklab((light, mid*a, mid*b))):
            low = mid
        else:
            high = mid
    return _hex(map(_encode, _from_oklab((light, low*a, low*b)))), True


@tool('palette.oklch',
      'Convert #RRGGBB or [lightness 0–1, chroma 0–1, hue degrees] to sRGB, OKLab and OKLCH. '
      'Report indices where chroma was reduced to fit sRGB. Coordinates describe the final 8-bit swatches.',
      {'colors': ['#FF0000', [.5, 0, 0], [1, .5, 120]]},
      {'colors': ['#FF0000', '#636363', '#FFFFFF'], 'mapped': [2]})
def oklch(colors: list) -> dict:
    require(1 <= len(colors) <= 256, 'Provide 1–256 colors')
    output, mapped, labs = [], [], []
    for i, color in enumerate(colors):
        if type(color) is list:
            require(len(color) == 3 and all(type(v) in (float, int) for v in color)
                    and 0 <= color[0] <= 1 and 0 <= color[1] <= 1, 'Expected an OKLCH triple')
            color, changed = _map_gamut(_cartesian(*color))
            if changed:
                mapped.append(i)
        lab = _oklab(_linear_rgb(color))
        output.append(color.upper())
        labs.append(list(lab))
    return {'colors': output, 'oklab': labs, 'oklch': [list(_polar(x)) for x in labs], 'mapped': mapped}


def _hue_span(h1, h2, path):
    delta = h2 - h1
    if path == 'increasing':
        return delta % 360
    if path == 'decreasing':
        return -((-delta) % 360)
    if path == 'longer':
        return delta-360 if 0 < delta < 180 else delta+360 if -180 < delta <= 0 else delta
    return delta-360 if delta > 180 else delta+360 if delta < -180 else delta


def _interpolate(a, b, t, space, hue):
    if space == 'oklab':
        return tuple(x + t*(y-x) for x, y in zip(a, b))
    l1, c1, h1 = _polar(a)
    l2, c2, h2 = _polar(b)
    # Neutral endpoints have no meaningful hue.
    if not c1 or not c2:
        h1 = h2 = h2 if not c1 else h1
        hue = 'shorter'
    return _cartesian(l1+t*(l2-l1), c1+t*(c2-c1), h1+t*_hue_span(h1, h2, hue))


@tool('palette.perceptual_ramp',
      'Sample multi-stop OKLab or OKLCH gradients with optional increasing stop positions from 0 to 1. '
      'OKLCH hue paths are shorter, longer, increasing or decreasing. Reduce chroma to fit sRGB.',
      {'stops': ['#000000', '#FFFFFF'], 'steps': 3},
      {'colors': ['#000000', '#636363', '#FFFFFF'], 'mapped': []})
def perceptual_ramp(stops: list[str], steps: int, space: str = 'oklab', hue: str = 'shorter',
                    positions: list[float] = []) -> dict:
    require(2 <= len(stops) <= steps <= 256, 'Use 2–256 stops and at least as many steps')
    require(space in ('oklab', 'oklch') and hue in ('shorter', 'longer', 'increasing', 'decreasing')
            and (space == 'oklch' or hue == 'shorter'), 'Choose OKLab or OKLCH with a hue path')
    pos = positions or [i/(len(stops)-1) for i in range(len(stops))]
    require(len(pos) == len(stops) and pos[0] == 0 and pos[-1] == 1 and
            all(a < b for a, b in zip(pos, pos[1:])), 'Use one increasing 0–1 position per stop')
    labs = [_oklab(_linear_rgb(c)) for c in stops]
    colors, mapped = [], []
    for i in range(steps):
        p = i/(steps-1)
        j = min(bisect.bisect_right(pos, p)-1, len(stops)-2)
        t = (p-pos[j])/(pos[j+1]-pos[j])
        if t in (0, 1):
            colors.append(stops[j+int(t)].upper())
        else:
            color, changed = _map_gamut(_interpolate(labs[j], labs[j+1], t, space, hue))
            colors.append(color)
            if changed:
                mapped.append(i)
    points = [_oklab(_linear_rgb(c)) for c in colors]
    return {'colors': colors, 'mapped': mapped, 'adjacentDeltaEOK': [math.dist(a, b) for a, b in zip(points, points[1:])]}


def _de2000(first, second):
    """CIEDE2000 with unit parametric factors, angles in degrees. The wrap
    at 180° follows Sharma, Wu and Dalal (2005), including zero chroma.
    """
    l1, a1, b1 = first
    l2, a2, b2 = second

    def chroma_factor(c):
        return math.sqrt(c**7/(c**7 + 25**7))

    def cos(degrees):
        return math.cos(math.radians(degrees))

    g = (1-chroma_factor((math.hypot(a1, b1)+math.hypot(a2, b2))/2))/2
    a1, a2 = a1*(1+g), a2*(1+g)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1 = math.degrees(math.atan2(b1, a1)) % 360 if c1 else 0
    h2 = math.degrees(math.atan2(b2, a2)) % 360 if c2 else 0
    delta = h2-h1
    if not c1 or not c2:
        delta, h = 0, h1+h2
    elif abs(delta) <= 180+1e-12:
        h = (h1+h2)/2
    else:
        delta -= math.copysign(360, delta)
        h = (h1+h2 + (360 if h1+h2 < 360 else -360))/2
    c = (c1+c2)/2
    t = 1-.17*cos(h-30)+.24*cos(2*h)+.32*cos(3*h+6)-.20*cos(4*h-63)
    rot = -2*chroma_factor(c)*math.sin(math.radians(60*math.exp(-((h-275)/25)**2)))
    ll = ((l1+l2)/2-50)**2
    dl = (l2-l1)/(1+.015*ll/math.sqrt(20+ll))
    dc = (c2-c1)/(1+.045*c)
    dh = 2*math.sqrt(c1*c2)*math.sin(math.radians(delta)/2)/(1+.015*c*t)
    return math.sqrt(dl*dl + dc*dc + dh*dh + rot*dc*dh)


@tool('palette.delta_e_2000',
      'Compare two measured CIELAB [L*,a*,b*] samples under the same illuminant using CIEDE2000, '
      'with unit weighting factors and a user-specified tolerance.',
      {'reference': [50, 2.6772, -79.7751], 'sample': [50, 0, -82.7485], 'tolerance': 2},
      {'deltaE': 2.0424596801565764, 'withinTolerance': False})
def delta_e_2000(reference: list[float], sample: list[float], tolerance: float = 1) -> dict:
    # The rounded D65 matrix in palette.describe yields 100.00000387 for white.
    require(all(len(c) == 3 and 0 <= c[0] <= 100.00001 and max(map(abs, c[1:])) <= 500
                for c in (reference, sample)) and 0 <= tolerance <= 500,
            'Use L* 0–100, signed a* and b* within ±500 and tolerance 0–500')
    difference = _de2000(reference, sample)
    return {'deltaE': difference, 'withinTolerance': difference <= tolerance}


def _assignment(cost):
    """Rectangular Hungarian shortest augmenting paths. Column 0 is the
    temporary root. Each real column capacity is one. Stable index ties.
    """
    n, m = len(cost), len(cost[0])
    u, v = [0.]*(n+1), [0.]*(m+1)
    owner = [0]*(m+1)
    for row in range(1, n+1):
        owner[0] = row
        slack, parent = [math.inf]*(m+1), [0]*(m+1)
        used = [False]*(m+1)
        col = 0
        while owner[col]:
            used[col] = True
            i = owner[col]
            best, next_col = math.inf, None
            for j in range(1, m+1):
                if not used[j]:
                    dist = cost[i-1][j-1]-u[i]-v[j]
                    if dist < slack[j]:
                        slack[j], parent[j] = dist, col
                    if slack[j] < best:
                        best, next_col = slack[j], j
            for j in range(m+1):
                if used[j]:
                    u[owner[j]] += best
                    v[j] -= best
                else:
                    slack[j] -= best
            col = next_col
        while col:
            previous = parent[col]
            owner[col] = owner[previous]
            col = previous
    result = [None]*n
    for j, row in enumerate(owner[1:]):
        if row:
            result[row-1] = j
    return result


@tool('palette.match',
      'Assign each source swatch a unique target color, minimizing total CIEDE2000 difference in D65 Lab '
      'across the entire palette. Provide 1–48 sources and at least as many distinct targets (up to 128).',
      {'colors': ['#FF0000', '#000000'], 'targets': ['#000000', '#FFFFFF', '#FF0000']},
      {'indices': [2, 0], 'totalDeltaE': 0})
def match(colors: list[str], targets: list[str]) -> dict:
    require(1 <= len(colors) <= 48 and len(colors) <= len(targets) <= 128,
            'Supply 1–48 sources and enough target swatches')
    target_lab = [_lab(_rgb(c)) for c in targets]
    require(len({c.upper() for c in targets}) == len(targets), 'Target swatches must be distinct')
    cost = [[_de2000(source, t) for t in target_lab] for source in (_lab(_rgb(c)) for c in colors)]
    picks = _assignment(cost)
    errors = [row[j] for row, j in zip(cost, picks)]
    return {'indices': picks, 'colors': [targets[j].upper() for j in picks], 'deltaE': errors,
            'totalDeltaE': sum(errors), 'maxDeltaE': max(errors)}


_MODES = ('original', 'protanopia', 'deuteranopia', 'tritanopia')


@tool('palette.audit',
      'Proof 2–24 swatches in SVG, flag low WCAG contrast against a background and close CIEDE2000 pairs '
      'under normal and simulated color vision. Separation is a design threshold, not a compliance test.',
      {'colors': ['#000000', '#FFFFFF', '#000000']},
      {'lowContrast': [1], 'closest': [0, 2], 'minDeltaE': 0, 'passes': False})
def audit(colors: list[str], background: str = '#FFFFFF', min_contrast: float = 4.5,
          min_delta_e: float = 10) -> dict:
    require(2 <= len(colors) <= 24 and 1 <= min_contrast <= 21 and 0 <= min_delta_e <= 100,
            'Use 2–24 colors, a contrast target 1–21 and a delta E threshold 0–100')
    lum = _lum(_rgb(background))
    ratios = [_ratio(_lum(_rgb(c)), lum) for c in colors]
    low = [i for i, ratio in enumerate(ratios) if ratio < min_contrast]
    views = [[c.upper() for c in colors]] + [vision(colors, mode)['colors'] for mode in _MODES[1:]]
    labs = [[_lab(_rgb(c)) for c in row] for row in views]
    pairs = []
    for i in range(len(colors)):
        for j in range(i+1, len(colors)):
            distance, mode = min((_de2000(row[i], row[j]), k) for k, row in enumerate(labs))
            pairs.append((distance, i, j, mode))
    pairs.sort()
    distance, a, b, mode = pairs[0]
    collisions = [[i, j, _MODES[k], d] for d, i, j, k in pairs if d < min_delta_e]
    # Each row shows a swatch under all four views. The right column uses
    # the unrounded normal contrast for its pass/fail decision.
    items = [_label(33, 109, 'sRGB', weight=700), _label(849, 109, 'Contrast', anchor='end', weight=700)]
    for j, label in enumerate(_MODES):
        items.append(_label(164 + j*142, 109, label.capitalize(), weight=700))
    for i, c in enumerate(views[0]):
        y = 122 + 41*i
        items.append(_label(33, y+19, f'{i+1:02}   {c}', weight=700))
        for j, view in enumerate(views):
            x = 164 + j*142
            items.append(_rect(x, y, 133, 29, '#A7AFB5', 2))
            items.append(_rect(x+1, y+1, 131, 27, view[i], 2))
        message = ('Low  ' if i in low else 'Pass  ') + f'{ratios[i]:.2f}×'
        items.append(_label(849, y+19, message, 13, '#A3362F' if i in low else '#106B5C', 'end', 700))
    footer = 142 + 41*len(colors)
    items.append(_label(33, footer, f'Closest pair  {a+1:02} and {b+1:02}   ·   ΔE₀₀ {distance:.2f}   ·   {_MODES[mode]}',
                        15, weight=700))
    items.append(_label(33, footer+26, f'{len(collisions)} pairs below ΔE₀₀ {min_delta_e:g}. '
                        'Color vision previews are approximate.', 13, '#53677C'))
    return _svg('swatch-proof', 'Swatch proof',
                f'Contrast against {background.upper()} at {min_contrast:g}× or higher. '
                'Use symbols or labels where colors are difficult to distinguish.',
                items, footer+52, contrast=ratios, lowContrast=low, minDeltaE=distance, closest=[a, b],
                closestMode=_MODES[mode], collisions=collisions, passes=not (low or collisions))


def _image(colors):
    require(colors and colors[0] and all(len(row) == len(colors[0]) for row in colors)
            and len(colors)*len(colors[0]) <= 4096, 'Use a rectangular image with 1–4096 pixels')
    for row in colors:
        for value in row:
            _rgb(value)
    return [[c.upper() for c in row] for row in colors]


def _split(points, weights, indices):
    """Scan axis-aligned splits for the largest reduction in weighted squared
    OKLab error. Only cut between distinct coordinates.
    """
    if len(indices) == 1:
        return 0, [], []
    total = sum(weights[i] for i in indices)
    moment = [sum(points[i][k]*weights[i] for i in indices) for k in range(3)]
    best, cut, order = -1, None, None
    for axis in range(3):
        ranked = sorted(indices, key=lambda i: points[i][axis])
        partial = [0., 0., 0.]
        size = 0
        for j, i in enumerate(ranked[:-1], 1):
            size += weights[i]
            for k in range(3):
                partial[k] += weights[i]*points[i][k]
            if points[i][axis] == points[ranked[j]][axis]:
                continue
            # Equivalent to n_left*n_right/n * squared distance of the means.
            gain = sum((total*x-size*y)**2 for x, y in zip(partial, moment)) / (total*size*(total-size))
            if gain > best:
                best, cut, order = gain, j, ranked
    return best, order[:cut], order[cut:]


def _representatives(colors, points, weights, groups):
    means = []
    for group in groups:
        total = sum(weights[i] for i in group)
        mean = tuple(sum(weights[i]*points[i][k] for i in group)/total for k in range(3))
        means.append(mean)
    palette = [_map_gamut(mean)[0] for mean in means]
    # Distinct centroids can land on the same 8-bit value. An observed
    # representative per disjoint group then guarantees unique entries.
    if len(set(palette)) < len(groups):
        palette = []
        for group, mean in zip(groups, means):
            palette.append(colors[min(group, key=lambda i: math.dist(mean, points[i]))])
    return palette


def _nearest(point, candidates):
    i = min(range(len(candidates)), key=lambda j: math.dist(point, candidates[j]))
    return i, math.dist(point, candidates[i])


def _extract(hist, count):
    colors = sorted(hist)
    if len(colors) <= count:
        return sorted(colors, key=lambda c: -hist[c])
    weights = [hist[c] for c in colors]
    points = [_oklab(_linear_rgb(c)) for c in colors]
    initial = list(range(len(colors)))
    partitions = [(initial, _split(points, weights, initial))]
    while len(partitions) < count:
        index = max(range(len(partitions)), key=lambda i: partitions[i][1][0])
        _, (_, left, right) = partitions.pop(index)
        for group in (left, right):
            partitions.append((group, _split(points, weights, group)))
    groups = [group for group, _ in partitions]

    # Refine against actual 8-bit output values. Retain the lowest error
    # solution because boundary mapping and rounding can cause oscillation.
    best, best_loss = None, math.inf
    for _ in range(10):
        palette = _representatives(colors, points, weights, groups)
        if palette == best:
            break
        centers = [_oklab(_linear_rgb(c)) for c in palette]
        nearest = [_nearest(x, centers) for x in points]
        loss = sum(w*d*d for w, (_, d) in zip(weights, nearest))
        if loss >= best_loss:
            break
        best, best_loss = palette, loss
        groups = [[] for _ in palette]
        for i, (j, _) in enumerate(nearest):
            groups[j].append(i)
        if not all(groups):
            break
    usage = Counter()
    centers = [_oklab(_linear_rgb(c)) for c in best]
    for point, weight in zip(points, weights):
        usage[best[_nearest(point, centers)[0]]] += weight
    return sorted(usage, key=lambda c: (-usage[c], c))


_KERNELS = {
    'none': (),
    'floyd-steinberg': ((1, 0, 7/16), (-1, 1, 3/16), (0, 1, 5/16), (1, 1, 1/16)),
    'atkinson': ((1, 0, 1/8), (2, 0, 1/8), (-1, 1, 1/8), (0, 1, 1/8), (1, 1, 1/8), (0, 2, 1/8)),
    'sierra-lite': ((1, 0, .5), (-1, 1, .25), (0, 1, .25)),
}


def _indexed(image, palette, dither, serpentine):
    require(dither in _KERNELS, 'Use none, floyd-steinberg, atkinson or sierra-lite')
    w, h = len(image[0]), len(image)
    colors = sorted({c for row in image for c in row})
    source = {c: _linear_rgb(c) for c in colors}
    actual = {c: _oklab(rgb) for c, rgb in source.items()}
    output = [_linear_rgb(c) for c in palette]
    centers = [_oklab(rgb) for rgb in output]
    kernel = _KERNELS[dither]
    pixels = [[0]*w for _ in image]
    counts = [0]*len(palette)
    distance = []
    if not kernel:
        nearest = {c: _nearest(point, centers) for c, point in actual.items()}
    else:
        # Keep signed residuals in linear light for approximate local energy
        # conservation. Mirror the kernel on alternate rows for serpentine scan.
        buffer = [[list(source[c]) for c in row] for row in image]
    for y in range(h):
        direction = -1 if serpentine and y % 2 and kernel else 1
        for x in (range(w) if direction > 0 else reversed(range(w))):
            c = image[y][x]
            if not kernel:
                index, error = nearest[c]
            else:
                rgb = buffer[y][x]
                point = _oklab(tuple(max(0., min(1., v)) for v in rgb))
                index, _ = _nearest(point, centers)
                error = math.dist(actual[c], centers[index])
                residual = [max(-1., min(1., a-b)) for a, b in zip(rgb, output[index])]
                for dx, dy, weight in kernel:
                    u, v = x+direction*dx, y+dy
                    if 0 <= u < w and v < h:
                        for k in range(3):
                            buffer[v][u][k] += residual[k]*weight
            pixels[y][x] = index
            counts[index] += 1
            distance.append(error)
    return artifact('indexed.png', 'image/png', _png(pixels, palette, 1, -1),
                    width=w, height=h, sourceColors=len(source), palette=palette, pixels=pixels, counts=counts,
                    dither=dither, meanDeltaEOK=math.fsum(distance)/(w*h), maxDeltaEOK=max(distance))


@tool('raster.quantize',
      'Reduce a rectangular matrix of #RRGGBB pixels to at most 1–64 colors by weighted OKLab variance '
      'splitting and refinement. Return indexed PNG, palette, indices, counts and per-pixel error statistics. '
      'Optional serpentine dithering with floyd-steinberg, atkinson or sierra-lite.',
      {'colors': [['#000000', '#000000', '#FFFFFF'], ['#000000', '#000000', '#FEFEFE']], 'count': 2},
      {'sourceColors': 3, 'counts': [4, 2], 'pixels': [[0, 0, 1], [0, 0, 1]]})
def quantize(colors: list[list[str]], count: int, dither: str = 'none', serpentine: bool = True) -> dict:
    require(1 <= count <= 64, 'Use 1–64 output colors')
    image = _image(colors)
    hist = Counter(c for row in image for c in row)
    return _indexed(image, _extract(hist, count), dither, serpentine)


@tool('raster.remap',
      'Recolor a matrix of #RRGGBB pixels to a fixed 1–256 color palette using OKLab matching. Preserve '
      'palette indices in the output PNG. Dither modes are none, floyd-steinberg, atkinson and sierra-lite.',
      {'colors': [['#040404', '#FEFEFE'], ['#FF0000', '#FFFFFF']],
       'palette': ['#FFFFFF', '#000000', '#FF0000'], 'dither': 'sierra-lite'},
      {'counts': [2, 1, 1], 'pixels': [[1, 0], [2, 0]]})
def remap(colors: list[list[str]], palette: list[str], dither: str = 'none', serpentine: bool = True) -> dict:
    require(1 <= len(palette) <= 256 and len(set(c.upper() for c in palette)) == len(palette),
            'Supply 1–256 distinct sRGB colors')
    return _indexed(_image(colors), [c.upper() for c in palette], dither, serpentine)
