"""Independent exact CSV-restoration to static report composition, no browser."""
from pathlib import Path
import csv,hashlib,io,json,subprocess,sys
from html.parser import HTMLParser
from interval_coverage_csv import export_csv,restore_csv
from depth_coverage import coverage
PIN={"interval_coverage_csv.py":"8d08a703c30bea978f0d8bb143bf7ccdfca080f06c74763006508c9f16dcb224","render_coverage.mjs":"7d08dbc1e3ee0b86656d497202a06946a0e26b682b3caf9ae82500f88fe28945"}
def sha(b):return hashlib.sha256(b).hexdigest()
root=Path(__file__).resolve().parent
for n,v in PIN.items():assert sha((root/n).read_bytes())==v
class Rows(HTMLParser):
    def __init__(self):super().__init__();self.rows=[];self.row=None;self.cell=None
    def handle_starttag(self,t,a):
        if t in ("script","iframe","object","embed","form"):raise AssertionError("active content")
        if t=="tr" and dict(a).get("class"):self.row=[]
        if t=="td" and self.row is not None:self.cell=""
    def handle_data(self,d):
        if self.cell is not None:self.cell+=d
    def handle_endtag(self,t):
        if t=="td" and self.cell is not None:self.row.append(self.cell);self.cell=None
        if t=="tr" and self.row is not None:self.rows.append(self.row);self.row=None
def test(a,name):
    s=export_csv(a);restored=restore_csv(s);r=coverage(restored)
    raw=json.dumps(r,sort_keys=True,ensure_ascii=False).encode()
    code='import {renderCoverage} from "./render_coverage.mjs"; import {readFileSync} from "node:fs"; process.stdout.write(renderCoverage(JSON.parse(readFileSync(0,"utf8"))));'
    b=subprocess.run(["node","--input-type=module","-e",code],cwd=root,input=raw,capture_output=True,check=True).stdout
    parsed=Rows();parsed.feed(b.decode())
    labels={"s:unsampled_gap":"Unsampled gap","s:reported_null":"Reported null","s:observed_zero":"Observed zero","s:observed_positive":"Observed positive"}
    expected=[]
    for row in csv.reader(io.StringIO(s,newline="")):
        if row[0]!="s:segment":continue
        st,en=int(row[3][2:]),int(row[4][2:])
        expected.append([str(st),str(en),str(en-st),labels[row[5]],*(("—" if v=="n:" else v[2:]) for v in row[6:])])
    assert parsed.rows==expected
    tampered=json.loads(raw);tampered["coverage"]["observed"]="99"
    bad=subprocess.run(["node","--input-type=module","-e",code],cwd=root,input=json.dumps(tampered).encode(),capture_output=True)
    assert bad.returncode!=0
    return {"id":name,"csv_sha256":sha(s.encode()),"receipt_sha256":sha(raw),"html_sha256":sha(b),"html_bytes":len(b),"rows":len(expected),"cells":len(expected)*8,"tampered_fraction_refused":True}
if __name__=="__main__":
    example=json.loads((root/"example.json").read_text())
    rows=[{"id":"I"+str(i),"series":"Synthetic","start":2*i+1,"end":2*i+2,"unit":"in" if i%4==0 else "mm","depth":None if i%2 else "999999999.999999"} for i in range(1024)]
    maximum={"start_second":0,"end_second":2049,"series":"Synthetic","intervals":rows}
    print(json.dumps({"source_pins":PIN,"cases":[test(example,"worked"),test(maximum,"max-2049")],"runtime_python":sys.version.split()[0],"runtime_node":subprocess.check_output(["node","--version"],text=True).strip(),"scope":"Actual isolated Python/Node data-to-static HTML only; no viewport, browser, print or installed host."},indent=2,sort_keys=True))
