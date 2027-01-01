import unittest,json
from pathlib import Path
from rank_report import report
class Test(unittest.TestCase):
    def test_sample(self):
        s=report(json.loads(Path("example.json").read_text()))
        self.assertIn("Full-declared rank: unavailable",s)
        self.assertIn("no actual or joint ordering",s)
        self.assertEqual(s.count('<th scope="row">'),7)
        self.assertIn('tabindex="0"',s)
    def test_literal(self):
        s=report(dict(declared=["a"],items={"a":"<script>test</script>"},places=2,mode="half_even"))
        self.assertNotIn("<script>",s);self.assertIn("&lt;script&gt;",s)
        self.assertIn("Unavailable",s)
    def test_max_single(self):
        ids=[f"x{i:02}" for i in range(64)]
        s=report(dict(declared=ids,items={k:["0","1"] for k in ids},places=2,mode="half_even"))
        self.assertEqual(s.count('<th scope="row">'),64);self.assertIn("Full-declared rank: available",s)
        self.assertIn("Undefined",report(dict(declared=["a"],items={"a":["0","0"]},places=2,mode="half_even")))
if __name__=="__main__":unittest.main()
