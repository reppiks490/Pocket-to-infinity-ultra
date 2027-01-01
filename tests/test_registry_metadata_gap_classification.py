"""Categorize observed metadata gaps without claiming hidden transitions."""
import itertools
import unittest
import registry_route_metadata as m

class MetadataGapClassification(unittest.TestCase):
    def test_reobserved_changed_and_equal_gap_categories_are_disjoint_events(self):
        a={1:(b'a'*32,)*4}; b={1:(b'b'*32,)*4}
        for gap,category in [
            ([('OBSERVED',{})],'verified_absence_only'),
            ([('READ_REFUSED',None)],'unverified_only'),
            ([('OBSERVED',{}),('READ_REFUSED',None)],'mixed'),
        ]:
            for end,relation in [(a,'same'),(b,'changed')]:
                with self.subTest(category=category,relation=relation):
                    r=m.compare_metadata([('OBSERVED',a),*gap,('OBSERVED',end)])
                    got=r['nonadjacent_metadata']['gap_observation_counts']
                    expected={x:{'same':0,'changed':0} for x in ('verified_absence_only','unverified_only','mixed')}
                    expected[category][relation]=1
                    self.assertEqual(got,expected)
                    self.assertFalse(r['chronology_authenticated'])
                    self.assertFalse(r['nonadjacent_metadata']['intervening_values_inferred'])
    def test_reference_oracle_exhaustive_five_stages_two_ids(self):
        # U=unknown, A/B=distinct observed values, E=verified absence.
        vals={'A':(b'a'*32,)*2,'B':(b'b'*32,)*2}
        for symbols in itertools.product('UABE',repeat=5):
            rows=[('READ_REFUSED',None) if s=='U' else
                  ('OBSERVED',({1:vals[s]} if s in vals else {}) |
                   ({2:vals['A']} if s in 'BE' else {})) for s in symbols]
            expected={x:{'same':0,'changed':0} for x in ('verified_absence_only','unverified_only','mixed')}
            for idx in (1,2):
                seen=[(i,d[idx]) for i,(_,d) in enumerate(rows) if d is not None and idx in d]
                for (p,x),(q,y) in zip(seen,seen[1:]):
                    if q==p+1:continue
                    between=[d for _,d in rows[p+1:q]]
                    unknown=any(d is None for d in between)
                    absent=any(d is not None for d in between)
                    key='mixed' if unknown and absent else 'unverified_only' if unknown else 'verified_absence_only'
                    expected[key]['same' if x==y else 'changed']+=1
            self.assertEqual(m.compare_reference_metadata(rows)['nonadjacent_metadata']['gap_observation_counts'],expected,symbols)
    def test_adjacent_changes_not_gap_events(self):
        a={1:(b'a'*32,)*4}; b={1:(b'b'*32,)*4}
        r=m.compare_metadata([('OBSERVED',a),('OBSERVED',b),('OBSERVED',a)])
        self.assertEqual(r['changed_observed_transitions'],2)
        self.assertEqual(sum(sum(x.values()) for x in r['nonadjacent_metadata']['gap_observation_counts'].values()),0)
