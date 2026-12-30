import io,json,time,unittest
import pypi_stream as p
class P01K(unittest.TestCase):
 def test_early_token_byte_bound(self):
  x=p.ProjectedJSON(['name'],max_retained=20,top_level=True)
  with self.assertRaises(p.ProjectionError):x.feed('{"name":"'+'😀'*5)
 def test_early_aggregate_bound(self):
  x=p.ProjectedJSON(['name','meta'],max_retained=25,top_level=True)
  x.feed('{"name":"abcdef","meta":[')
  with self.assertRaises(p.ProjectionError):x.feed('"'+ '😀'*4)
 def test_exact_compact_boundary_and_metrics(self):
  val={'name':'😀😀','meta':['é','a']};raw=json.dumps(val,ensure_ascii=False,separators=(',',':')).encode()
  r,m=p.read_pypi_info(io.BytesIO(raw),['name','meta'],deadline=time.monotonic()+1,max_retained=len(raw),top_level=True)
  self.assertEqual(r,val);x=p.ProjectedJSON(['name','meta'],max_retained=len(raw),top_level=True);x.feed(raw.decode());x.finish();self.assertEqual(x.retained_bytes,len('"😀😀"'.encode())+len('["é","a"]'.encode()));self.assertEqual(m['bytes'],len(raw))
  with self.assertRaises(p.ProjectionError):p.read_pypi_info(io.BytesIO(raw),['name','meta'],deadline=time.monotonic()+1,max_retained=len(raw)-1,top_level=True)
 def test_fda_nested_and_discard(self):
  raw=json.dumps({'results':[{'id':'x','openfda':{'generic_name':['é😀'],'unused':'😀'*500},'ignored':'😀'*1000}]},ensure_ascii=False).encode()
  r,m=p.read_pypi_info(io.BytesIO(raw),['id','openfda.generic_name'],deadline=time.monotonic()+1,max_retained=100,list_limit=1)
  self.assertEqual(r,[{'id':'x','openfda':{'generic_name':['é😀']}}]);x=p.FDAProjectedJSON(['id','openfda.generic_name'],1,100);x.feed(raw.decode());x.finish();self.assertLess(x.retained_bytes,30)
if __name__=='__main__':unittest.main()
