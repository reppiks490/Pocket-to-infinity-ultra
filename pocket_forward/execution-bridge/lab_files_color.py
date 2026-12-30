"""Small digital color workflows. RGB inputs are 8-bit sRGB, D65."""
import colorsys
import math
import re
import struct
from lab_core import artifact, require, tool


def _rgb(color):
    require(type(color) is str and re.fullmatch('#[0-9a-fA-F]{6}', color), 'Use #RRGGBB hex colors')
    return tuple(bytes.fromhex(color[1:]))


def _hex(rgb):
    return '#' + bytes(min(255, max(0, round(c))) for c in rgb).hex().upper()


def _linear(c):
    v = c/255
    return v / 12.92 if v <= .04045 else ((v+.055)/1.055)**2.4


def _encode(c):
    return 255 * (12.92*c if c <= .0031308 else 1.055*c**(1/2.4)-.055)


def _lum(rgb):
    return sum(c*k for c, k in zip(map(_linear, rgb), [.2126, .7152, .0722]))


def _lab(rgb):
    r, g, b = map(_linear, rgb)
    def f(x):
        return x**(1/3) if x > (6/29)**3 else x*(29/6)**2/3 + 4/29
    x = f((r*.4124564 + g*.3575761 + b*.1804375)/.95047)
    y = f(r*.2126729 + g*.7151522 + b*.0721750)
    z = f((r*.0193339 + g*.1191920 + b*.9503041)/1.08883)
    return [116*y-16, 500*(x-y), 200*(y-z)]


def _ratio(a, b):
    return (max(a, b)+.05)/(min(a, b)+.05)


_PAIR = {'foreground': '#000000', 'background': '#FFFFFF'}
_COLORS = ['#194866', '#23A687', '#F5B946']


@tool('palette.describe', 'Decode hex sRGB into integer RGB, HSL, HSV, relative luminance and D65 CIELAB coordinates.',
      {'color': '#FF0000'}, {'rgb': [255, 0, 0], 'hsl': [0, 100, 50], 'luminance': .2126})
def describe(color: str) -> dict:
    rgb = _rgb(color)
    h, l, s = colorsys.rgb_to_hls(*(v/255 for v in rgb))
    _, sat, v = colorsys.rgb_to_hsv(*(v/255 for v in rgb))
    return {'rgb': list(rgb), 'hsl': [h*360, s*100, l*100], 'hsv': [h*360, sat*100, v*100],
            'luminance': _lum(rgb), 'labD65': _lab(rgb)}


@tool('palette.contrast', 'Evaluate WCAG 2 text contrast for normal and large type at AA and AAA.',
      _PAIR, {'ratio': 21, 'normalAAA': True})
def contrast(foreground: str, background: str) -> dict:
    ratio = _ratio(_lum(_rgb(foreground)), _lum(_rgb(background)))
    return {'ratio': ratio, 'normalAA': ratio >= 4.5, 'normalAAA': ratio >= 7,
            'largeAA': ratio >= 3, 'largeAAA': ratio >= 4.5}


@tool('palette.text_color', 'Select the highest-contrast text color for each background from a supplied palette.',
      {'backgrounds': ['#111111', '#FFEEDD'], 'choices': ['#FFFFFF', '#000000']},
      {'selections': ['#FFFFFF', '#000000']})
def text_color(backgrounds: list[str], choices: list[str]) -> dict:
    require(backgrounds and choices, 'Supply backgrounds and candidate colors')
    candidates = [(_lum(_rgb(c)), c) for c in choices]
    pairs = [max((_ratio(_lum(_rgb(bg)), v), c) for v, c in candidates) for bg in backgrounds]
    return {'selections': [c for _, c in pairs], 'ratios': [r for r, _ in pairs], 'worst': min(pairs)[0]}


@tool('palette.accessible_tint', 'Find the smallest 8-bit sRGB blend toward black or white meeting a target contrast ratio.',
      {**_PAIR, 'foreground': '#FFFFFF', 'target': 21}, {'color': '#000000', 'ratio': 21})
def accessible_tint(foreground: str, background: str, target: float = 4.5) -> dict:
    require(1 <= target <= 21, 'Use ratio 1–21')
    rgb, lum = _rgb(foreground), _lum(_rgb(background))
    for step in range(256):
        for end in (0, 255):
            value = _hex(c + (end-c)*step/255 for c in rgb)
            ratio = _ratio(_lum(_rgb(value)), lum)
            if ratio >= target:
                return {'color': value, 'ratio': ratio, 'amount': step/255, 'toward': _hex([end]*3)}
    require(False, 'Target contrast cannot be reached on this background')


