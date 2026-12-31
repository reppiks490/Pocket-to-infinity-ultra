import csv,io,json,pathlib,subprocess,sys,unittest,tempfile,shutil
from fractions import Fraction
HERE=pathlib.Path(__file__).resolve().parent
def call(data,threshold=None,unit="seconds"):
 args=[sys.executable,"-I","-B",str(HERE/"reversal_shape.py"),"--timestamp-unit",unit]
 if threshold is not None:args+=["--reversal-points",threshold]
 p=subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8)
 return p.returncode,json.loads(p.stdout)
def run(rows,threshold=None,unit="seconds"):
 out=io.StringIO(newline="");w=csv.writer(out);w.writerow(["time","open","high","low","close"]);w.writerows(rows)
 return call(out.getvalue().encode(),threshold,unit)
def legs(points,times=None):
 return [(i if times is None else times[i],a,max(a,b),min(a,b),b) for i,(a,b) in enumerate(zip(points,points[1:]))]
class Tests(unittest.TestCase):
 def test_candidate_and_excluded_origin_assertion(self):
  c,r=run(legs([10,14,11,16,12,18],times=[0,1,1,4,9]))
  self.assertEqual(c,0);self.assertEqual(r["classification"],"connected_alternating_variable_body_candidate")
  k=r["shape"];self.assertEqual((k["adjacent_open_matches"],k["direction_reversals"],k["distinct_nonzero_body_sizes"]),(4,4,4))
  self.assertEqual(k["endpoint_envelope_rows"],5)
  self.assertEqual(r["timestamp_context"]["duplicate_observations"],1)
  self.assertFalse(r["origin_verified"]);self.assertFalse(r["raw_tape_reconstructed"])
 def test_regular_spacing_not_disproof(self):
  _,r=run(legs([10,14,11,16,12,18]))
  self.assertEqual(r["classification"],"connected_alternating_variable_body_candidate")
  self.assertTrue(r["timestamp_context"]["regular"])
  self.assertEqual(r["baseline_classification"],"regular_timestamp_ohlc_shape")
 def test_threshold_compatible_terminal_short(self):
  _,r=run(legs([10,14,11,16,12,13]),"3")
  self.assertEqual(r["classification"],"connected_alternating_variable_body_candidate")
  t=r["threshold"];self.assertEqual((t["interior_tested"],t["interior_meets"],t["interior_below"]),(3,3,0))
  self.assertTrue(t["terminal_below"]);self.assertTrue(t["interior_consistent"])
  self.assertFalse(t["settings_verified"])
 def test_threshold_violation(self):
  _,r=run(legs([10,14,12,17,13,19]),"3")
  self.assertEqual(r["classification"],"connected_shape_threshold_inconsistent")
  self.assertEqual(r["threshold"]["interior_below_rows"],[3])
  self.assertFalse(r["threshold"]["interior_consistent"])
 def test_no_threshold_never_invent(self):
  _,r=run(legs([10,14,11,16,12,18]))
  self.assertIsNone(r["threshold"])
 def test_equal_body_and_connectivity_failure(self):
  _,r=run(legs([10,12,10,12,10,12]))
  self.assertEqual(r["classification"],"ambiguous")
  self.assertEqual(r["shape"]["distinct_nonzero_body_sizes"],1)
  rows=legs([10,14,11,16,12,18]);rows[2]=(2,12,16,12,16)
  _,r=run(rows);self.assertEqual(r["classification"],"ambiguous")
  self.assertLess(r["shape"]["adjacent_open_matches"],4)
 def test_direction_and_zero_and_order(self):
  for points in ([10,14,16,11,17,12],[10,14,14,11,16,12],[1,5,3,7,4]):
   _,r=run(legs(points));self.assertEqual(r["classification"],"ambiguous")
  _,r=run(legs([10,14,11,16,12,18],[0,1,0,2,3]))
  self.assertEqual(r["classification"],"ambiguous")
  self.assertEqual(r["timestamp_context"]["negative_transitions"],1)
 def test_decimal_threshold_oracle(self):
  # Integer-cent constructed contiguous runs; exact comparisons no float.
  points=[0,17,1,22,3,30,10,41,7,42,6]
  def ds(x):return str(x//100)+"."+str(x%100).zfill(2)
  # prices nonnegative here; magnitude exact reference integer cents.
  rows=[(i,ds(a),ds(max(a,b)),ds(min(a,b)),ds(b)) for i,(a,b) in enumerate(zip(points,points[1:]))]
  for cutoff in (15,19,25,40):
   _,r=run(rows,ds(cutoff));t=r["threshold"]
   mags=[abs(b-a) for a,b in zip(points,points[1:])]
   below=[i+2 for i,m in enumerate(mags) if 1<=i<len(mags)-1 and m<cutoff]
   self.assertEqual(t["interior_below_rows"],below)
   self.assertEqual(t["interior_meets"],len(mags)-2-len(below))
   self.assertEqual(t["terminal_below"],mags[-1]<cutoff)
   self.assertEqual(Fraction(r["shape"]["min_nonzero_body"]),Fraction(min(mags),100))
   self.assertEqual(Fraction(r["shape"]["max_nonzero_body"]),Fraction(max(mags),100))
 def test_wicks_are_diagnostic(self):
  rows=legs([10,14,11,16,12,18]);rows[1]=(1,14,15,10,11)
  _,r=run(rows)
  self.assertEqual(r["shape"]["endpoint_envelope_rows"],4)
  self.assertEqual(r["classification"],"connected_alternating_variable_body_candidate")
 def test_independent_long_signed_cent_oracle_and_example_cap(self):
  # Construct 101 legs independently from signed integer cents, alternating
  # start/end and body magnitudes. Deliberately large threshold yields capped diagnostics.
  p=-517
  rows=[];magnitudes=[]
  for i in range(101):
   m=(i%9)+1;new=p+(1 if i%2==0 else -1)*m
   def ds(v):return ("-" if v<0 else "")+str(abs(v)//100)+"."+str(abs(v)%100).zfill(2)
   rows.append((i,ds(p),ds(max(p,new)),ds(min(p,new)),ds(new)))
   magnitudes.append(m);p=new
  code,r=run(rows,"0.10")
  self.assertEqual(code,0);self.assertEqual(r["classification"],"connected_shape_threshold_inconsistent")
  self.assertEqual(r["shape"]["adjacent_open_matches"],100)
  self.assertEqual(r["shape"]["direction_reversals"],100)
  self.assertEqual(r["shape"]["distinct_nonzero_body_sizes"],len(set(magnitudes)))
  self.assertEqual(r["threshold"]["interior_below"],99)
  self.assertEqual(r["threshold"]["interior_below_rows"],list(range(3,43)))
  self.assertEqual(r["threshold"]["interior_below_rows_omitted"],59)
 def test_sample_replay(self):
  code,r=call((HERE/"synthetic_reversal.csv").read_bytes(),"3")
  self.assertEqual(code,0);self.assertEqual(r,json.loads((HERE/"expected_reversal.json").read_text()))
 def test_refusals(self):
  d=b"time,open,high,low,close\n0,1,2,1,2\n"
  for t in ["0","-1","NaN","1e2","0.0000000000001"]:
   self.assertEqual(call(d,t)[0],2)
  for data,e in [(b"time,open,high,low,close\n0,1,0,1,2\n","ohlc_range"),(b"time,open,high,low,close\nno,1,2,1,2\n","timestamp"),(b"time,open,high,low,close\n0,1,2,1,NaN\n","price"),(b"time,open,high,low,close\n0,1,2,1\n","row_width"),(b"\xff","encoding"),(b"x"*1048577,"input_limit")]:
   code,r=call(data);self.assertEqual((code,r["error"]),(2,e))
 def test_row_limit_and_pin(self):
  d=b"time,open,high,low,close\n"+b"0,1,2,1,2\n"*10000
  self.assertEqual(call(d)[1]["rows"],10000);self.assertEqual(call(d+b"0,1,2,1,2\n")[1]["error"],"row_limit")
  with tempfile.TemporaryDirectory() as tmp:
   tmp=pathlib.Path(tmp);shutil.copyfile(HERE/"reversal_shape.py",tmp/"reversal_shape.py")
   for changed in (False,True):
    if changed:(tmp/"chart_pinned.py").write_text("# inert altered module")
    p=subprocess.run([sys.executable,"-I","-B",str(tmp/"reversal_shape.py"),"--timestamp-unit","seconds"],input=b"time,open,high,low,close\n0,1,2,1,2\n",stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
    self.assertEqual((p.returncode,json.loads(p.stdout)),(2,{"error":"chart_pin"}))
if __name__=="__main__":unittest.main()
