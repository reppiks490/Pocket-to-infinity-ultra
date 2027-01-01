import unittest,json
from pathlib import Path
from rank_agreement_csv import export,read_rows,FIELDS,MAX_ROWS
class Csv(unittest.TestCase):
    def fixture(self):return json.loads(Path('example.json').read_text())
    def test_sample(self):
        d=self.fixture();raw=export(d);r=read_rows(raw);self.assertEqual(raw,export(d));self.assertEqual(len(r),32);self.assertEqual(len(FIELDS),19)
        x=[a for a in r if a['kind']=='pair'];self.assertEqual(x[0]['rank_x'],'3/2');self.assertIsNone(x[3]['rank_x']);self.assertEqual(x[3]['x_exact'],'0')
    def test_max(self):
        d=dict(pairs=[{}]*64,places=2,mode='half_even');r=read_rows(export(d));self.assertEqual(len(r),MAX_ROWS);self.assertEqual(sum(x['kind']=='pair' for x in r),64)
    def test_raw(self):
        d=self.fixture();d['pairs'][0]['x']='=x,\r\n😀';r=read_rows(export(d));x=next(x for x in r if x['kind']=='pair')
        self.assertEqual(x['x_raw'],'=x,\r\n😀');self.assertEqual(x['x_state'],'invalid')
    def test_refusals(self):
        d=self.fixture();d['pairs'][0]['x']='😀'*350
        with self.assertRaises(ValueError):export(d)
        raw=export(self.fixture())
        for v in (raw.replace('kind,','wrong,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
            with self.assertRaises(ValueError):read_rows(v)
