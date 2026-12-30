import unittest
from catalog_admission import classify
from pocket_executor import digest, Refused
class TestCatalog(unittest.TestCase):
    def test_all_records_default_unbound(self):
        r=[{"name":"tool"+str(i)} for i in range(3484)]
        v=classify(r,{})
        self.assertEqual(v["counts"],{"DISCOVERY_ONLY":3484})
    def test_no_fake_execution(self):
        r={"name":"tool1"};b={"catalog_digest":digest(r),"route":"demo","state":"APPROVED_READ_ONLY"}
        receipt={"catalog_name":"tool1","catalog_digest":digest(r),"binding_digest":digest(b),"status":"EXECUTED","evidence_grade":"observed_public_read","result_sha256":"a"*64,"fixture":True}
        self.assertEqual(classify([r],{"tool1":b},[receipt])["counts"],{"BOUND_UNVERIFIED":1})
    def test_exact_receipt(self):
        r={"name":"tool1"};b={"catalog_digest":digest(r),"route":"demo","state":"APPROVED_READ_ONLY"}
        receipt={"catalog_name":"tool1","catalog_digest":digest(r),"binding_digest":digest(b),"status":"EXECUTED","evidence_grade":"observed_public_read","result_sha256":"a"*64,"fixture":False}
        self.assertEqual(classify([r],{"tool1":b},[receipt])["counts"],{"EXECUTED_VERIFIED":1})
        self.assertEqual(classify([{"name":"tool1","changed":True}],{"tool1":b},[receipt])["counts"],{"STALE_BINDING":1})
    def test_conflict(self):
        with self.assertRaises(Refused):classify([{"name":"tool1","v":1},{"name":"tool1","v":2}],{})
if __name__=="__main__":unittest.main()
