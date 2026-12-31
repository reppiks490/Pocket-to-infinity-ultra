import hashlib
import importlib.util
import io
import json
from pathlib import Path
from html.parser import HTMLParser
import unittest
import zipfile

ROOT = Path(__file__).resolve().parent


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items, self.tags = [], []

    def handle_data(self, data):
        self.items.append(data)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag,dict(attrs)))


class Delivery(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('deliver'))
        import deliver
        import study_model
        self.spec = json.loads((ROOT/'example.json').read_bytes())
        self.model = study_model.assess
        self.deliver = deliver

    def test_artifacts_agree_and_are_byte_stable(self):
        payload = self.deliver.bundle(self.spec, office=True)
        self.assertEqual(payload, self.deliver.bundle(self.spec, office=True))
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(set(z.namelist()),{'report.html','report.docx','study.xlsx','study.json',
                'review.md','dependencies.drawio','timeline.svg','manifest.json'})
            manifest = json.loads(z.read('manifest.json'))
            self.assertEqual(set(manifest['files']),set(z.namelist())-{'manifest.json'})
            for name, receipt in manifest['files'].items():
                raw=z.read(name)
                self.assertEqual(receipt['sha256'],hashlib.sha256(raw).hexdigest())
                self.assertEqual(receipt['bytes'],len(raw))
            data = json.loads(z.read('study.json'))
            self.assertEqual(data['decision']['exceptions'],['fuzzy'])
            self.assertEqual(data['stats']['n'],12)
            self.assertEqual(data['evidence_review'],[])
            self.assertIn('fuzzy',z.read('review.md').decode())
            self.assertEqual(data['decision']['verdict'],'regression')
            import docx
            from openpyxl import load_workbook
            doc = docx.Document(io.BytesIO(z.read('report.docx')))
            words = ' '.join([p.text for p in doc.paragraphs]+
                [cell.text for t in doc.tables for row in t.rows for cell in row.cells])
            book = load_workbook(io.BytesIO(z.read('study.xlsx')),data_only=True)
            self.assertEqual(book['Dashboard']['B6'].value,12)
            self.assertAlmostEqual(book['Dashboard']['B9'].value, -245/12)
            html = Markup()
            html.feed(z.read('report.html').decode())
            for token in ('fuzzy','226','214','QA','query slows down','Synthetic performance protocol',
                          data['plan']['finish'], 'Regression', self.spec['question']):
                self.assertIn(token,words)
                self.assertIn(token,' '.join(html.items))
            self.assertEqual(book['Pairs']['A13'].value,'fuzzy')
            self.assertEqual(book['Pairs']['C13'].value,226)

    def test_lite_escapes_supplied_text_and_keeps_raw_pages_out(self):
        self.spec['title'] = '<img src=x onerror="alert(1)"> & report'
        self.spec['sources'][0]['pages'][0]['text'] += ' PRIVATE_MARKER'
        self.spec.pop('plan')
        z = zipfile.ZipFile(io.BytesIO(self.deliver.bundle(self.spec,office=False)))
        self.assertEqual(set(z.namelist()),{'report.html','study.json','review.md','manifest.json'})
        parsed = Markup()
        parsed.feed(z.read('report.html').decode())
        self.assertIn(self.spec['title'],parsed.items)
        self.assertFalse(any('onerror' in attrs for tag,attrs in parsed.tags))
        for name in z.namelist():
            self.assertNotIn(b'PRIVATE_MARKER',z.read(name))

    def test_unresolved_claim_flag_is_visible(self):
        self.spec['claims'][0]['quote']='does not exist'
        self.assertIn('not_found',self.deliver.html(self.model(self.spec)).decode())

    def test_nothing_to_execute_in_user_input(self):
        for key in ['shell','path','template','url']:
            with self.assertRaises(ValueError):
                self.deliver.bundle(dict(self.spec, **{key:'example'}), office=False)