@tool('palette.gradient', 'Interpolate a multi-stop linear-light sRGB gradient and sample equidistant hex colors.',
      {'stops': ['#000000', '#FFFFFF'], 'steps': 3}, {'colors': ['#000000', '#BCBCBC', '#FFFFFF']})
def gradient(stops: list[str], steps: int) -> dict:
    require(2 <= len(stops) <= steps <= 256, 'Use 2–256 steps with at least one per stop')
    colors = [list(map(_linear, _rgb(s))) for s in stops]
    samples = []
    for i in range(steps):
        p = i*(len(colors)-1)/(steps-1)
        j = min(int(p), len(colors)-2)
        samples.append(_hex(_encode(a + (b-a)*(p-j)) for a, b in zip(colors[j], colors[j+1])))
    return {'colors': samples, 'steps': steps}


@tool('palette.harmony', 'Generate complementary, analogous, split, triadic or square harmonies by HSL hue rotation.',
      {'color': '#FF0000', 'scheme': 'triadic'}, {'colors': ['#FF0000', '#00FF00', '#0000FF']})
def harmony(color: str, scheme: str) -> dict:
    schemes = {'complementary': [0, 180], 'analogous': [-30, 0, 30], 'split': [0, 150, 210],
               'triadic': [0, 120, 240], 'square': [0, 90, 180, 270]}
    require(scheme in schemes, 'Choose complementary, analogous, split, triadic or square')
    h, l, s = colorsys.rgb_to_hls(*(v/255 for v in _rgb(color)))
    values = [_hex(c*255 for c in colorsys.hls_to_rgb((h+d/360)%1, l, s)) for d in schemes[scheme]]
    return {'colors': values, 'offsets': schemes[scheme], 'distinct': len(set(values))}


@tool('palette.nearest', 'Match an sRGB sample to the closest supplied swatches using CIE76 Delta E in D65 Lab.',
      {'color': '#194866', 'swatches': _COLORS}, {'closest': '#194866', 'deltaE': 0})
def nearest(color: str, swatches: list[str]) -> dict:
    require(swatches, 'Provide swatches')
    target = _lab(_rgb(color))
    order = sorted((math.dist(target, _lab(_rgb(s))), i) for i, s in enumerate(swatches))
    return {'closest': swatches[order[0][1]], 'deltaE': order[0][0], 'indices': [i for _, i in order]}


@tool('palette.distinct', 'Pick a perceptually spaced subset by farthest-first CIELAB sampling starting at the first color.',
      {'colors': ['#000000', '#111111', '#FFFFFF'], 'count': 2}, {'colors': ['#000000', '#FFFFFF']})
def distinct(colors: list[str], count: int) -> dict:
    values = list(dict.fromkeys(c.upper() for c in colors))
    labs = [_lab(_rgb(c)) for c in values]
    require(1 <= count <= min(64, len(values)), 'Choose up to 64 distinct colors')
    chosen, distances = [0], [float('inf')]*len(values)
    for _ in range(count-1):
        distances = [min(d, math.dist(labs[chosen[-1]], x)) for d, x in zip(distances, labs)]
        chosen.append(distances.index(max(distances)))
    return {'colors': [values[i] for i in chosen], 'available': len(values)}


@tool('palette.composite', 'Flatten translucent foreground over opaque background using linear-light source-over compositing.',
      {**_PAIR, 'opacity': .5}, {'color': '#BCBCBC'})
def composite(foreground: str, background: str, opacity: float) -> dict:
    require(0 <= opacity <= 1, 'Use opacity from zero to one')
    pairs = zip(_rgb(foreground), _rgb(background))
    rgb = _hex(_encode(_linear(a)*opacity + _linear(b)*(1-opacity)) for a, b in pairs)
    return {'color': rgb, 'luminance': _lum(_rgb(rgb))}


@tool('palette.blend', 'Apply multiply, screen, difference, overlay or darken blend modes in encoded sRGB.',
      {'base': '#FF0000', 'layer': '#00FF00', 'mode': 'screen'}, {'color': '#FFFF00'})
