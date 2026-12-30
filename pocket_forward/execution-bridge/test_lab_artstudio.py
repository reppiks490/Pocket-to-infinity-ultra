"""Check the geometry and contents of the exported SVG files without a renderer."""
import base64
from collections import Counter, defaultdict
import hashlib
import random
import re
import unittest
import xml.etree.ElementTree as ET

from lab_core import TOOLS, Refused
from pocket_executor import Executor


PALETTE = ['#FFFFFF', '#004499', '#CC3333', '#33CC99']
XLINK = '{http://www.w3.org/1999/xlink}href'


def run(name, **args):
    op = TOOLS['art.' + name]
    return op.execute(op.validate(args), None)


def boundary(cells):
    """Cancel the shared sides of adjacent unit squares."""
    edges = set()
    for x, y in cells:
        a, b, c, d = (x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)
        edges ^= {(a, b), (b, c), (d, c), (a, d)}
    return edges


def svg_edges(path):
    """Read actual M/H/V/Z output and count traversals of undirected unit edges."""
    edges = Counter()
    commands = re.findall(r'M\d+ \d+|[HV]\d+|Z', path)
    if ''.join(commands) != path:
        raise AssertionError('Unexpected SVG path syntax')
    for cmd in commands:
        if cmd[0] == 'M':
            start = x, y = tuple(map(int, cmd[1:].split()))
            continue
        u, v = start if cmd == 'Z' else ((int(cmd[1:]), y) if cmd[0] == 'H' else (x, int(cmd[1:])))
        if (x == u) == (y == v):
            raise AssertionError('Expected a nonzero horizontal or vertical segment')
        for i in range(min(x, u), max(x, u)):
            edges[((i, y), (i + 1, y))] += 1
        for j in range(min(y, v), max(y, v)):
            edges[((x, j), (x, j + 1))] += 1
        x, y = u, v
    return edges


