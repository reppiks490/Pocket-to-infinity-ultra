import unittest,csv,io,json
from pathlib import Path
from allocation_csv import export,verify
def sample():return json.loads(Path("example.json").read_text())
class Test(unittest.TestCase):
 def test_worked(self):
  a=sample();rows=list(csv.DictReader(io.StringIO(export(a),newline="")));items={x['id']:x for x in rows if x['kind']=='item'}
  self.assertEqual(items['A']['delivered_json'],'json:0');self.assertEqual(items['A']['shortfall'],'3');self.assertEqual(items['B']['surplus'],'1');self.assertEqual(items['C']['delivered_type'],'absent');self.assertEqual(items['C']['observed_delivered'],'');self.assertTrue(verify(a,export(a)))
 def test_states(self):
  a=sample();a['observations']=[dict(id='A',delivered='雪,e\u0301🙂\r\n\"x\"'),dict(id='B',delivered=None),dict(id='C')]
  rows={x['id']:x for x in csv.DictReader(io.StringIO(export(a),newline='')) if x['kind']=='item'}
  self.assertEqual(json.loads(rows['A']['delivered_json'][5:]),a['observations'][0]['delivered']);self.assertEqual(rows['B']['delivered_json'],'json:null');self.assertEqual(rows['C']['delivered_type'],'missing')
  s=export(a);a['plan']['rows'].reverse();a['observations'].reverse();self.assertEqual(s,export(a));self.assertFalse(verify(a,s.replace('\r\n','\n')));self.assertFalse(verify(a,s+'\r\n'))
 def test_bad(self):
  a=sample();a['observations'].append(dict(id='A',delivered=1))
  with self.assertRaises(ValueError):export(a)
if __name__=='__main__':unittest.main()
