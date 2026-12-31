import csv, io, json, unittest
from pathlib import Path
from form_csv import grid,export,verify
def sample():return json.loads(Path("example.json").read_text())
class Tests(unittest.TestCase):
    def test_sample(self):
        a=sample();g=grid(a)
        self.assertEqual(len(g),22) # header + summary + digest + three fields + four rows + 12 cells
        rows=list(csv.DictReader(io.StringIO(export(a),newline="")))
        self.assertEqual(rows[0]["coverage"],"2/5")
        cells={(r["row_id"],r["field"]):r for r in rows if r["kind"]=="cell"}
        self.assertEqual(cells["a","count"]["value_json"],"json:0")
        self.assertEqual(cells["a","approved"]["value_json"],"json:false")
        self.assertEqual(cells["c","approved"]["value_type"],"absent")
        self.assertEqual(cells["b","count"]["value_json"],"json:null")
        self.assertTrue(verify(a,export(a)))
    def test_max_unicode(self):
        a={"fields":{f"f{i:02}":"text" for i in range(32)},"rows":[]}
        for i in range(100):a["rows"].append({"id":f"r{i:03}","roles":dict.fromkeys(a["fields"],"required"),"values":{"f00":"=example,雪\r\n\"quoted\""}})
        g=grid(a);self.assertEqual(len(g),3335);self.assertEqual(g[1][11],"1/32")
        out=export(a);self.assertIn("\r\n",out);self.assertTrue(verify(a,out))
        a["rows"].reverse();self.assertEqual(out,export(a))
        a["rows"]=[];self.assertEqual(grid(a)[1][11],"")
    def test_changed_or_invalid_rejected(self):
        a=sample();v=export(a)
        self.assertFalse(verify(a,v.replace("json:0","json:1",1)))
        self.assertFalse(verify(a,v.replace("\r\n","\n")))
        self.assertFalse(verify(a,v+"\r\n"))
        a["rows"][0]["roles"].pop("count")
        with self.assertRaises(ValueError):export(a)
if __name__=="__main__":unittest.main()
