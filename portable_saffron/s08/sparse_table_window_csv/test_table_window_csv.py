import unittest,json
from pathlib import Path
from table_window_csv import export,read_rows,FIELDS,MAX_ROWS
class Csv(unittest.TestCase):
    def fixture(self):return json.loads(Path('example.json').read_text())
    def test_sample(self):
        d=self.fixture();raw=export(d);r=read_rows(raw);self.assertEqual(raw,export(d));self.assertEqual(len(r),20);self.assertEqual(len(FIELDS),30)
        x=[a for a in r if a['kind']=='window'];self.assertEqual([a['known_total'] for a in x],['2',None,'2','0']);self.assertEqual([a['total'] for a in x],[None,None,'2','0'])
    def test_max(self):
        d=dict(table=[[{}]*16 for _ in range(16)],windows=[[0,0,16,16]]*32,places=2,mode='half_even');r=read_rows(export(d));self.assertEqual(len(r),MAX_ROWS)
        self.assertEqual(sum(x['kind']=='cell' for x in r),256)
    def test_raw(self):
        d=self.fixture();d['table'][0][0]={'value':'=x,\r\n😀'}
        r=read_rows(export(d));x=next(x for x in r if x['kind']=='cell');self.assertEqual(x['raw'],'=x,\r\n😀');self.assertEqual(x['state'],'invalid')
    def test_refusals(self):
        d=self.fixture();d['table'][0][0]={'value':'😀'*350}
        with self.assertRaises(ValueError):export(d)
        raw=export(self.fixture())
        for v in (raw.replace('kind,','wrong,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
            with self.assertRaises(ValueError):read_rows(v)
