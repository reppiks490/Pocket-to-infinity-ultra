import unittest
from pocket_executor import Executor,Route,digest,Refused
from mcp_dispatch import ApprovedMCPAdapter,Grant
from catalog_admission import classify
class ScaleTests(unittest.TestCase):
 def test_20000_binding_dispatch_with_lazy_pages(self):
    n,m=8,2500
    bindings={};seen=set()
    schema={"type":"object","properties":{"x":{"type":"integer"}},"required":["x"]}
    sh=digest(schema)
    for p in range(n):
        ident=f"provider_scale_fixture{p}"
        definitions=[{"name":f"t{i}","inputSchema":schema} for i in range(m)]
        def invoke(name,a,provider=ident):seen.add((provider,name));return {"structuredContent":{"provider":provider,"name":name,"x":a["x"]}}
        a=ApprovedMCPAdapter(ident,lambda ds=definitions:ds,invoke)
        bindings.update(a.bind([Grant(f"{ident}.t{i}",ident,f"t{i}",sh,True) for i in range(m)]))
    e=Executor(approved_bindings=bindings)
    page=e.list_page("provider_scale_fixture",0,100)
    self.assertEqual(len(page["routes"]),100);self.assertEqual(page["total"],20000);self.assertEqual(page["next_offset"],100)
    end=e.list_page("provider_scale_fixture",19990,100)
    self.assertEqual(len(end["routes"]),10);self.assertIsNone(end["next_offset"])
    with self.assertRaises(Refused):e.list_page("",0,10000)
    for p in range(n):
        for i in range(m):
            r=e.run(f"provider_scale_fixture{p}.t{i}",{"x":i},"execute")
            self.assertEqual(r["status"],"EXECUTED")
            self.assertEqual(r["result"]["structuredContent"],{"provider":f"provider_scale_fixture{p}","name":f"t{i}","x":i})
    self.assertEqual(len(seen),20000)
 def test_20000_receipt_index_without_false_promotions(self):
    rows=[{"name":f"t{i}"} for i in range(20000)]
    bindings={r["name"]:{"catalog_digest":digest(r),"route":r["name"],"state":"APPROVED_READ_ONLY"} for r in rows}
    receipts=[{"catalog_name":r["name"],"catalog_digest":digest(r),"binding_digest":digest(bindings[r["name"]]),"status":"EXECUTED","evidence_grade":"local_compute","fixture":True,"result_sha256":"a"*64} for r in rows]
    out=classify(rows,bindings,receipts)
    self.assertEqual(out["counts"],{"BOUND_UNVERIFIED":20000})
if __name__=="__main__":unittest.main()
