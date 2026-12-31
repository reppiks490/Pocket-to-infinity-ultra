import json,pathlib,subprocess,sys,unittest
from fractions import Fraction
HERE=pathlib.Path(__file__).resolve().parent
def call(data):
 p=subprocess.run([sys.executable,"-I","-B",str(HERE/"media_timing.py")],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
 return p.returncode,json.loads(p.stdout)
def run(items,rate="30000/1001",unit="seconds",rounding="nearest_even"):
 return call(json.dumps({"rate":rate,"unit":unit,"rounding":rounding,"segments":[{"id":str(i),"start":a,"end":b} for i,(a,b) in enumerate(items)]}).encode())
class Tests(unittest.TestCase):
 def test_fractional_frames_to_time(self):
  c,r=run([("0","30000"),("30000","60000")],unit="frames")
  self.assertEqual(c,0);self.assertEqual(r["segments"][0]["end_seconds"],"1001")
  self.assertEqual(r["segments"][1]["end_seconds"],"2002")
  self.assertEqual(r["summary"]["duration_rounding_drift_frames"],"0")
  self.assertEqual(r["segments"][0]["end_residual_seconds"],"0")
 def test_drift_independent_durations(self):
  c,r=run([("0","1"),("1","2"),("2","3"),("3","4"),("4","5"),("5","6"),("6","7"),("7","8"),("8","9"),("9","10"),("10","11"),("11","12"),("12","13"),("13","14"),("14","15"),("15","16"),("16","17"),("17","18")])
  self.assertEqual(c,0);s=r["summary"]
  self.assertEqual(s["independent_duration_frames"],540)
  self.assertEqual(s["aggregate_quantized_frames"],539)
  self.assertEqual(s["independent_vs_aggregate_frames"],1)
  self.assertEqual(s["duration_rounding_drift_frames"],"540/1001")
  self.assertEqual(s["duration_rounding_drift_seconds"],"9/500")
  self.assertEqual(s["endpoint_rounding_drift_seconds"],"-461/30000")
  self.assertEqual(s["endpoint_duration_frames"],539)
 def test_ties_signed(self):
  c,r=run([("-0.5","1.5"),("2.5","3.5")],rate="1")
  self.assertEqual(c,0);self.assertEqual([(x["start_frame"],x["end_frame"]) for x in r["segments"]],[(0,2),(2,4)])
  self.assertEqual(r["segments"][0]["start_residual_seconds"],"1/2")
  self.assertEqual(r["source_timeline"]["negative_start_or_end_count"],1)
 def test_floor_ceil(self):
  for mode,expected in [("floor",(-2,1)),("ceil",(-1,2))]:
   _,r=run([("-1.25","1.25")],rate="1",rounding=mode)
   self.assertEqual((r["segments"][0]["start_frame"],r["segments"][0]["end_frame"]),expected)
 def test_overlap_gap_order_negative(self):
  _,r=run([("2","4"),("0","3"),("5","6"),("-2","-1"),("7","6"),("6","6")],rate="1")
  t=r["source_timeline"];self.assertEqual(t["nonmonotonic_start_transitions"],3)
  self.assertEqual(t["reversed_count"],1);self.assertEqual(t["zero_count"],1)
  self.assertEqual(t["negative_start_or_end_count"],1)
  self.assertEqual(t["overlap_excess"],"1");self.assertEqual(t["union_covered"],"6")
  self.assertEqual(t["uncovered_gap"],"2");self.assertEqual(t["gap_count"],2)
 def test_nested_overlap(self):
  _,r=run([("0","10"),("1","2"),("3","4"),("11","12")],rate="1")
  t=r["source_timeline"];self.assertEqual((t["union_covered"],t["overlap_excess"],t["gap_count"]),("11","2",1))
 def test_collapsed_and_new_gap(self):
  _,r=run([("0","0.1"),("0.49","0.51")],rate="1")
  self.assertEqual(r["summary"]["positive_segments_collapsed"],1)
  self.assertEqual(r["quantized_timeline"]["zero_count"],1)
  self.assertEqual(r["segments"][1]["start_frame"],0);self.assertEqual(r["segments"][1]["end_frame"],1)
 def test_independent_oracle(self):
  # independent integer quotient nearest-even oracle, varied signs and fractional rates
  vals=[(str(i)+"/7",str(i+2)+"/7") for i in range(-60,61)]
  c,r=run(vals)
  self.assertEqual(c,0)
  for i,x in enumerate(r["segments"],-60):
   for f,key in [(i,"start"),(i+2,"end")]:
    p=f*30000;q=7007;a,rem=divmod(p,q)
    expect=a+(2*rem>q or (2*rem==q and a%2!=0))
    self.assertEqual(x[key+"_frame"],expect)
    self.assertEqual(Fraction(x[key+"_residual_seconds"]),Fraction(expect*1001,30000)-Fraction(f,7))
 def test_independent_union_oracle(self):
  intervals=[(-9,-3),(-5,1),(2,4),(3,6),(6,6),(8,2),(7,8),(1,1)]
  _,r=run([(str(a),str(b)) for a,b in intervals],unit="frames",rate="5")
  covers={i:sum(a<=i<b for a,b in intervals) for i in range(-9,8)}
  oracle_union=sum(x>0 for x in covers.values())
  oracle_overlap=sum(max(0,x-1) for x in covers.values())
  oracle_gap=sum(x==0 for x in covers.values())
  timeline=r["quantized_timeline"]
  self.assertEqual((int(timeline["union_covered"]),int(timeline["overlap_excess"]),int(timeline["uncovered_gap"])),(oracle_union,oracle_overlap,oracle_gap))
  self.assertEqual(r["summary"]["union_coverage_change_seconds"],"0")
 def test_arithmetic_limit(self):
  # 360 pairwise coprime denominators near 1 million force an aggregate
  # denominator larger than the documented bit budget.
  from math import isqrt
  primes=[]
  n=1_000_001
  while len(primes)<360:
   if all(n%d for d in range(3,isqrt(n)+1,2)):primes.append(n)
   n+=2
  status,r=run([("0","1/"+str(p)) for p in primes],rate="1")
  self.assertEqual((status,r["error"]),(2,"arithmetic_limit"))
 def test_refusals(self):
  base={"rate":"24","unit":"seconds","rounding":"nearest_even","segments":[{"id":"a","start":"0","end":"1"}]}
  bad=[dict(base,rate="0"),dict(base,rate="1/0"),dict(base,unit="days"),dict(base,rounding="random"),dict(base,segments=[]),dict(base,segments=[{"id":"a","start":0.1,"end":"1"}]),dict(base,segments=[{"id":"a","start":"NaN","end":"1"}]),dict(base,segments=[base["segments"][0]]*2),dict(base,unit="frames",segments=[{"id":"a","start":"1/2","end":"1"}]),dict(base,other=1)]
  for row in bad:
   with self.subTest(row=row):self.assertEqual(call(json.dumps(row).encode())[0],2)
  for raw in [b'{',b'null',b'{"rate":"1","rate":"2"}',b'\xff',b' '*1048577]:
   with self.subTest(raw=raw[:40]):self.assertEqual(call(raw)[0],2)
 def test_sample_replay(self):
  status,result=call((HERE/"synthetic_timeline.json").read_bytes())
  self.assertEqual(status,0)
  self.assertEqual(result,json.loads((HERE/"expected_timeline.json").read_text()))
 def test_row_limit(self):
  self.assertEqual(run([("0","1")]*500)[0],0)
  self.assertEqual(run([("0","1")]*501)[0],2)
if __name__=="__main__":unittest.main()
