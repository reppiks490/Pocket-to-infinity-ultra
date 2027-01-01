"""Only explicitly observed well-typed stage payloads support comparisons."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import registry_route_metadata as m

class StageContract(unittest.TestCase):
    def test_contradictory_or_unknown_status_refuses_before_comparison(self):
        for method,data in ((m.compare_metadata,{1:(b"a"*32,)*4}),
                            (m.compare_reference_metadata,{1:(b"a"*32,)*2}),
                            (m.compare_reference_membership,{1})):
            for bad in (("READ_REFUSED",data),("OBSERVED",None),("FUTURE_STATUS",data)):
                with self.subTest(method=method.__name__,bad=bad[0]),self.assertRaises(m.structure.AuditRefusal):
                    method([("OBSERVED",data),bad])
    def test_malformed_metadata_digest_shape_never_certifies(self):
        good={1:(b"a"*32,)*4}
        for bad in ({True:(b"a"*32,)*4},{1:(b"a",)*4},{1:(b"a"*32,)*3},{1:[b"a"*32]*4}):
            with self.subTest(case=type(next(iter(bad.values()))).__name__),self.assertRaises(m.structure.AuditRefusal):
                m.compare_metadata([("OBSERVED",good),("OBSERVED",bad)])
        for bad in ({True},{-1},{1.0},[1]):
            with self.subTest(case=repr(bad)),self.assertRaises(m.structure.AuditRefusal):
                m.compare_reference_membership([("OBSERVED",{1}),("OBSERVED",bad)])
    def test_invalid_stage_count_and_observed_empty_positive(self):
        for bad in ([],[("OBSERVED",{})],[("OBSERVED",{})]*9):
            with self.assertRaises(m.structure.AuditRefusal):m.compare_metadata(bad)
        result=m.compare_metadata([("OBSERVED",{}),("OBSERVED",{})])
        self.assertEqual(result["status"],"OBSERVED_METADATA_UNCHANGED")
        self.assertEqual(result["endpoint_restored_after_change_ids"],0)
        result=m.compare_reference_membership([("OBSERVED",set()),("READ_REFUSED",None)])
        self.assertEqual(result["status"],"UNVERIFIED")
        self.assertIsNone(result["endpoint_restored_membership_ids"])
if __name__=="__main__":unittest.main()
