import csv,io,json,unittest
from pathlib import Path
from material_csv import grid,export,verify
def sample():return json.loads(Path("example.json").read_text())
class Tests(unittest.TestCase):
    def test_sample(self):
        a=sample();g=grid(a);self.assertEqual(len(g),11)
        rows=list(csv.DictReader(io.StringIO(export(a),newline="")));by={r["id"]:r for r in rows if r["kind"]=="item"}
        self.assertEqual(by["i0"]["packs"],"17");self.assertEqual(by["i1"]["remaining"],"1/5")
        self.assertEqual(by["i2"]["stock_type"],"missing");self.assertEqual(by["i3"]["stock_json"],"json:null")
        self.assertEqual(by["i4"]["stock_json"],'json:""');self.assertEqual(by["i6"]["stock_json"],"json:false")
        self.assertEqual(by["i7"]["stock_type"],"absent");self.assertEqual(by["i7"]["packs"],"")
        self.assertTrue(verify(a,export(a)))
    def test_max_and_unicode(self):
        a={"batches":2,"items":[{"id":f"i{i:03}","unit":"kg","per_batch":"0.1","pack_size":"0.03"} for i in range(500)],"stock":[{"id":f"i{i:03}","unit":"kg","available":"雪,\r\n\"quoted\""} for i in range(500)]}
        g=grid(a);self.assertEqual(len(g),503);self.assertEqual(g[3][8],"text")
        self.assertIn("json:",g[3][9]);s=export(a);self.assertTrue(verify(a,s));self.assertIn("\r\n",s);a["items"].reverse();a["stock"].reverse();self.assertEqual(s,export(a))
    def test_disconfirm(self):
        a=sample();s=export(a)
        self.assertFalse(verify(a,s.replace("json:false","json:true")))
        self.assertFalse(verify(a,s.replace("\r\n","\n")))
        self.assertFalse(verify(a,s+"\r\n"))
        a["stock"].append(a["stock"][0])
        with self.assertRaises(ValueError):export(a)
if __name__=="__main__":unittest.main()
