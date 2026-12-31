import hashlib,json,pathlib,subprocess,sys,unittest
SCRIPT=pathlib.Path(__file__).resolve().parent/"csvqa.py"
def run(data,*args):
    r=subprocess.run([sys.executable,"-I","-B",str(SCRIPT),*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
    return r.returncode,[json.loads(x) for x in r.stdout.splitlines()]
def fingerprint(rows):
    raw=b""
    for row in rows:
        b=json.dumps(row,ensure_ascii=True,separators=(",",":")).encode()
        raw+=len(b).to_bytes(8,"big")+b
    return hashlib.sha256(raw).hexdigest()
class QA(unittest.TestCase):
    def test_quality(self):
        data=b'name,val,x\r\n"a,b",1,4\r\n"multi\nline",NaN,inf\r\nshort,3\r\nempty,,2\r\nbad,1_2,-2.5e3\r\n'
        rc,events=run(data,"--numeric","val","--numeric","x","--chunk-rows","2")
        self.assertEqual(rc,0);s=events[-1]
        for k,v in {"rows":5,"width_mismatch":1,"numeric_cells":8,"missing":1,"nonfinite":2,"invalid_numeric":1,"chunks":3,"physical_lines_read":7,"bytes_read":len(data)}.items():
            self.assertEqual(s[k],v,k)
        self.assertEqual(events[0]["sha256"],fingerprint([["a,b","1","4"],["multi\nline","NaN","inf"]]))
        self.assertEqual(events[1]["sha256"],fingerprint([["short","3"],["empty","","2"]]))
        self.assertEqual(events[2]["sha256"],fingerprint([["bad","1_2","-2.5e3"]]))
        self.assertEqual(run(data,"--numeric","val","--numeric","x","--chunk-rows","2"),(rc,events))
        self.assertNotIn("multi",json.dumps(events))
    def test_parse_prefix(self):
        rc,e=run(b'a,b\n1,2\n"open,3\n',"--chunk-rows","1")
        self.assertEqual(rc,2);self.assertEqual(e[-1]["rows"],1);self.assertEqual(e[-1]["reason"],"csv_parse")
        self.assertEqual(e[-1]["parse_anomalies"],1);self.assertFalse(e[-1]["complete"])
    def test_encoding(self):
        rc,e=run(b'a\n1\n\xff\n')
        self.assertEqual((rc,e[-1]["rows"],e[-1]["encoding_anomalies"]),(2,1,1))
    def test_limits(self):
        for data in [b'a\n'+b'x'*65537+b'\n',b'a\n"'+(b'x'*60000+b'\n')*5+b'"\n']:
            rc,e=run(data)
            self.assertEqual((rc,e[-1]["limit_anomalies"],e[-1]["rows"]),(2,1,0))
    def test_header_refusal(self):
        for data,args in [(b'',()),(b'a,a\n',()),(b'a,\n',()),(b'a\n',("--numeric","b")),(b'a\n',("--numeric","a","--numeric","a"))]:
            rc,e=run(data,*args)
            self.assertEqual((rc,e[-1]["status"],e[-1]["rows"]),(2,"refused",0))
    def test_empty_data(self):
        rc,e=run(b'\xef\xbb\xbfa,b\n',"--numeric","a")
        self.assertEqual((rc,e[-1]["rows"],e[-1]["chunks"]),(0,0,0))
    def test_order_and_chunking(self):
        d=b'a\n1\n2\n3\n'
        rc,e=run(d,"--chunk-rows","2")
        self.assertEqual([x["rows"] for x in e[:-1]],[2,1])
        self.assertNotEqual(e[0]["sha256"],run(b'a\n2\n1\n3\n',"--chunk-rows","2")[1][0]["sha256"])
if __name__=="__main__":unittest.main()
