import json,subprocess,sys,unittest,xml.etree.ElementTree as E,copy
if len(sys.argv)==3: R,M=sys.argv[1:];sys.argv=sys.argv[:1]
else:
 from pathlib import Path
 P=Path(__file__).parent; R=(P/"matrix_report.py").read_text();M=(P/"aq08_multi_pinned.py").read_text()
def run(src,x,raw=False):
 p=subprocess.run([sys.executable,"-I","-B","-c",src],input=x if raw else json.dumps(x).encode(),capture_output=True,timeout=5)
 assert not p.stderr,p.stderr
 return p.returncode,json.loads(p.stdout)
def source():
 z=[0]*7;L=[1,0,0,0,0,0,0];T=[0,0,1,0,0,0,0]
 return {"inputs":[{"name":"a","dimension":L},{"name":"b","dimension":T}],
 "outputs":[{"name":"length","dimension":L,"sensitivities":[{"value":"1","dimension":z},{"value":"0","dimension":[1,0,-1,0,0,0,0]}]},{"name":"time","dimension":T,"sensitivities":[{"value":"0","dimension":[-1,0,1,0,0,0,0]},{"value":"1","dimension":z}]},{"name":"zero","dimension":z,"sensitivities":[{"value":"0","dimension":[-1,0,0,0,0,0,0]},{"value":"0","dimension":[0,0,-1,0,0,0,0]}]}],"covariance":[["4","-1"],["-1","9"]]}
def fixture():
 rc,r=run(M,source());assert rc==0;return {"title":"Reference <matrix> & review","receipt":r}
class Controls(unittest.TestCase):
 def test_actual_aq08(self):
  rc,o=run(R,fixture());self.assertEqual(rc,0)
  self.assertEqual(o["matrix"][0][1]["value"],"-1/1")
  self.assertEqual(o["matrix"][0][1]["dimension"],[1,0,1,0,0,0,0])
  self.assertEqual(o["matrix"][2][2]["sign"],"zero")
  self.assertTrue(o["matrix"][0][0]["diagonal"])
  self.assertIn("Reference &lt;matrix&gt; &amp; review",o["html"]);self.assertIn("<table>",o["html"]);self.assertIn("-1/1",o["text"])
 def test_coordinate_oracle(self):
  rc,o=run(R,fixture());root=E.fromstring(o["svg"]);ns={"s":"http://www.w3.org/2000/svg"}
  groups=[g for g in root.findall("s:g",ns) if "data-row" in g.attrib]
  self.assertEqual(len(groups),9)
  for g in groups:
   i,j=int(g.attrib["data-row"]),int(g.attrib["data-col"]);cell=g.find("s:rect",ns)
   self.assertEqual((int(cell.attrib["x"]),int(cell.attrib["y"])),(88+112*j,76+72*i))
   self.assertIn(o["matrix"][i][j]["value"],g.find("s:title",ns).text)
 def test_refusals(self):
  cases=[]
  for k,v in [("covariance_exact",[[1]]),("covariance_dimensions",[]),("output_names",["length","length","zero"]),("output_dimensions",[[0]*7]*3),("input_covariance_psd",False),("output_covariance_rank",8)]:
   x=fixture();x["receipt"][k]=v;cases.append(x)
  x=fixture();x["receipt"]["covariance_exact"][0][1]="1/1";cases.append(x)
  x=fixture();x["receipt"]["covariance_exact"][0][0]="-4/1";cases.append(x)
  x=fixture();x["receipt"]["covariance_exact"][0][0]="4/0";cases.append(x)
  x=fixture();x["receipt"]["covariance_exact"][0][0]="8/2";cases.append(x)
  x=fixture();x["title"]="\x00";cases.append(x)
  for x in cases:
   rc,o=run(R,x);self.assertEqual(rc,2);self.assertIn("error",o)
 def test_exact_fraction(self):
  r=fixture();r["receipt"]["covariance_exact"][0][1]=r["receipt"]["covariance_exact"][1][0]="-1/50"
  rc,o=run(R,r);self.assertEqual(rc,0);self.assertEqual(o["matrix"][1][0]["value"],"-1/50")
 def test_all_bounds(self):
  z=[0]*7;n=8;x={"inputs":[{"name":"i"+str(i),"dimension":z} for i in range(n)],"outputs":[{"name":"o"+str(j),"dimension":z,"sensitivities":[{"value":str(int(i==j)),"dimension":z} for i in range(n)]} for j in range(n)],"covariance":[[str(int(i==j)) for j in range(n)] for i in range(n)]}
  rc,r=run(M,x);self.assertEqual(rc,0);rc,o=run(R,{"title":"Boundary matrix","receipt":r});self.assertEqual(rc,0);self.assertEqual(sum(map(len,o["matrix"])),64)
  self.assertEqual(run(R,b' '*131073,True)[0],2)
 def test_duplicate_nonfinite(self):
  self.assertEqual(run(R,b'{"title":"a","title":"b"}',True)[0],2)
  self.assertEqual(run(R,b'{"title":NaN}',True)[0],2)
if __name__=="__main__":unittest.main()
