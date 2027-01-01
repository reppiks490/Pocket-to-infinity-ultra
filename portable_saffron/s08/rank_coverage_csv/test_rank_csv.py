import unittest,csv,io,json
from rank_csv import export,FIELDS
class Test(unittest.TestCase):
 def rows(self,d):
  r=csv.DictReader(io.StringIO(export(d),newline=''));self.assertEqual(r.fieldnames,FIELDS);return list(r)
 def test_sample(self):
  r=self.rows({'items':[dict(id='a',left='0',right='0'),dict(id='b',left='1',right='1'),dict(id='c',left='2')]});x=[q for q in r if q['kind']=='item'];self.assertEqual([q['scope']for q in x],['known_subset','known_subset','unavailable']);self.assertEqual([q['concordant']for q in x],['1','1','']);self.assertEqual(next(q['value']for q in r if q['metric']=='pair_coverage'),'1/3')
 def test_max(self):
  r=self.rows({'items':[dict(id=str(i),left=str(10**18+i),right=str(-i))for i in range(64)]});self.assertEqual(len(r),79);q=[x for x in r if x['kind']=='item'];self.assertTrue(all(x['discordant']=='63'for x in q));self.assertEqual(next(x['discordant']for x in r if x['kind']=='counts'),'2016')
 def test_raw(self):
  r=self.rows({'items':[dict(id='a',left='💡,\r\n"',right=False),dict(id='b',left='-0',right=None),dict(id='c')]});x=[q for q in r if q['kind']=='item'];self.assertEqual(x[0]['left_raw'],'json:'+json.dumps('💡,\r\n"',ensure_ascii=False));self.assertEqual(x[1]['left_raw'],'json:"-0"');self.assertEqual(x[1]['left_exact'],'0');self.assertEqual(x[2]['right_state'],'absent');self.assertFalse(any(q['kind']=='counts'for q in r))
 def test_refuse(self):
  with self.assertRaises(ValueError):export({'items':[dict(id=str(i))for i in range(65)]})
