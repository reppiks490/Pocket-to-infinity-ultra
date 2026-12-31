import json, unittest
from pathlib import Path
from form_coverage import audit

def req():
    return {"fields":{"count":"integer","approved":"boolean","note":"text"},"rows":[
        {"id":"a","roles":{"count":"required","approved":"required","note":"optional"},"values":{"count":0,"approved":False,"note":""}},
        {"id":"b","roles":{"count":"required","approved":"not_applicable","note":"required"},"values":{"count":None,"approved":True,"note":" "}},
        {"id":"c","roles":{"count":"optional","approved":"required","note":"not_applicable"},"values":{"count":"0","note":None}},
        {"id":"d","roles":{"count":"not_applicable","approved":"optional","note":"optional"},"values":{}}
    ]}
class Tests(unittest.TestCase):
    def test_mixed(self):
        a=audit(req())
        self.assertEqual(a["summary"],{"required":5,"required_valid":2,"required_fraction":"2/5","optional":4,"not_applicable":3,"unexpected_nonblank":1,"complete_required_rows":1,"rows_with_required":3})
        self.assertEqual([x["required_fraction"] for x in a["rows"]],["1","0","0",None])
        self.assertEqual(a["fields"]["count"]["states"],{"absent":1,"null":1,"blank":0,"invalid":1,"valid":1})
        self.assertEqual(a["fields"]["approved"]["states"],{"absent":2,"null":0,"blank":0,"invalid":0,"valid":2})
        self.assertEqual(a["fields"]["note"]["states"],{"absent":1,"null":1,"blank":2,"invalid":0,"valid":0})
        self.assertEqual(a["rows"][1]["cells"][0]["state"],"valid")
        self.assertTrue(a["rows"][1]["cells"][0]["unexpected_nonblank"])
    def test_maximum_empty_reverse(self):
        a=req();a["rows"]=[dict(id=f"r{i:03}",roles={"count":"required","approved":"not_applicable","note":"optional"},values={"count":i}) for i in range(100)]
        b=audit(a);self.assertEqual(b["summary"]["required"],100);self.assertEqual(b["summary"]["required_fraction"],"1")
        a["rows"].reverse();self.assertEqual(audit(a),b)
        a["rows"]=[];self.assertIsNone(audit(a)["summary"]["required_fraction"])
    def test_refusals(self):
        cases=[]
        a=req();a["rows"][0]["roles"].pop("count");cases.append(a)
        a=req();a["rows"][0]["values"]["extra"]=1;cases.append(a)
        a=req();a["rows"][0]["roles"]["count"]="maybe";cases.append(a)
        a=req();a["rows"][1]["id"]="a";cases.append(a)
        a=req();a["fields"]["count"]="float";cases.append(a)
        a=req();a["rows"][0]["values"]["count"]=1.5;cases.append(a)
        for a in cases:
            with self.subTest(a=a),self.assertRaises(ValueError): audit(a)
if __name__=="__main__":unittest.main()
