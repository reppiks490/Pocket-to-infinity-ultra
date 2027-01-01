import unittest,json,csv,io
from pathlib import Path
from affine_csv import export,read_rows,FIELDS
def cfg(items):return {'matrix':[['1','0','0'],['0','1','0']],'items':items,'places':0,'mode':'half_even'}
class Tests(unittest.TestCase):
 def test_sample(self):
  data=read_rows(export(json.loads(Path('example.json').read_text())))
  self.assertEqual(len(data),37);r={x['id']:x for x in data if x['kind']=='record'}
  self.assertEqual(r['a']['transformed_x'],'1/3');self.assertEqual(r['a']['collision_group'],0);self.assertIsNone(r['d']['transformed_x']);self.assertEqual(r['d']['x'],'0');self.assertEqual(r['e']['x_raw_json'],'null')
 def test_max(self):
  data=read_rows(export(cfg([{'id':str(i),'x':str(i)+'/100','y':'0'} for i in range(64)])))
  self.assertEqual(len(data),95);self.assertEqual(len(FIELDS),16);self.assertEqual(data[31]['collision_group'],0);self.assertEqual(data[-1]['collision_group'],1)
 def test_unicode_literal(self):
  r=read_rows(export(cfg([{'id':'a','x':'=1+1,🧪\r\n','y':'0'}])))[-1]
  self.assertEqual(json.loads(r['x_raw_json']),'=1+1,🧪\r\n');self.assertEqual(r['x_state'],'invalid');self.assertIsNone(r['transformed_x'])
 def test_negative(self):
  with self.assertRaises(ValueError):export(cfg([{'id':'a','x':'x'*4096,'y':'0'}]))
  with self.assertRaises(ValueError):read_rows('bad\r\n')
if __name__=='__main__':unittest.main()