def blend(base: str, layer: str, mode: str) -> dict:
    modes = {'multiply': lambda a,b: a*b, 'screen': lambda a,b: a+b-a*b,
             'difference': lambda a,b: abs(a-b), 'darken': min,
             'overlay': lambda a,b: 2*a*b if a < .5 else 1-2*(1-a)*(1-b)}
    require(mode in modes, 'Unknown blend mode')
    return {'color': _hex(255*modes[mode](a/255, b/255) for a, b in zip(_rgb(base), _rgb(layer)))}


@tool('palette.vision', 'Preview a palette with approximate Machado full-severity color vision deficiency matrices.',
      {'colors': ['#000000', '#FFFFFF'], 'mode': 'deuteranopia'}, {'colors': ['#000000', '#FFFFFF']})
def vision(colors: list[str], mode: str) -> dict:
    matrices = {
        'protanopia': [[.152286,1.052583,-.204868],[.114503,.786281,.099216],[-.003882,-.048116,1.051998]],
        'deuteranopia': [[.367322,.860646,-.227968],[.280085,.672501,.047413],[-.011820,.042940,.968881]],
        'tritanopia': [[1.255528,-.076749,-.178779],[-.078411,.930809,.147602],[.004733,.691367,.303900]]}
    require(colors and mode in matrices, 'Supply colors and protanopia, deuteranopia or tritanopia')
    out = []
    for c in colors:
        rgb = list(map(_linear, _rgb(c)))
        out.append(_hex(_encode(sum(a*b for a, b in zip(row, rgb))) for row in matrices[mode]))
    return {'colors': out, 'distinct': len(set(out))}


@tool('palette.ink', 'Estimate device-independent starting CMYK percentages by maximum black extraction, without ICC profiles.',
      {'color': '#00FFFF'}, {'cmykPercent': [100, 0, 0, 0], 'coveragePercent': 100})
def ink(color: str) -> dict:
    rgb = _rgb(color)
    peak = max(rgb)
    cmyk = [100*(1-c/peak) if peak else 0 for c in rgb] + [100*(1-peak/255)]
    return {'cmykPercent': cmyk, 'coveragePercent': sum(cmyk), 'profiled': False}


@tool('palette.css', 'Export named CSS custom properties for reusable validated hex color tokens.',
      {'tokens': {'accent': '#39C5AD', 'ink': '#011223'}}, {'properties': 2})
def css(tokens: dict) -> dict:
    require(tokens and all(re.fullmatch('[a-z][a-z0-9-]{0,47}', k) for k in tokens),
            'Use lowercase token names with optional digits or hyphens')
    lines = [f'  --{key}: {_hex(_rgb(v))};' for key, v in sorted(tokens.items())]
    return artifact('palette.css', 'text/css', ':root {\n' + '\n'.join(lines) + '\n}\n', properties=len(lines))


@tool('palette.ase', 'Package hex colors as Adobe Swatch Exchange binary RGB swatches with Unicode names.',
      {'colors': _COLORS}, {'swatches': 3, 'model': 'RGB'})
def ase(colors: list[str]) -> dict:
    require(colors, 'Supply swatch colors')
    data = bytearray(struct.pack('>4sHHI', b'ASEF', 1, 0, len(colors)))
    for color in colors:
        rgb = _rgb(color)
        name = (color.upper() + '\x00').encode('utf-16-be')
        block = struct.pack('>H', len(name)//2) + name + struct.pack('>4s3fH', b'RGB ', *(c/255 for c in rgb), 2)
        data.extend(struct.pack('>HI', 1, len(block)) + block)
    return artifact('palette.ase', 'application/octet-stream', data, swatches=len(colors), model='RGB')


@tool('palette.gpl', 'Create a GIMP or Inkscape GPL palette of labeled color swatches in a requested column layout.',
      {'colors': _COLORS, 'columns': 2}, {'rows': 2, 'swatches': 3})
def gpl(colors: list[str], columns: int = 8) -> dict:
    require(colors and 1 <= columns <= 64, 'Use 1–64 columns')
    head = f'GIMP Palette\nName: Pocket\nColumns: {columns}\n#\n'
    lines = ['%3d %3d %3d\t%s\n' % (*_rgb(c), c.upper()) for c in colors]
    return artifact('palette.gpl', 'text/plain', head + ''.join(lines), swatches=len(colors),
                    rows=math.ceil(len(colors)/columns))
