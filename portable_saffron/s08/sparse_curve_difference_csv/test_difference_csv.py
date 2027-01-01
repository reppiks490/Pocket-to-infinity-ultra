import unittest,json
from pathlib import Path
from difference_csv import export,read_rows,FIELDS,MAX_ROWS
def obj(a,b):return dict(left=a,right=b,places=2,mode="half_even")
class CSV(unittest.TestCase):
    def test_sample(self):
        r=read_rows(export(json.loads(Path("example.json").read_text())))
        self.assertEqual(len(r),42)
        knots=[x for x in r if x["kind"]=="knot"];segments=[x for x in r if x["kind"]=="comparison"]
        self.assertEqual([x["state"] for x in knots],["observed","observed","absent","observed","observed","null","blank","invalid","observed","observed"])
        self.assertEqual([(x["start"],x["end"],x["signed_area"]) for x in segments],[("0","1","1/2"),("3","4","7/2")])
        self.assertEqual(knots[0]["y"],"0");self.assertEqual(knots[2]["present"],False)
    def test_literal(self):
        raw='β,"\r\n😀';r=read_rows(export(obj([{"x":"0","y":raw},{"x":"1","y":"0"}],[{"x":"0","y":"0"},{"x":"1","y":"0"}])))
        self.assertEqual(r[30]["raw_y"],raw);self.assertEqual(r[30]["state"],"invalid")
    def test_max(self):
        r=read_rows(export(obj([{"x":str(2*i),"y":"1"} for i in range(32)],[{"x":str(2*i+1),"y":"0"} for i in range(32)])))
        self.assertEqual(len(r),MAX_ROWS);self.assertEqual(MAX_ROWS,155)
        self.assertTrue(all((x["signed_area"],x["absolute_area"],x["available"])==("1","1",True) for x in r[-61:]))
        self.assertEqual(r[-1]["end"],"62")
    def test_refusal(self):
        a=[{"x":"0","y":"0"},{"x":"1","y":"0"}];s=export(obj(a,a))
        for v in (s.replace("kind,","bad,",1),s.replace("null","NaN",1),s+"bad\r\n",s.split("\r\n")[0]+"\r\n"):
            with self.assertRaises(ValueError):read_rows(v)
        with self.assertRaises(ValueError):export(obj([{"x":"0","y":"x"*4096},{"x":"1","y":"0"}],a))
if __name__=="__main__":unittest.main()
