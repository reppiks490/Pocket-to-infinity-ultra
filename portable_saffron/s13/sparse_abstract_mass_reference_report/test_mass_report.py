import unittest,json
from pathlib import Path
from mass_report import report
def obj(ids,values):return dict(rows=ids,columns=ids,values=values,places=2,mode="half_even")
class Report(unittest.TestCase):
    def test_sample(self):
        s=report(json.loads(Path("example.json").read_text()))
        self.assertIn("unavailable_incomplete",s);self.assertEqual(s.count('<th scope="row">'),15)
        self.assertIn("Unavailable",s)
    def test_escape(self):
        s=report(obj(["a"],{"a":{"a":"<script>unsafe</script>"}}))
        self.assertIn("&lt;script&gt;",s);self.assertNotIn("<script>",s)
    def test_max_zero(self):
        ids=[str(i) for i in range(8)]
        s=report(obj(ids,{i:{j:"0" for j in ids} for i in ids}))
        self.assertEqual(s.count('<th scope="row">'),80);self.assertIn("undefined_zero_total",s)
        self.assertIn("Complete table: Yes",s)
if __name__=="__main__":unittest.main()
