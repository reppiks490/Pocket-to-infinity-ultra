import unittest,json
from pathlib import Path
from product_report import report
def side(v):return {"length":len(v),"values":{str(i):x for i,x in enumerate(v)}}
def obj(a,b):return dict(left=side(a),right=side(b),places=2,mode="half_even")
class Report(unittest.TestCase):
    def test_sample(self):
        s=report(json.loads(Path("example.json").read_text()))
        self.assertIn("Full product: incomplete",s);self.assertEqual(s.count('<th scope="row">'),15)
        self.assertIn("1 / 2",s);self.assertIn("Unavailable",s)
    def test_literal(self):
        s=report(obj(["<script>x</script>"],["1"]))
        self.assertIn("&lt;script&gt;",s);self.assertNotIn("<script>",s)
    def test_max(self):
        s=report(obj(["1"]*32,["1"]*32))
        self.assertEqual(s.count('<th scope="row">'),127);self.assertIn("Full product: available",s);self.assertIn("1024",s)
if __name__=="__main__":unittest.main()
