"""Offline package, relationship, content and refusal tests for PowerPoint."""
import base64
import hashlib
import io
import posixpath
import random
import unittest
import xml.etree.ElementTree as ET
import zipfile

from pocket_executor import Executor, Refused
from lab_core import TOOLS

_LITERAL = '</a:t> & "sun" — 海 🌊'
_CHART = {'headers': ['Site', '=SUM(A1)', 'B & C', 'λ'],
          'rows': [['=A1', -3.75, 0, 250], ['M & M', 6, 8, 10]]}
_SLIDES = [
    ['Safety', _LITERAL, 'First line\nSecond line'],
    {'layout': 'comparison', 'title': 'Results', 'columns': [['East', 'Sunrise'], ['West', 'Sunset']]},
    {'layout': 'timeline', 'title': 'Sampling', 'events': [['Day 1', 'Briefing'], ['Day 2', 'Visit']]},
    {'layout': 'quote', 'title': 'Voices', 'quote': _LITERAL, 'attribution': 'Observer'},
    {'layout': 'metrics', 'title': 'Numbers', 'metrics': [['±5%', 'Margin'], ['0', 'Missing']]},
    {'layout': 'table', 'title': 'Sites', 'source': _LITERAL, **_CHART},
    *[{'layout': layout, 'title': layout, 'notes': _LITERAL + '\nSecond line', **_CHART}
      for layout in ('bar', 'column', 'line')],
]


def _read(package):
    with zipfile.ZipFile(io.BytesIO(package)) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist()))
        return {path: z.read(path) for path in z.namelist()}


class PowerPointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Executor()
        import lab_presentation
        cls.op = TOOLS['doc.pptx_create']

    def invoke(self, **args):
        return self.op.execute(self.op.validate(args or self.op.example), None)

    def package(self, **args):
        result = self.invoke(**args)
        self.assertEqual(result['file']['name'], 'presentation.pptx')
        data = base64.b64decode(result['file']['base64'], validate=True)
        self.assertEqual(len(data), result['bytes'])
        self.assertEqual(hashlib.sha256(data).hexdigest(), result['sha256'])
        return _read(data)

    def test_example_and_repeat(self):
        result = self.invoke()
        self.assertEqual({k: result[k] for k in self.op.expected}, self.op.expected)
        self.assertEqual(result, self.invoke())
        self.assertIn('ppt/notesMasters/notesMaster1.xml', self.package())
        tiny = self.package(title='Title', slides=[['Agenda', 'One']])
        self.assertFalse(any('notes' in k or 'charts' in k for k in tiny))
        self.assertEqual(self.invoke(title='Deck', slides=[['Page', 'Item']]*24)['slides'], 25)

    def check_graph(self, parts):
        roots = {name: ET.fromstring(raw) for name, raw in parts.items() if name.endswith(('.xml', '.rels'))}
        manifest = roots['[Content_Types].xml']
        types = {t.attrib['PartName'][1:]: t.attrib['ContentType'] for t in manifest.findall('{*}Override')}
        self.assertEqual(set(types), {p for p in parts if p.endswith('.xml')} - {'[Content_Types].xml'})
        if 'ppt/presentation.xml' in types:
            self.assertTrue(types['ppt/presentation.xml'].endswith('presentationml.presentation.main+xml'))
        targets = set()
        for name, root in roots.items():
            if not name.endswith('.rels'):
                continue
            base = posixpath.dirname(posixpath.dirname(name))
            owners = set()
            for rel in root:
                self.assertNotIn('TargetMode', rel.attrib)
                self.assertNotIn(rel.attrib['Id'], owners)
                owners.add(rel.attrib['Id'])
                target = posixpath.normpath(posixpath.join(base, rel.attrib['Target']))
                self.assertIn(target, parts)
                targets.add(target)
            if name != '_rels/.rels':
                owner = posixpath.join(base, posixpath.basename(name)[:-5])
                for el in roots[owner].iter():
                    for attr, val in el.attrib.items():
                        if attr.endswith('/relationships}id'):
                            self.assertIn(val, owners)
        self.assertEqual(targets, {p for p in parts if not p.endswith('.rels')} - {'[Content_Types].xml'})
        return roots

    def test_all_layouts_and_internal_links(self):
        for theme in ('coast', 'ember', 'dusk'):
            parts = self.package(title=_LITERAL, subtitle='By A & B', slides=_SLIDES, theme=theme)
            roots = self.check_graph(parts)
            pres = roots['ppt/presentation.xml']
            self.assertEqual(len(pres.findall('.//{*}sldId')), 10)
            self.assertEqual(pres.find('{*}sldSz').attrib, {'cx': '12192000', 'cy': '6858000'})
            for i in range(1, 11):
                slide = roots[f'ppt/slides/slide{i}.xml']
                ids = [p.attrib['id'] for p in slide.findall('.//{*}cNvPr')]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertEqual(len(slide.findall('.//{*}ph[@type="title"]')), 1)
                for pos in slide.findall('.//{*}xfrm'):
                    off, ext = pos.find('{*}off').attrib, pos.find('{*}ext').attrib
                    for k, dimension in [('x', 12192000), ('y', 6858000)]:
                        self.assertGreaterEqual(int(off[k]), 0)
                        self.assertLessEqual(int(off[k]) + int(ext['c' + k]), dimension)
            for path in ('ppt/slides/slide1.xml', 'ppt/slides/slide2.xml',
                         'ppt/slides/slide5.xml', 'ppt/notesSlides/notesSlide8.xml'):
                self.assertIn(_LITERAL, list(roots[path].itertext()))
            graphic = roots['ppt/slides/slide7.xml'].find('.//{*}graphicData')
            self.assertEqual(graphic.attrib['uri'], 'http://schemas.openxmlformats.org/drawingml/2006/table')
            table = graphic.find('{*}tbl')
            rows = [[c.find('.//{*}t').text for c in row] for row in table.findall('{*}tr')]
            self.assertEqual(rows, [list(map(str, r)) for r in [_CHART['headers'], *_CHART['rows']]])

    def test_editable_series_and_literal_workbooks(self):
        parts = self.package(title='Figures', slides=_SLIDES[-3:])
        for i in range(1, 4):
            chart = ET.fromstring(parts[f'ppt/charts/chart{i}.xml'])
            if i == 3:
                self.assertIsNotNone(chart.find('.//{*}lineChart'))
            else:
                self.assertEqual(chart.find('.//{*}barDir').attrib['val'], ['bar', 'col'][i-1])
            series = chart.findall('.//{*}ser')
            self.assertEqual(len(series), 3)
            for j, ser in enumerate(series, 1):
                name = ser.find('{*}tx')
                self.assertEqual(name.find('.//{*}v').text, _CHART['headers'][j])
                self.assertEqual(name.find('.//{*}f').text, 'Data!$' + 'ABCD'[j] + '$1')
                category = ser.find('{*}cat')
                self.assertEqual([v.text for v in category.findall('.//{*}v')], ['=A1', 'M & M'])
                values = ser.find('{*}val').findall('.//{*}v')
                self.assertEqual([float(v.text) for v in values], [row[j] for row in _CHART['rows']])
            xlsx = self.check_graph(_read(parts[f'ppt/embeddings/data{i}.xlsx']))
            sheet = xlsx['xl/worksheets/sheet1.xml']
            self.assertFalse(sheet.findall('.//{*}f'))
            self.assertEqual([c.attrib['t'] for c in sheet.findall('.//{*}c')], ['inlineStr']*4 + ['inlineStr', 'n', 'n', 'n']*2)
            self.assertEqual(list(sheet.itertext()), [str(x) for row in [_CHART['headers'], *_CHART['rows']] for x in row])

    def test_generated_charts(self):
        rng = random.Random(15)
        for _ in range(15):
            m, n = rng.randrange(2, 5), rng.randrange(2, 13)
            rows = [[f'R{j}'] + [rng.uniform(-100, 100) for _ in range(m-1)] for j in range(n)]
            layout = rng.choice(['bar', 'column', 'line'])
            parts = self.package(title='Data', slides=[dict(title='Test', rows=rows, layout=layout,
                                                            headers=list('ABCD'[:m]))])
            chart = ET.fromstring(parts['ppt/charts/chart1.xml'])
            for j, ser in enumerate(chart.findall('.//{*}ser'), 1):
                values = ser.find('{*}val').findall('.//{*}v')
                self.assertEqual([float(v.text) for v in values], [row[j] for row in rows])

    def test_refusals(self):
        for slide in ([], {}, ['T'], ['T', ''], [False, 'body'], ['T', 'x\0'], ['T', 'xx\uffff'],
                      ['T', 'a\n'*45], ['T'] + ['body']*7, {'title': 'X', 'layout': []},
                      {'title': 'X', 'layout': 'table', 'headers': ['A', 'B'], 'rows': [[1]]},
                      {'title': 'X', 'layout': 'line', 'headers': ['X', 'Y'], 'rows': [['A', 1]]},
                      {'title': 'X', 'layout': 'bar', 'headers': ['X', 'Y'], 'rows': [['A', True]]},
                      {'title': 'X', 'layout': 'column', 'headers': ['X', 'Y'], 'rows': [['A', '=1']]},
                      {'title': 'X', 'layout': 'timeline', 'events': [['A', 'B']]},
                      {'title': 'X', 'layout': 'metrics', 'metrics': [[1, 'A']]},
                      {'title': 'X', 'bullets': ['X'], 'notes': 'x'*1601},
                      {'title': 'X', 'bullets': ['X'], 'url': 'file:///fake'}):
            with self.subTest(slide=str(slide)[:32]), self.assertRaises(Refused):
                self.invoke(title='Deck', slides=[slide])
        for bad in ({'theme': 'invalid'}, {'slides': []}, {'title': '\r'}, {'slides': [['X', 'Y']]*25},
                    {'subtitle': {}}, {'theme': 1}, {'file': 'x'}, {'slides': _SLIDES[-3:]*8}):
            with self.assertRaises(Refused):
                self.invoke(**{**self.op.example, **bad})
