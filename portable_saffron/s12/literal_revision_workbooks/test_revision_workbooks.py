import unittest,json,io,zipfile,hashlib
from pathlib import Path
from xml.etree import ElementTree as E
from revision_workbooks import generate_pair
from revision_grid import fixtures
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def audit(d,b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert z.testzip() is None;m=json.loads(z.read('REVISION.json'))
    for f in m['files']:assert hashlib.sha256(z.read(f['file'])).hexdigest()==f['sha256']
    for name in ('before','after'):
      t=d[name];s=m['sides'][name];got=[]
      if not t['rows']:
        assert not s['archive_available'] and not any(n.startswith(name+'/') for n in z.namelist());continue
      for n in sorted(x for x in z.namelist() if x.startswith(name+'/') and x.endswith('.xlsx')):
        with zipfile.ZipFile(io.BytesIO(z.read(n))) as w:
          root=E.fromstring(w.read('xl/worksheets/sheet1.xml'))
          rows=[[c.findtext('x:is/x:t',default='',namespaces=NS) for c in r.findall('x:c',NS)] for r in root.findall('.//x:row',NS)]
          assert rows[0]==['__row_id__']+t['header'];got+=rows[1:]
      assert got==[[x['id']]+x['cells'] for x in t['rows']]
    return m
class Tests(unittest.TestCase):
 def test_sample(self):
    d=json.loads(Path('example.json').read_text());b=generate_pair(d);self.assertEqual(b,generate_pair(d));m=audit(d,b);self.assertTrue(m['revision']['exact_reverse'])
 def test_max(self):
    d,_=fixtures();b=generate_pair(d);m=audit(d,b);self.assertEqual(m['sides']['before']['parts'],[127,127,2]);self.assertEqual(m['sides']['after']['parts'],[127,127,2]);self.assertEqual(m['sides']['after']['value_positions'],4403)
 def test_empty(self):
    d=dict(before=dict(header=['h'],rows=[]),after=dict(header=['h'],rows=[dict(id='r',cells=[''])]));m=audit(d,generate_pair(d));self.assertFalse(m['sides']['before']['archive_available'])
 def test_reserved(self):
    d=dict(before=dict(header=['__row_id__'],rows=[]),after=dict(header=['__row_id__'],rows=[]))
    with self.assertRaises(ValueError):generate_pair(d)
if __name__=='__main__':unittest.main()
