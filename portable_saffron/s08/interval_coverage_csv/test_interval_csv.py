import unittest,csv,io
from interval_coverage_csv import export_csv,restore_csv
def row(i,s,e,d,u="mm"):
    return {"id":i,"series":"Synthetic","start":s,"end":e,"unit":u,"depth":d}
def req(rows,end=12):
    return {"start_second":0,"end_second":end,"series":"Synthetic","intervals":rows}
class CSVTest(unittest.TestCase):
    def test_mixed(self):
        a=req([row("C",7,10,"0.125","in"),row("A",1,3,"0"),row("B",3,5,None)])
        out=export_csv(a);rows=list(csv.reader(io.StringIO(out,newline="")))
        expected=[["s:segment","n:","n:","i:0","i:1","s:unsampled_gap","n:","n:","n:","n:"],["s:segment","n:","n:","i:1","i:3","s:observed_zero","s:A","s:mm","s:0","s:0"],["s:segment","n:","n:","i:3","i:5","s:reported_null","s:B","s:mm","n:","n:"],["s:segment","n:","n:","i:5","i:7","s:unsampled_gap","n:","n:","n:","n:"],["s:segment","n:","n:","i:7","i:10","s:observed_positive","s:C","s:in","s:0.125","s:127/40"],["s:segment","n:","n:","i:10","i:12","s:unsampled_gap","n:","n:","n:","n:"]]
        self.assertEqual(rows[-6:],expected)
        self.assertEqual(restore_csv(out),req(sorted(a["intervals"],key=lambda r:r["start"])))
        self.assertEqual(export_csv(req(list(reversed(a["intervals"])))),out)
        self.assertNotIn("\n",out.replace("\r\n",""))
        self.assertIn("s:5/12",out);self.assertIn("s:1/6",out)
    def test_empty_and_max(self):
        for a in [req([]),req([row("I"+str(i),2*i+1,2*i+2,None if i%2 else "0.000001","in" if i%4==0 else "mm") for i in range(1024)],2049)]:
            out=export_csv(a);self.assertEqual(restore_csv(out),a)
            self.assertEqual(export_csv(restore_csv(out)),out)
        self.assertEqual(sum(r[0]=="s:segment" for r in list(csv.reader(io.StringIO(out,newline="")))[1:]),2049)
    def test_refuse(self):
        a=req([row("A",1,3,"0"),row("B",3,5,None)])
        out=export_csv(a)
        wrong=[out.replace("s:observed_zero","s:reported_null"),out.replace("s:mm","s:cm"),out.replace("s:A","s:B"),out.replace("\r\n","\n"),out.replace("i:1","i:01",1),out+"\r\n",out.replace("s:0","s:=1+1",1)]
        for v in wrong:
            with self.assertRaises(ValueError):restore_csv(v)
        with self.assertRaises(ValueError):export_csv(req([row("A",0,3,"0"),row("B",2,5,None)]))
if __name__=="__main__":unittest.main()
