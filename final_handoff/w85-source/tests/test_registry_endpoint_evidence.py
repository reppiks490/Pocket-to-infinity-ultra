"""Unknown endpoint snapshots cannot certify zero restorations."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import registry_route_metadata as r

def stages_for(width,missing_at):
    old={1:tuple(b"a"*32 for _ in range(width))}
    revised={1:tuple(b"b"*32 for _ in range(width)),2:tuple(b"a"*32 for _ in range(width))}
    stages=[("OBSERVED",old),("OBSERVED",revised),("OBSERVED",old)]
    stages[missing_at]=("READ_REFUSED",None)
    return stages
class EndpointEvidence(unittest.TestCase):
    def test_route_and_reference_metadata_unknown_first_or_last(self):
        for method,width in ((r.compare_metadata,4),(r.compare_reference_metadata,2)):
            for missing in (0,2):
                with self.subTest(method=method.__name__,missing=missing):
                    result=method(stages_for(width,missing))
                    self.assertIsNone(result["endpoint_restored_after_change_ids"])
                    self.assertEqual(result["endpoint_observation_status"],"UNVERIFIED")
                    self.assertIsNone(result["nonadjacent_metadata"]["endpoint_restored_after_change_ids"])
                    self.assertIsNone(result["nonadjacent_route_membership"]["endpoint_restored_membership_ids"])
                    self.assertEqual(result["changed_observed_transitions"],1)
    def test_reference_membership_unknown_endpoint(self):
        for stages in ([("READ_REFUSED",None),("OBSERVED",{1,2}),("OBSERVED",{1})],
                       [("OBSERVED",{1}),("OBSERVED",{1,2}),("READ_REFUSED",None)]):
            with self.subTest(stages=stages):
                h=r.compare_reference_membership(stages)
                self.assertIsNone(h["endpoint_restored_membership_ids"])
                self.assertEqual(h["endpoint_observation_status"],"UNVERIFIED")
                self.assertEqual(h["changed_adjacent_observations"],1)
    def test_observed_endpoint_positive_and_verified_zero(self):
        rows={1:(b"a"*32,)*4};changed={1:(b"b"*32,)*4}
        h=r.compare_metadata([("OBSERVED",rows),("OBSERVED",changed),("OBSERVED",rows)])
        self.assertEqual(h["endpoint_observation_status"],"OBSERVED")
        self.assertEqual(h["endpoint_restored_after_change_ids"],1)
        h=r.compare_metadata([("OBSERVED",rows),("READ_REFUSED",None),("OBSERVED",rows)])
        self.assertEqual(h["endpoint_observation_status"],"OBSERVED")
        self.assertEqual(h["endpoint_restored_after_change_ids"],0)
        self.assertEqual(h["nonadjacent_metadata"]["endpoint_restored_after_change_ids"],0)
        self.assertFalse(h["nonadjacent_metadata"]["intervening_values_inferred"])
        m=r.compare_reference_membership([("OBSERVED",{1}),("OBSERVED",{1,2}),("OBSERVED",{1})])
        self.assertEqual(m["endpoint_observation_status"],"OBSERVED")
        self.assertEqual(m["endpoint_restored_membership_ids"],1)
if __name__=="__main__":unittest.main()
