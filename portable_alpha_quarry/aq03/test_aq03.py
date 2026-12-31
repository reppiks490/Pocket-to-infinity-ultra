import json,pathlib,subprocess,sys,unittest
SCRIPT=pathlib.Path(__file__).resolve().parent/"arxiv_id.py"
def run(raw):
    p=subprocess.run([sys.executable,"-I","-B",str(SCRIPT)],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
    assert not p.stderr,p.stderr
    return p.returncode,json.loads(p.stdout)
class Tests(unittest.TestCase):
    def test_fixture_rows(self):
        f=json.loads(SCRIPT.with_name("cases.json").read_text())
        code,result=run(json.dumps([r[0] for r in f]).encode())
        self.assertEqual(code,0)
        self.assertEqual(len(f),len(result))
        for row,actual in zip(f,result):
            for k,v in row[1].items():
                self.assertEqual(actual[k],v,row)
    def test_every_month_and_width(self):
        rows=[]; expect=[]
        for year in range(2007,2100):
            for month in range(0,14):
                for seq in ("0000","0001","00000","00001"):
                    rows.append(f"{year%100:02}{month:02}.{seq}")
                    expect.append(1<=month<=12 and (year,month)>=(2007,4) and int(seq)>0 and len(seq)==(4 if year<2015 else 5))
        for i in range(0,len(rows),500):
            code,result=run(json.dumps(rows[i:i+500]).encode())
            self.assertEqual(code,0)
            self.assertEqual([v["valid"] for v in result],expect[i:i+500])
    def test_bad_request(self):
        for raw in (b"\xff",b"{",b"NaN",b"[]"):
            self.assertEqual(run(raw),(2,{"error":"invalid_request"}))
    def test_limit(self):
        self.assertEqual(run(b" "*1048577),(2,{"error":"input_limit"}))
        self.assertEqual(run(json.dumps([""]*1001).encode()),(2,{"error":"input_limit"}))
        self.assertEqual(len(run(json.dumps(["1501.00001"]*1000).encode())[1]),1000)
if __name__=="__main__": unittest.main()
