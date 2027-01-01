import unittest,json
from pathlib import Path
from total_csv import export,read_rows,FIELDS
def label(x='0'):return dict(display=x,places=0,mode='half_even')
def obj(ids,rs):return dict(declared_ids=ids,records=[dict(id=i,value=v) for i,v in rs],total=label())
class Tests(unittest.TestCase):
 def test_sample(self):
  x=json.loads(Path(__file__).with_name('example.json').read_text());rows=read_rows(export(x))
  self.assertEqual(len(rows),20);self.assertEqual(len(FIELDS),15)
  self.assertEqual([r['state'] for r in rows if r['kind']=='record'],['absent','null','blank','invalid','observed','observed'])
  self.assertIsNone(next(r for r in rows if r['id']=='complete_compatible')['detail'])
  self.assertEqual(next(r for r in rows if r['id']=='observed_total')['upper'],'2/5')
 def test_text(self):
  raw='β,"\r\n😀';rows=read_rows(export(obj(['a','b','c'],[('a',raw),('b',None),('c','   ')])))
  self.assertEqual(rows[-3]['raw'],raw);self.assertEqual(rows[-2]['state'],'null');self.assertEqual(rows[-1]['state'],'blank')
 def test_maximum(self):
  ids=[str(i) for i in range(64)];text=export(obj(ids,[(i,label('1' if int(i)%2==0 else '-1')) for i in ids]))
  rows=read_rows(text);self.assertEqual(len(rows),78);self.assertTrue(next(r for r in rows if r['id']=='complete_compatible')['detail'])
 def test_refusals(self):
  text=export(obj(['a'],[]))
  for v in [text.replace('kind,','bad,',1),text.replace('null','NaN',1),text+'bad\r\n',text.split('\r\n')[0]+'\r\n']:
   with self.subTest(v=v[:50]),self.assertRaises(ValueError):read_rows(v)
  with self.assertRaises(ValueError):export(obj(['a'],[('a','x'*4096)]))
if __name__=='__main__':unittest.main()
