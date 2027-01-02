"""Bound emitted descriptor rows while preserving exact ranked prefixes and pins."""
import random,unittest
from unittest.mock import patch
import pocket

class LocalTopK(unittest.TestCase):
    def run_rows(self,tools,query,limit=None):
        with patch.object(pocket.core,'manifest',return_value={'tools':tools,'digest':'a'*64}):
            return pocket.local_rows(query,limit=limit)
    def test_ranked_prefix_matches_unbounded(self):
        rng=random.Random(7201)
        tools=[{'id':'ultra.'+rng.choice(['vector.matrix','vector','matrix','other'])+'.'+str(i),'title':rng.choice(['Vector Matrix','matrix','none'])} for i in range(1000)]
        rng.shuffle(tools)
        for q in ('','  ','vector matrix','ultra.vector','MATRIX','missing','vector '*30):
            with self.subTest(query=q):
                full=self.run_rows(tools,q)
                for k in (1,7,50,500):
                    self.assertEqual(self.run_rows(tools,q,k),full[:k])
    def test_entire_inventory_still_validated_when_limit_one(self):
        tools=[{'id':'ultra.a','title':'a'},{'id':'ultra.z','title':'z'},{'id':'ultra.z','title':'bad'}]
        with self.assertRaises(pocket.Refusal):self.run_rows(tools,'a',1)
    def test_bad_limit_does_not_read_manifest(self):
        for value in (True,0,501,1.5):
            with patch.object(pocket.core,'manifest') as manifest:
                with self.assertRaises(pocket.Refusal):pocket.local_rows('a',limit=value)
                manifest.assert_not_called()