def minimum_trails(edges):
    """Each component needs a closed walk or one trail per pair of odd vertices."""
    neighbors = defaultdict(set)
    for a, b in edges:
        neighbors[a].add(b)
        neighbors[b].add(a)
    unseen = set(neighbors)
    count = 0
    while unseen:
        todo = [unseen.pop()]
        odd = 0
        while todo:
            near = neighbors[todo.pop()]
            odd += len(near) % 2
            todo.extend(near & unseen)
            unseen -= near
        count += max(1, odd // 2)
    return count


class ArtStudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executor = Executor()

    def read_svg(self, result):
        file = result['file']
        self.assertEqual(file['mime'], 'image/svg+xml')
        self.assertTrue(file['name'].endswith('.svg'))
        data = base64.b64decode(file['base64'], validate=True)
        self.assertEqual(len(data), result['bytes'])
        self.assertEqual(hashlib.sha256(data).hexdigest(), result['sha256'])
        root = ET.fromstring(data)
        self.assertEqual(root.tag, '{http://www.w3.org/2000/svg}svg')
        self.assertFalse(root.findall('.//{*}script'))
        ids = [node.get('id') for node in root.iter() if 'id' in node.attrib]
        self.assertEqual(len(ids), len(set(ids)))
        for node in root.iter():
            if XLINK in node.attrib:
                self.assertIn(node.get(XLINK), ['#' + i for i in ids])
            for value in node.attrib.values():
                for ref in re.findall(r'url\(([^)]+)\)', value):
                    self.assertTrue(ref.startswith('#'))
                    self.assertIn(ref[1:], ids)
        return root

    def test_registered_examples(self):
        for name in ('trace_svg', 'plotter_svg', 'cross_stitch', 'watercolor', 'botanical'):
            with self.subTest(name=name):
                route = 'art.' + name
                op = TOOLS[route]
                receipt = self.executor.run(route, op.example, 'execute')
                self.assertEqual(receipt['status'], 'EXECUTED')
                self.assertEqual(receipt['evidence_grade'], 'local_compute')
                result = receipt['result']
                self.assertEqual(result, run(name, **op.example))
                self.assertEqual({k: result[k] for k in op.expected}, op.expected)
                self.read_svg(result)
                with self.assertRaises(Refused):
                    run(name, **op.example, unknown=True)

    def test_every_nonempty_three_by_three_mask(self):
        for mask in range(1, 512):
            with self.subTest(mask=mask):
                pixels = [[(mask >> (3*y + x)) & 1 for x in range(3)] for y in range(3)]
                cells = {(x, y) for y, row in enumerate(pixels) for x, i in enumerate(row) if i}
                result = run('trace_svg', pixels=pixels, palette=PALETTE, transparent=0)
                root = self.read_svg(result)
                self.assertEqual(root.find('{*}g').get('fill-rule'), 'evenodd')
                path = root.find('.//{*}path').get('d')
                self.assertEqual(svg_edges(path), Counter(boundary(cells)))
                self.assertEqual(path.count('Z'), path.count('M'))
                self.assertEqual(result['areas'], [len(cells)])
                # Count four-connected components independently of the contour walk.
                remaining = cells.copy()
                components = 0
                while remaining:
                    pending = [remaining.pop()]
                    components += 1
                    while pending:
                        x, y = pending.pop()
                        near = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)} & remaining
                        pending.extend(near)
                        remaining -= near
                self.assertEqual(result['regions'], components)

    def test_literal_colors_layer_order_and_scale(self):
        pixels = [[0, 2, 1], [1, 2, 0], [2, 2, 1]]
        literal = [[PALETTE[i].lower() for i in row] for row in pixels]
        indexed = run('trace_svg', pixels=pixels, palette=PALETTE, transparent=0, order=[2, 1], scale=7)
        plain = run('trace_svg', pixels=literal, transparent=0, scale=7)
        self.assertEqual(plain['palette'], [PALETTE[i] for i in (0, 2, 1)])
        self.assertEqual(indexed['areas'], [4, 3])
        for result in (indexed, plain):
            root = self.read_svg(result)
            self.assertEqual(root.get('width'), '21')
            self.assertEqual(root.get('height'), '21')
            paths = root.findall('.//{*}path')
            self.assertEqual([p.get('fill') for p in paths], [PALETTE[2], PALETTE[1]])
            for p, color in zip(paths, (2, 1)):
                cells = [(x, y) for y, row in enumerate(pixels) for x, i in enumerate(row) if i == color]
                self.assertEqual(svg_edges(p.get('d')), Counter(boundary(cells)))

    def test_plotter_covers_each_interface_once_with_minimal_lifts(self):
        rng = random.Random(144)
        grids = [[[1, 0, 1]], [[1, 2, 3, 1]], [[1, 2], [2, 1]]]
        grids.extend([[rng.randrange(4) for _ in range(7)] for _ in range(5)] for _ in range(30))
        for pixels in grids:
            groups = defaultdict(set)
            for y, row in enumerate(pixels):
                for x, color in enumerate(row):
                    if color:
                        groups[color].add((x, y))
            for silhouette in (True, False):
                with self.subTest(pixels=pixels, silhouette=silhouette):
                    cells = groups.values()
                    expected = (boundary(set.union(*cells)) if silhouette else
                                set.union(*(boundary(group) for group in cells)))
                    result = run('plotter_svg', pixels=pixels, palette=PALETTE, transparent=0,
                                 pitch_mm=2.5, pen_mm=.25, silhouette=silhouette)
                    root = self.read_svg(result)
                    path = root.find('{*}path')
                    self.assertEqual(float(path.get('stroke-width')), .1)
                    self.assertEqual(svg_edges(path.get('d')), Counter(expected))
                    self.assertEqual(result['ink_mm'], 2.5 * len(expected))
                    self.assertEqual(result['trails'], minimum_trails(expected))
                    self.assertEqual(path.get('d').count('M'), result['trails'])
                    self.assertEqual(result['penLifts'], result['trails'] - 1)
                    self.assertEqual(result['sheet_mm'], [(len(pixels[0])+2)*2.5, (len(pixels)+2)*2.5])

    def test_stitch_key_measurements_and_escaped_title(self):
        title = 'A & B <script>'
        result = run('cross_stitch', pixels=[[3, 0, 1], [1, 1, 3]], palette=PALETTE, transparent=0,
                     title=title, monochrome=True, fabric_count=10, border_cm=1.5)
        root = self.read_svg(result)
        self.assertEqual(root.find('{*}title').text, title)
        self.assertEqual(result['finished_mm'], [7.62, 5.08])
        self.assertEqual(result['cut_mm'], [38, 36])
        self.assertEqual(result['key'], [
            dict(index=1, symbol='A', color=PALETTE[1], count=3),
            dict(index=3, symbol='B', color=PALETTE[3], count=2)])
        uses = root.findall('.//{*}use')
        self.assertEqual([u.get(XLINK) for u in uses], ['#thread-3', '#thread-1', '#thread-1',
                                                       '#thread-1', '#thread-3'])
        self.assertEqual([r.get('fill') for r in root.findall('.//{*}defs//{*}rect')], ['white'] * 2)

    def test_seeded_landscape_layers_and_optional_boat(self):
        for layers, palette in enumerate(('alpine', 'apricot', 'fjord', 'indigo'), 3):
            args = dict(palette=palette, layers=layers, trees=26, birds=12, boat=layers % 2 == 0)
            result = run('watercolor', seed=19, **args)
            root = self.read_svg(result)
            self.assertNotEqual(result['sha256'], run('watercolor', seed=20, **args)['sha256'])
            self.assertEqual(root.find(".//*[@id='sailboat']") is not None, args['boat'])
            ranges = root.find(".//*[@id='mountain-ranges']")
            self.assertEqual(len(ranges.findall('.//{*}linearGradient')), layers)

    def test_botanical_blooms_and_petals(self):
        for flower, petals in [('poppy', 6), ('cosmos', 8), ('daisy', 13)]:
            result = run('botanical', seed=23, flower=flower, blooms=5, pigment='#ab1234')
            root = self.read_svg(result)
            blooms = root.find(".//*[@id='flowers']").findall('{*}g')
            self.assertEqual(len(blooms), 5)
            for bloom in blooms:
                self.assertEqual(len(bloom.findall('{*}g')), petals)
            self.assertIn('#AB1234', [s.get('stop-color') for s in root.findall('.//{*}stop')])
            self.assertNotEqual(result['sha256'], run('botanical', seed=24, flower=flower,
                                                       blooms=5, pigment='#ab1234')['sha256'])

    def test_invalid_designs(self):
        cases = {
            'trace_svg': [dict(pixels=[]), dict(pixels=[[1], []]), dict(pixels=[[True]]),
                          dict(pixels=[[0]]), dict(pixels=[[2]]), dict(pixels=[[1]*65]*64),
                          dict(palette=['#fff', '#123456']), dict(transparent=-2),
                          dict(order=[0]), dict(order=[1, 1]), dict(scale=0)],
            'plotter_svg': [dict(ink='url(#external)'), dict(pitch_mm=.2), dict(pen_mm=5.1),
                            dict(pen_mm=2, pitch_mm=1), dict(silhouette=1)],
            'cross_stitch': [dict(title='\n'), dict(pixels=[[1]*33]), dict(fabric_count=4),
                             dict(border_cm=-.1), dict(pixels=[list(range(18))],
                                 palette=[f'#{x:06x}' for x in range(18)])],
            'watercolor': [dict(layers=7), dict(trees=27), dict(birds=-1), dict(roughness=1.1),
                           dict(sun_x=0), dict(palette='unknown'), dict(seed=True)],
            'botanical': [dict(pigment='red'), dict(flower='other'), dict(blooms=6), dict(bend=2)],
        }
        for name, patches in cases.items():
            for patch in patches:
                with self.subTest(name=name, patch=patch), self.assertRaises(Refused):
                    run(name, **{**TOOLS['art.' + name].example, **patch})


if __name__ == '__main__':
    unittest.main()
