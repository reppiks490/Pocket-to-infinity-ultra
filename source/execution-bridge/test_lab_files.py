"""In-memory interoperability and boundary tests for Pocket's file pack."""
import base64
import hashlib
import io
import json
import plistlib
import struct
import unittest
import xml.etree.ElementTree as ET
import zipfile
import zlib

import lab_files
from lab_core import TOOLS
from pocket_executor import Refused


def invoke(route, **args):
    op = TOOLS[route]
    return op.execute(op.validate(args or op.example), None)


def contents(result):
    return base64.b64decode(result['file']['base64'], validate=True)


def read(route, **args):
    return contents(invoke(route, **args))


class FileTools(unittest.TestCase):
    def test_examples_and_container_integrity(self):
        # Also exercise direct operations in a standalone test process.
        for name, op in list(TOOLS.items()):
            if not op.fn.__module__.startswith('lab_files'):
                continue
            with self.subTest(name=name):
                result = invoke(name)
                self.assertEqual({k: result[k] for k in op.expected}, op.expected)
                self.assertEqual(invoke(name), result)
                if 'file' not in result:
                    continue
                data = contents(result)
                self.assertEqual(len(data), result['bytes'])
                self.assertEqual(hashlib.sha256(data).hexdigest(), result['sha256'])
                ext = result['file']['name'].split('.')[-1]
                if ext in ('docx','xlsx','odt','ods','epub'):
                    with zipfile.ZipFile(io.BytesIO(data)) as z:
                        self.assertIsNone(z.testzip())
                        if ext in ('odt','ods','epub'):
                            self.assertEqual(z.namelist()[0], 'mimetype')
                            self.assertEqual(z.getinfo('mimetype').compress_type, zipfile.ZIP_STORED)
                            self.assertEqual(z.read('mimetype').decode(), result['file']['mime'])
                        for entry in z.namelist():
                            if entry != 'mimetype':
                                ET.fromstring(z.read(entry))
                if ext in ('opml','graphml','kml','gpx','tmx','xlf','svg'):
                    root = ET.fromstring(data)
                    if ext == 'svg':
                        self.assertEqual(root.tag, '{http://www.w3.org/2000/svg}svg')
                        self.assertIsNotNone(root.find('{*}title'))
                        self.assertIsNone(root.find('.//{*}script'))
                if ext == 'html':
                    self.assertIn(b'Content-Security-Policy', data)
                    self.assertNotIn(b'<script', data)
                if ext in ('json','geojson'):
                    self.assertTrue(json.loads(data))

    def test_literal_document_text_and_csv_records(self):
        literal = '<sample> & "quotes" — 世界'
        data = read('doc.docx_create', title='Title', paragraphs=[literal, 'a\nb\tc'])
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            root = ET.fromstring(z.read('word/document.xml'))
            self.assertIn(literal, list(root.itertext()))
            self.assertEqual(len(root.findall('.//{*}br')), 1)
            self.assertEqual(len(root.findall('.//{*}tab')), 1)
        rows = [{'Amount': 17, 'Name': '=A2'}, {'Name': literal, 'Amount': True}]
        data = read('doc.xlsx_create', headers=['Name','Amount'], rows=rows)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            root = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
            cells = root.findall('.//{*}c')
            self.assertEqual([c.attrib['t'] for c in cells[2:]], ['inlineStr','n','inlineStr','b'])
            self.assertEqual([''.join(c.itertext()) for c in cells[2:]], ['=A2','17',literal,'1'])
            self.assertEqual(root.findall('.//{*}f'), [])
            self.assertEqual(root.find('{*}autoFilter').attrib['ref'], 'A1:B3')
        data = read('doc.ods_create', headers=['Name','Amount'], rows=rows)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertIn(b'office:value-type="boolean"', z.read('content.xml'))
            self.assertNotIn(b'table:formula', z.read('content.xml'))

    def test_pdf_objects_and_inert_markup(self):
        data = read('doc.pdf_create', title='Météo', paragraphs=['data\n'*50])
        offset = int(data.split(b'startxref\n')[-1].splitlines()[0])
        self.assertEqual(data[offset:offset+4], b'xref')
        refs = data[offset:].splitlines()
        for i in range(1, int(refs[1].split()[1])):
            start = int(refs[2+i][:10])
            self.assertTrue(data[start:].startswith(f'{i} 0 obj'.encode()))
        self.assertIn(b'/Count 2', data)
        self.assertIn('Météo'.encode('cp1252').hex().encode(), data)
        payload = '</text><script>alert(1)</script>'
        for data in [read('plot.donut', labels=['A'], values=[1], title=payload),
                     read('study.flashcards', cards=[[payload,'answer']])]:
            self.assertNotIn(b'<script>', data)
            self.assertIn(b'&lt;script&gt;', data)

    def test_calendar_contacts_and_captions(self):
        summary = '日'*36 + '\nEND:VEVENT'
        cal = read('doc.ics_events', events=[[summary,'2026-02-28T23:30:00Z','2026-03-01T00:10:00Z']])
        lines = cal.split(b'\r\n')
        self.assertEqual(lines.count(b'END:VEVENT'), 1)
        self.assertTrue(all(len(line) <= 75 for line in lines))
        self.assertIn(b'\\nEND:VEVENT', cal.replace(b'\r\n ',b''))
        contact = ['名前'*25,'山田','kim@example.org','123 456']
        vcf = read('doc.vcard_create', contacts=[contact])
        self.assertEqual(invoke('doc.vcard_index', text=vcf.decode())['rows'][0]['name'], ' '.join(contact[:2]))
        cues = [[25,1457,'one\ntwo'], [1700,3200,'three']]
        text = read('caption.srt_create', cues=cues).decode()
        self.assertEqual(invoke('caption.srt_read', text=text)['cues'], cues)
        shifted = read('caption.retime', text=text, offsetMs=20)
        self.assertEqual(invoke('caption.srt_read', text=shifted.decode())['cues'][0][:2], [45,1477])

    def test_exchange_roundtrips(self):
        for writer, reader, key in [('exchange.matrix_market','exchange.matrix_read','matrix'),
                                    ('exchange.jsonl_create','exchange.jsonl_read','rows')]:
            result = invoke(reader, text=read(writer).decode())
            self.assertEqual(result[key], TOOLS[writer].example[key])
        collection = json.loads(read('exchange.geojson'))
        self.assertEqual(invoke('exchange.geojson_read', collection=collection)['places'],
                         TOOLS['exchange.geojson'].example['places'])
        parsed = invoke('exchange.ris_read', text=read('exchange.ris_create').decode())
        self.assertEqual(parsed['records'][0]['AU'], ['Lin, Wei','Lee, Ji'])
        self.assertEqual(plistlib.loads(read('exchange.plist')), TOOLS['exchange.plist'].example['settings'])
        stl = read('exchange.stl_mesh')
        self.assertEqual(struct.unpack_from('<I3f',stl,80),(1,0,0,1))
        dbf = read('exchange.dbf')
        self.assertEqual(struct.unpack_from('<IHH',dbf,4),(2,97,4))
        self.assertEqual(dbf[97:],b' A14 B8 \x1a')

    def test_image_payloads(self):
        image = read('raster.png', pixels=[[0,1],[1,0]], palette=['#FFFFFF','#000000'], transparent=1)
        self.assertEqual(image[:8], b'\x89PNG\r\n\x1a\n')
        chunks = {}
        pos = 8
        while pos < len(image):
            n, tag = struct.unpack_from('>I4s', image, pos)
            data = image[pos+8:pos+n+8]
            self.assertEqual(struct.unpack_from('>I', image, pos+n+8)[0], zlib.crc32(tag+data))
            chunks[tag] = data
            pos += 12+n
        self.assertEqual(chunks[b'tRNS'], b'\xff\x00')
        self.assertEqual(zlib.decompress(chunks[b'IDAT']), b'\x00\x00\x01\x00\x01\x00')
        icon = read('raster.ico')
        for i in range(2):
            size, offset = struct.unpack_from('<II', icon, 14+16*i)
            self.assertEqual(icon[offset:offset+8], image[:8])
            self.assertLessEqual(size+offset,len(icon))
        bitmap = read('raster.bmp')
        self.assertEqual(bitmap[54:60], b'\x00\x00\xff\x00\xff\x00')
        self.assertEqual(struct.unpack_from('>4sHHI', read('palette.ase')), (b'ASEF',1,0,3))

    def test_solution_coordinates(self):
        puzzle = invoke('study.word_search')
        for word, (a,b), (c,d) in puzzle['solution']:
            dy,dx = (c-a)//(len(word)-1),(d-b)//(len(word)-1)
            self.assertEqual(''.join(puzzle['grid'][a-1+i*dy][2*(b-1+i*dx)] for i in range(len(word))), word)
        path = invoke('study.maze')['solutionXY']
        self.assertEqual(path[0], [0,0])
        self.assertEqual(path[-1], [7,5])
        self.assertTrue(all(abs(a-c)+abs(b-d)==1 for (a,b),(c,d) in zip(path,path[1:])))

    def test_invalid_dimensions_and_shapes(self):
        cases = [
            ('doc.docx_create', {'title':'A', 'paragraphs':['bad\x00data']}),
            ('doc.xlsx_create', {'headers':['A'], 'rows':[{'B':1}]}),
            ('doc.xlsx_create', {'headers':['A'], 'rows':[[2]], 'sheet':'[bad]'}),
            ('doc.ics_events', {'events':[['A','2026-02-29T00:00:00Z','2026-03-01T00:00:00Z']]}),
            ('caption.srt_read', {'text':'1\n00:00:02,000 --> 00:00:01,000\nNo'}),
            ('exchange.matrix_read', {'text':'%%MatrixMarket matrix coordinate real general\n99999 99999 0'}),
            ('exchange.stl_mesh', {'vertices':[[0,0,0],[1,1,1],[2,2,2]], 'triangles':[[0,1,2]]}),
            ('exchange.jsonl_read', {'text':'{"k":1,"k":2}'}),
            ('exchange.jsonl_read', {'text':'{"v":NaN}'}),
            ('plot.heatmap', {'rows':['A','B'], 'columns':['one'], 'values':[[1],[1,2]]}),
            ('palette.css', {'tokens':{'a{}':'#000000'}}),
            ('raster.png', {'pixels':[[2]], 'palette':['#000000']}),
            ('raster.resize', {'pixels':[[1]], 'width':1000000, 'height':999999}),
            ('study.maze', {'width':9999999, 'height':9999999}),
            ('print.graph_paper', {'spacing':0}),
        ]
        for route, args in cases:
            with self.subTest(route=route), self.assertRaises(Refused):
                invoke(route, **args)


if __name__ == '__main__':
    unittest.main()
