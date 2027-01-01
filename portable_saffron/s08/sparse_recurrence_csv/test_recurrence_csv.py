import unittest,json
from pathlib import Path
from recurrence_csv import export,read_rows,FIELDS,MAX_ROWS
class Csv(unittest.TestCase):
    def fixture(self):return json.loads(Path('example.json').read_text())
    def test_sample(self):
        d=self.fixture();raw=export(d);r=read_rows(raw)
        self.assertEqual(raw,export(d));self.assertEqual(len(FIELDS),23)
        self.assertEqual(len(r),42)
        t=[x for x in r if x['kind']=='term' and x['index']==4][0];self.assertEqual((t['exact'],t['w0'],t['w1']),('0','0','0'))
        cs=[x for x in r if x['kind']=='contribution' and x['index']==4];self.assertTrue(all(x['exact'] is None for x in cs))
    def test_max(self):
        d=dict(coefficients=['1']+['0']*7,seeds=[{}]*8,terms=32,bias='0',places=2,mode='half_even')
        r=read_rows(export(d));self.assertEqual(len(r),MAX_ROWS);self.assertEqual(len([x for x in r if x['kind']=='contribution']),192)
    def test_raw(self):
        d=self.fixture();d['seeds'][0]={'value':'=x,\r\n😀'}
        r=read_rows(export(d));s=next(x for x in r if x['kind']=='seed');self.assertEqual(s['raw'],'=x,\r\n😀');self.assertEqual(s['state'],'invalid')
    def test_refusal(self):
        d=self.fixture();d['seeds'][0]={'value':'😀'*350}
        with self.assertRaises(ValueError):export(d)
        raw=export(self.fixture())
        for v in (raw.replace('kind,','bad,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
            with self.assertRaises(ValueError):read_rows(v)
