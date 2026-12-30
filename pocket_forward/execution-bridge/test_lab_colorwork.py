"""Color specification examples, independent references and indexed PNG invariants."""
import base64
from itertools import permutations
import math
import random
import struct
import unittest
import xml.etree.ElementTree as ET
import zlib

from lab_core import TOOLS, Refused
from pocket_executor import Executor


def run(name, **args):
    op = TOOLS[name]
    return op.execute(op.validate(args or op.example), None)


def swatch(rng):
    return f'#{rng.randrange(1<<24):06X}'


class ColorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Executor()
        import lab_colorwork

    def test_examples_and_repeatability(self):
        for name, op in TOOLS.items():
            if op.fn.__module__ == 'lab_colorwork':
                result = run(name)
                self.assertEqual(result, run(name))
                for key, value in op.expected.items():
                    if type(value) is float:
                        self.assertAlmostEqual(result[key], value)
                    else:
                        self.assertEqual(result[key], value)
                with self.assertRaises(Refused):
                    op.validate({**op.example, 'unknown_field': False})

    def test_css(self):
        result = run('palette.parse_css', colors=['  #f00 ', 'HSL(240DEG 100% 50% / 25%)',
                         'hwb(120 0% 0%)', 'rgba(10,20,30,.8)', 'hwb(0 85% 85%)', 'rgb(50% 20 0/1)',
                         'hsl(-100grad,100%,50%)', 'hsl(3.141592653589793rad 100% 50%)', 'tEaL', '#AbCDeF80'])
        self.assertEqual(result['hex8'], ['#FF0000FF', '#0000FF40', '#00FF00FF', '#0A141ECC',
                                         '#808080FF', '#801400FF', '#8000FFFF', '#00FFFFFF',
                                         '#008080FF', '#ABCDEF80'])
        self.assertEqual(result['alpha'][1], .25)
        self.assertEqual(result['alpha'][-1], 128/255)
        rng = random.Random(2027)
        colors = [swatch(rng) + f'{i:02X}' for i in range(256)]
        self.assertEqual(run('palette.parse_css', colors=colors)['hex8'], colors)

    def test_oklab_primary_and_roundtrip(self):
        primary = run('palette.oklch', colors=['#FF0000', '#00FF00', '#0000FF', '#FFFFFF', '#000000'])
        for actual, expected in zip(primary['oklab'], [(0.627955, .224863, .125846),
                (.866440, -.233888, .179498), (.452014, -.032457, -.311528), (1, 0, 0), (0, 0, 0)]):
            self.assertLess(math.dist(actual, expected), 1.5e-6)
        self.assertEqual(primary['oklch'][-1], [0, 0, 0])
        self.assertEqual(primary['oklch'][-2][1:], [0, 0])
        rng = random.Random(6118)
        for colors in [primary['colors'], [swatch(rng) for _ in range(256)],
                       [f'#{i:02X}{i:02X}{i:02X}' for i in range(256)]]:
            values = run('palette.oklch', colors=colors)['oklch']
            rebuilt = run('palette.oklch', colors=values)
            self.assertEqual(rebuilt['colors'], colors)
            self.assertFalse(rebuilt['mapped'])
        reduced = run('palette.oklch', colors=[[.72, .92, 177], [.72, .92, -183]])
        self.assertEqual(reduced['mapped'], [0, 1])
        self.assertEqual(reduced['colors'][0], reduced['colors'][1])
        l, c, h = reduced['oklch'][0]
        self.assertAlmostEqual(l, .72, places=2)
        self.assertLess(c, .92)
        self.assertLess(abs(h-177), 1)

    def test_ramps(self):
        stops = ['#FF0000', '#0000FF']
        self.assertEqual(run('palette.perceptual_ramp', stops=stops, steps=3)['colors'][1], '#8C53A2')
        samples = {}
        for hue in ('shorter', 'longer', 'increasing', 'decreasing'):
            samples[hue] = run('palette.perceptual_ramp', stops=stops, steps=5, space='oklch', hue=hue)['colors']
            self.assertEqual(samples[hue][::4], stops)
        self.assertEqual(samples['increasing'], samples['longer'])
        self.assertEqual(samples['decreasing'], samples['shorter'])
        self.assertNotEqual(samples['shorter'][2], samples['longer'][2])
        neutral = run('palette.perceptual_ramp', stops=['#000000', '#FFFFFF'], steps=5, space='oklch')
        self.assertEqual(neutral['colors'], ['#000000', '#222222', '#636363', '#AEAEAE', '#FFFFFF'])
        ramp = run('palette.perceptual_ramp', stops=stops+['#FFFFFF'], steps=5, positions=[0, .25, 1])
        self.assertEqual(ramp['colors'][:2], stops)
        self.assertEqual(len(ramp['adjacentDeltaEOK']), 4)

    def test_ciede2000_published_reference_pairs(self):
        # Sharma, Wu & Dalal (2005) supplementary test set, including
        # near-antipodal hue angles and achromatic colors.
        for x, y, reference in [
                ([50, 2.6772, -79.7751], [50, 0, -82.7485], 2.0425),
                ([50, 3.1571, -77.2803], [50, 0, -82.7485], 2.8615),
                ([50, 2.8361, -74.0200], [50, 0, -82.7485], 3.4412),
                ([50, -1.3802, -84.2814], [50, 0, -82.7485], 1.0000),
                ([50, 0, 0], [50, -1, 2], 2.3669),
                ([50, 2.49, -.001], [50, -2.49, .0009], 7.1792),
                ([50, 2.49, -.001], [50, -2.49, .001], 7.1792),
                ([50, 2.49, -.001], [50, -2.49, .0011], 7.2195),
                ([50, -.001, 2.49], [50, .0009, -2.49], 4.8045),
                ([50, -.001, 2.49], [50, .0011, -2.49], 4.7461),
                ([50, 2.5, 0], [73, 25, -18], 27.1492),
                ([60.2574, -34.0099, 36.2677], [60.4626, -34.1751, 39.4387], 1.2644),
                ([2.0776, .0795, -1.1350], [.9033, -.0636, -.5514], .9082)]:
            for a, b in ((x, y), (y, x)):
                value = run('palette.delta_e_2000', reference=a, sample=b)['deltaE']
                self.assertAlmostEqual(value, reference, places=4)
        white = run('palette.describe', color='#FFFFFF')['labD65']
        self.assertEqual(run('palette.delta_e_2000', reference=white, sample=white)['deltaE'], 0)

    def test_minimum_cost_matches_by_exhaustive_search(self):
        rng = random.Random(299)
        for _ in range(20):
            n = rng.randint(2, 4)
            colors = [swatch(rng) for _ in range(n)]
            targets = [swatch(rng) for _ in range(n+rng.randint(0, 2))]
            lab = [run('palette.describe', color=c)['labD65'] for c in colors+targets]
            cost = [[run('palette.delta_e_2000', reference=x, sample=y)['deltaE']
                     for y in lab[n:]] for x in lab[:n]]
            true = min(sum(cost[i][j] for i, j in enumerate(order)) for order in permutations(range(len(targets)), n))
            match = run('palette.match', colors=colors, targets=targets)
            self.assertEqual(len(set(match['indices'])), n)
            self.assertEqual(match['colors'], [targets[i] for i in match['indices']])
            self.assertAlmostEqual(match['totalDeltaE'], true)

    def test_proof(self):
        result = run('palette.audit', colors=['#111111', '#FFFFFF', '#111111'])
        self.assertEqual(result['closest'], [0, 2])
        self.assertEqual(result['lowContrast'], [1])
        root = ET.fromstring(base64.b64decode(result['file']['base64'], validate=True))
        self.assertIn('Protanopia', list(root.itertext()))
        self.assertIn('Deuteranopia', list(root.itertext()))
        self.assertIn('Tritanopia', list(root.itertext()))
        self.assertFalse(root.findall('.//{*}script'))
        result = run('palette.audit', colors=['#000000', '#555555'])
        self.assertTrue(result['passes'])
        self.assertEqual(len(run('palette.audit', colors=['#010203']*24)['collisions']), 276)

    def check_png(self, result):
        data = base64.b64decode(result['file']['base64'], validate=True)
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        chunks = {}
        i = 8
        while i < len(data):
            size, tag = struct.unpack_from('>I4s', data, i)
            payload = data[i+8:i+8+size]
            crc = struct.unpack_from('>I', data, i+8+size)[0]
            self.assertEqual(zlib.crc32(tag+payload), crc)
            chunks[tag] = payload
            i += size+12
        self.assertEqual(i, len(data))
        self.assertEqual(list(chunks), [b'IHDR', b'PLTE', b'IDAT', b'IEND'])
        w, h = result['width'], result['height']
        self.assertEqual(struct.unpack('>2I5B', chunks[b'IHDR']), (w, h, 8, 3, 0, 0, 0))
        colors = result['palette']
        self.assertEqual(chunks[b'PLTE'], b''.join(bytes.fromhex(v[1:]) for v in colors))
        self.assertEqual(zlib.decompress(chunks[b'IDAT']), b''.join(b'\0'+bytes(row) for row in result['pixels']))
        self.assertEqual(sum(result['counts']), w*h)
        self.assertEqual(result['counts'], [sum(row.count(j) for row in result['pixels']) for j in range(len(colors))])

    def test_indexed_outputs_and_lossless_reconstruction(self):
        rng = random.Random(5935)
        for mode in ('none', 'atkinson', 'floyd-steinberg', 'sierra-lite'):
            for width, height in ((1, 16), (16, 1), (4, 5), (1, 1)):
                pixels = [[swatch(rng) for _ in range(width)] for _ in range(height)]
                original = run('raster.quantize', colors=pixels, count=64, dither=mode)
                self.assertEqual(original['maxDeltaEOK'], 0)
                reconstructed = [[original['palette'][i] for i in row] for row in original['pixels']]
                self.assertEqual(reconstructed, pixels)
                self.check_png(original)
            fixed = run('raster.remap', colors=[['#000000', '#FFFFFF']],
                        palette=['#FF0000', '#FFFFFF', '#000000'], dither=mode)
            self.assertEqual(fixed['pixels'], [[2, 1]])
            self.assertEqual(fixed['counts'], [0, 1, 1])
            self.check_png(fixed)

    def test_quantization_and_dithering(self):
        rng = random.Random(99)
        for _ in range(12):
            image = [[swatch(rng) for _ in range(11)] for _ in range(8)]
            k = rng.randint(2, 16)
            result = run('raster.quantize', colors=image, count=k)
            self.assertEqual(len(result['palette']), k)
            self.assertEqual(len(set(result['palette'])), k)
            self.assertLess(result['meanDeltaEOK'], run('raster.quantize', colors=image, count=1)['meanDeltaEOK'])
            self.assertEqual(result['pixels'], run('raster.remap', colors=image, palette=result['palette'])['pixels'])
            self.assertEqual(result['palette'], run('raster.quantize', colors=image[::-1], count=k)['palette'])
            self.check_png(result)
        self.assertEqual(run('raster.quantize', colors=[['#000000', '#FFFFFF']], count=1)['palette'], ['#636363'])
        palette = ['#000000', '#FFFFFF']
        striped = [['#808080']*8]*4
        image = run('raster.remap', colors=striped, palette=palette, dither='floyd-steinberg')
        self.assertEqual(image['pixels'][0], [1, 0, 1, 0, 1, 0, 1, 0])
        self.assertNotEqual(image['pixels'], run('raster.remap', colors=striped, palette=palette,
                                                 dither='floyd-steinberg', serpentine=False)['pixels'])
        for mode in ('sierra-lite', 'floyd-steinberg'):
            result = run('raster.remap', colors=[['#808080']*45]*45, palette=palette, dither=mode)
            self.assertAlmostEqual(result['counts'][1]/2025, .21586, delta=.02)
            self.check_png(result)

    def test_invalid_css(self):
        for bad in ('', 'rgb(0, 0 0)', '#12345', '#1234567', 'hsl(10% 10 10)', 'hwb(0, 10%, 10%)',
                    'rgb(256 0 0)', 'rgb(-1 0 0)', 'rgba(0,0,0,2)', 'red;url(x)', 'rgb(0,0,0%)',
                    'rgb(0 0 0 / nan)', 'var(--a)', 'rgb(1 1 1 / 1 / 1)', 'blue()', '#ggg', '1'*500):
            with self.subTest(bad=bad), self.assertRaises(Refused):
                run('palette.parse_css', colors=[bad])

    def test_invalid_input(self):
        for route, changes in (
                ('palette.oklch', [{'colors': []}, {'colors': [[1, 2]]}, {'colors': [[0, True, 0]]},
                                   {'colors': [[1.01, 0, 0]]}, {'colors': [['#123456']]}, {'colors': [None]}]),
                ('palette.perceptual_ramp', [{'steps': 1}, {'steps': 257}, {'space': 'srgb'}, {'hue': 'longer'},
                                             {'positions': [1, 0]}, {'stops': ['#000000']*4, 'steps': 4,
                                                                     'positions': [0, .2, .2, 1]}]),
                ('palette.delta_e_2000', [{'tolerance': -1}, {'sample': [0, 1]}, {'reference': [101, 0, 0]},
                                           {'sample': [0, 1, math.inf]}]),
                ('palette.audit', [{'colors': ['#112233']}, {'min_delta_e': -1}, {'min_contrast': .5},
                                   {'background': '#abcdef;"><script>'}]),
                ('palette.match', [{'targets': ['#ff0000', '#FF0000']}, {'targets': ['#000000']}]),
                ('raster.quantize', [{'colors': [[]]}, {'colors': [['#FF0000'], []]}, {'count': 65},
                                     {'count': 0}, {'colors': [['red']]}, {'dither': 'invalid'}]),
                ('raster.remap', [{'palette': []}, {'palette': ['#000000', '#000000']},
                                  {'colors': [['#FFFFFF', 0]]}, {'serpentine': 1}, {'palette': ['#fff']}])):
            for change in changes:
                with self.subTest(route=route, change=change), self.assertRaises(Refused):
                    run(route, **{**TOOLS[route].example, **change})
