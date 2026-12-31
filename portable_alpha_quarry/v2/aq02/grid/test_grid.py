import csv,io,json,pathlib,subprocess,sys,unittest
from fractions import Fraction
HERE=pathlib.Path(__file__).resolve().parent
def call(data,tick="0.25",origin="0",ref=()):
 p=subprocess.run([sys.executable,"-I","-B",str(HERE/"price_grid.py"),"--tick",tick,"--origin",origin,*ref],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
 return p.returncode,json.loads(p.stdout)
def run(rows,tick="0.25",origin="0",extra=(),ref=()):
 f=io.StringIO(newline="");w=csv.writer(f)
 w.writerow(["open","high","low","close",*extra]);w.writerows(rows)
 return call(f.getvalue().encode(),tick,origin,ref)
class Tests(unittest.TestCase):
 def test_alignment_and_residual(self):
  status,r=run([("10","11","9.75","10.125"),("-1","-0.5","-1.5","-0.875")])
  self.assertEqual(status,0);a=r["chart"]
  self.assertEqual(a["cells_aligned"],6);self.assertEqual(a["cells_off_grid"],2)
  self.assertEqual(a["rows_all_aligned"],0);self.assertEqual(a["rows_off_grid"],2)
  self.assertEqual(a["fields"]["close"]["half_tick_ties"],2)
  self.assertEqual(a["fields"]["close"]["max_abs_nearest_residual"],"0.125")
  self.assertEqual([x["nearest_residual"] for x in r["examples"]],["0.125","0.125"])
  self.assertEqual([x["nearest_index"] for x in r["examples"]],[40,-4])
  self.assertFalse(r["actual_market_price_verified"])
 def test_origin_and_negative(self):
  _,r=run([("0.05","0.15","-0.15","-0.10"),("-0.05","0.05","-0.15","0.00")],tick="0.1",origin="0.05")
  self.assertEqual(r["chart"]["cells_off_grid"],2)
  self.assertEqual([x["floor_residual"] for x in r["examples"]],["0.05","0.05"])
  self.assertEqual([x["nearest_residual"] for x in r["examples"]],["0.05","-0.05"])
 def test_exact_high_precision(self):
  _,r=run([("123456789123456789.000000000001","123456789123456789.000000000003","123456789123456789.000000000001","123456789123456789.000000000002")],tick="0.000000000002",origin="0.000000000001")
  self.assertEqual(r["chart"]["cells_off_grid"],1)
  self.assertEqual(r["examples"][0]["nearest_residual"],"0.000000000001")
 def test_reference_grid_comparison(self):
  _,r=run([("0","1","-1","0.125","0","1","-1","0.25")],extra=("raw_open","raw_high","raw_low","raw_close"),ref=("--reference-tick","0.25","--reference-origin","0"))
  self.assertEqual(r["chart"]["cells_off_grid"],1)
  self.assertEqual(r["reference"]["cells_off_grid"],0)
  self.assertEqual(r["grids"]["relation"],"same")
  self.assertEqual(r["paired_alignment"]["chart_only_off_grid"],1)
 def test_distinct_grid_relationships(self):
  extras=("raw_open","raw_high","raw_low","raw_close");rows=[("0","1","-1","0","0","1","-1","0")]
  for tick,origin,relation in [("0.5","0","reference_subset_of_chart"),("0.125","0","chart_subset_of_reference"),("0.5","0.125","disjoint"),("0.375","0.125","intersecting")]:
   with self.subTest(relation=relation):
    _,r=run(rows,extra=extras,ref=("--reference-tick",tick,"--reference-origin",origin))
    self.assertEqual(r["grids"]["relation"],relation)
 def test_reference_default_and_range(self):
  _,r=run([("1","0","2","1","0","1","-1","0")],extra=("raw_open","raw_high","raw_low","raw_close"))
  self.assertEqual(r["chart"]["rows_invalid_ohlc_range"],1)
  self.assertEqual(r["reference"]["rows_invalid_ohlc_range"],0)
  self.assertEqual(r["grids"]["relation"],"same")
 def test_independent_integer_oracle(self):
  def ds(i):return ("-" if i<0 else "")+str(abs(i)//100)+"."+str(abs(i)%100).zfill(2)
  # Fixed independent grid O=3 cents, T=14 cents; signed coordinates.
  vals=list(range(-90,91))
  rows=[tuple([ds(x)]*4) for x in vals]
  _,r=run(rows,tick="0.14",origin="0.03")
  expected=[x for x in vals if (x-3)%14==0]
  self.assertEqual(r["chart"]["rows_all_aligned"],len(expected))
  self.assertEqual(r["chart"]["cells_aligned"],len(expected)*4)
  self.assertEqual(r["examples_omitted"],(len(vals)-len(expected))*4-40)
  for start in range(0,len(vals),10):
   sample=vals[start:start+10]
   _,r=run([tuple([ds(x)]*4) for x in sample],tick="0.14",origin="0.03")
   self.assertEqual(r["examples_omitted"],0)
   self.assertEqual(len(r["examples"]),4*sum((x-3)%14!=0 for x in sample))
   for ex in r["examples"]:
    x=sample[ex["row"]-2]
    q,rem=divmod(x-3,14);nearest=q+(2*rem>14 or (2*rem==14 and q%2!=0))
    self.assertEqual(ex["nearest_index"],nearest)
    self.assertEqual(Fraction(ex["nearest_residual"]),Fraction(x-3-nearest*14,100))
    self.assertEqual(Fraction(ex["floor_residual"]),Fraction(rem,100))
 def test_refusals(self):
  data=b"open,high,low,close\n0,1,0,1\n"
  for bad in ["0","-1","NaN","1e-3","0.0000000000001"]:
   self.assertEqual(call(data,tick=bad)[0],2)
  for d,error in [(b"open,high,low,close\n0,1,,1\n","price"),(b"open,high,low,close\n0,1,0,1e3\n","price"),(b"open,high,low,close\n","empty"),(b"open,high,low,close,raw_open\n","headers"),(b"open,open,low,close\n","headers"),(b"open,high,low,close\n0,1,0\n","row_width"),(b"\xff","encoding")]:
   status,r=call(d);self.assertEqual((status,r["error"]),(2,error))
  self.assertEqual(call(data,ref=("--reference-tick","1","--reference-origin","0"))[0],2)
  self.assertEqual(call(data,ref=("--reference-tick","1",))[0],2)
 def test_sample_replay(self):
  status,r=call((HERE/"synthetic_grid.csv").read_bytes(),tick="0.1",origin="0.05")
  self.assertEqual(status,0);self.assertEqual(r,json.loads((HERE/"expected_grid.json").read_text()))
 def test_bounds(self):
  self.assertEqual(call(b"x"*1048577)[0],2)
  d=b"open,high,low,close\n"+b"0,1,0,1\n"*10000
  self.assertEqual(call(d)[1]["chart"]["rows"],10000)
  self.assertEqual(call(d+b"0,1,0,1\n")[1]["error"],"row_limit")
if __name__=="__main__":unittest.main()
