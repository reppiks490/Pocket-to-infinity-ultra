import unittest,csv,io,json
from pathlib import Path
from curve_csv import export,verify
def read(a):return list(csv.DictReader(io.StringIO(export(a),newline='')))
class Test(unittest.TestCase):
 def test_sample(self):
  a=json.loads(Path('example.json').read_text());r=read(a)
  self.assertEqual(len([x for x in r if x['kind']=='point']),5);self.assertEqual(len([x for x in r if x['kind']=='segment']),4)
  q=[x for x in r if x['kind']=='query'];self.assertEqual(q[3]['state'],'gap');self.assertEqual(q[3]['value_exact'],'');self.assertEqual(q[0]['value_exact'],'exact:0');self.assertTrue(verify(a,export(a)))
 def test_literals(self):
  a=dict(points=[dict(x='0',y='雪,e\u0301🙂\r\n\"x\"'),dict(x='1',y=-0.0),dict(x='2'),dict(x='3',y='-1')],queries=['3'])
  r=[x for x in read(a) if x['kind']=='point'];self.assertEqual(json.loads(r[0]['reported_json'][5:]),a['points'][0]['y']);self.assertEqual(r[1]['reported_json'],'json:-0.0');self.assertEqual(r[2]['reported_type'],'absent');self.assertEqual(r[3]['value_exact'],'exact:-1')
  v=export(a);self.assertFalse(verify(a,v.replace('json:-0.0','json:0.0')));self.assertFalse(verify(a,v.replace('\r\n','\n')))
 def test_bad(self):
  with self.assertRaises(ValueError):export(dict(points=[dict(x='0'),dict(x='1')],queries=['2']))
if __name__=='__main__':unittest.main()
