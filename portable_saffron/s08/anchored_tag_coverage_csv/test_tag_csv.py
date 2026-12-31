import unittest,hashlib,csv,io
from tag_coverage_csv import export_csv,verify_csv
def note(i,body,claims):
    return {"id":i,"text":body,"sha256":hashlib.sha256(body.encode()).hexdigest(),"tags":[{"tag":t,"start":s,"end":e,"quote":body[s:e]} for t,s,e in claims]}
def grid(s):return list(csv.reader(io.StringIO(s,newline=""),strict=True))
class CSVTest(unittest.TestCase):
    def test_literal(self):
        tags=['=sum(1,2)','"A", café','cafe\u0301','🐸']
        a={"notes":[note("A","abcd",[(t,i,i+1) for i,t in enumerate(tags)]),note("B"," ",[])]}
        out=export_csv(a);rows=grid(out);cols=rows[0]
        matrix=[r for r in rows[1:] if r[0]=="s:cell"]
        self.assertEqual(len(matrix),8)
        self.assertEqual({r[2] for r in matrix},{"s:"+t for t in tags})
        self.assertTrue(all(r[cols.index("anchor_count")]=="i:1" for r in matrix if r[1]=="s:A"))
        self.assertTrue(all(r[cols.index("anchor_count")]=="i:0" for r in matrix if r[1]=="s:B"))
        self.assertEqual(verify_csv(a,out),True)
        self.assertEqual(export_csv({"notes":list(reversed(a["notes"]))}),out)
        self.assertNotIn("\n",out.replace("\r\n",""))
    def test_max_and_empty(self):
        notes=[note("N"+str(i).zfill(2),"abcd",[(f"T{(i*4+j)%64:02}",j,j+1) for j in range(4)]) for i in range(64)]
        out=export_csv({"notes":notes});r=grid(out)
        self.assertEqual(sum(x[0]=="s:cell" for x in r[1:]),4096)
        self.assertTrue(verify_csv({"notes":notes},out))
        self.assertEqual(sum(x[0]=="s:cell" for x in grid(export_csv({"notes":[note("A","",[])]}))[1:]),0)
    def test_refuse(self):
        a={"notes":[note("A","abcd",[("tag",0,1)]),note("B","",[])]};out=export_csv(a)
        for s in (out.replace("s:tag","s:changed"),out.replace("\r\n","\n"),out+"\r\n"):
            with self.assertRaises(ValueError):verify_csv(a,s)
        bad=note("A","abc",[("tag",0,1)]);bad["tags"][0]["quote"]="b"
        with self.assertRaises(ValueError):export_csv({"notes":[bad]})
if __name__=="__main__":unittest.main()
