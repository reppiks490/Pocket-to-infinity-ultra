import unittest,csv,io,json
from pathlib import Path
from polygon_csv import export,verify
def rows(a):return list(csv.DictReader(io.StringIO(export(a),newline='')))
class Test(unittest.TestCase):
 def test_incomplete(self):
  a=json.loads(Path('example.json').read_text());r=rows(a);v=[x for x in r if x['kind']=='vertex'];self.assertEqual(len(v),4);self.assertEqual(v[0]['x_exact'],'exact:0');self.assertEqual(v[1]['y_json'],'json:null');self.assertEqual(v[2]['y_type'],'absent');self.assertEqual(v[3]['y_type'],'boolean');self.assertTrue(verify(a,export(a)))
 def test_valid(self):
  a=dict(points=[dict(x='0',y='0'),dict(x='2',y='0'),dict(x='0',y='2')]);r={x['id']:x for x in rows(a) if x['kind']=='measurement'};self.assertEqual(r['area_exact']['detail_value'],'json:"2"')
 def test_literals(self):
  a=dict(points=[dict(x='雪,e\u0301🙂\r\n"x"',y=-0.0),dict(x='2',y='0'),dict(x='0',y='2')]);v=[x for x in rows(a) if x['kind']=='vertex'];self.assertEqual(json.loads(v[0]['x_json'][5:]),a['points'][0]['x']);self.assertEqual(v[0]['y_json'],'json:-0.0');s=export(a);self.assertFalse(verify(a,s.replace('json:-0.0','json:0.0',1)));self.assertFalse(verify(a,s.replace('\r\n','\n')))
 def test_refuse(self):
  with self.assertRaises(ValueError):export(dict(points=[{},{}]))
if __name__=='__main__':unittest.main()
