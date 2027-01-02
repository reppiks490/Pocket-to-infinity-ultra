"""Receipt-group labels are a bipartite relation, not an independence count."""
import random,unittest
import coverage_matrix as m
from test_coverage_matrix import row
class EvidenceTopology(unittest.TestCase):
    def test_component_shapes_and_missing_groups(self):
        data=[row(i,n,'synthetic_task_label',g*64 if g else None) for i,(n,g) in enumerate(
            [('a','1'),('a','2'),('b','2'),('c','3'),('d','4'),('e','4'),('f','5'),('f','6'),('g',None),('a',None),('a','1')])]
        r=m.report(data,'a'*40)['receipt_group_identity_topology']
        self.assertEqual(r['components'],{'one_identity_one_group':1,'one_identity_many_groups':1,'many_identities_one_group':1,'many_identities_many_groups':1})
        self.assertEqual(r['distinct_identity_group_edges'],8);self.assertEqual(r['duplicate_edge_rows'],1)
        self.assertEqual(r['identities_without_group'],1);self.assertEqual(r['identities_with_mixed_group_presence'],1)
        self.assertIsNone(r['independent_execution_verified'])
        self.assertEqual(r,m.report(data[::-1],'a'*40)['receipt_group_identity_topology'])
    def test_component_counts_against_transitive_overlap_oracle(self):
        rng=random.Random(4926)
        for _ in range(160):
            edges={(rng.randrange(8),rng.randrange(7)) for i in range(rng.randrange(30))}
            rows=[row(i,str(a),'startup_label',f'{b:064x}') for i,(a,b) in enumerate(edges)]
            pending=[({a},{b}) for a,b in edges];parts=[]
            while pending:
                x,y=pending.pop();changed=True
                while changed:
                    changed=False
                    for i,(u,v) in enumerate(pending):
                        if x&u or y&v:
                            x|=u;y|=v;pending.pop(i);changed=True;break
                parts.append((x,y))
            expected={k:0 for k in ('one_identity_one_group','one_identity_many_groups','many_identities_one_group','many_identities_many_groups')}
            for a,b in parts:
                expected[('one_identity' if len(a)==1 else 'many_identities')+('_one_group' if len(b)==1 else '_many_groups')]+=1
            t=m.report(rows,'a'*40)['receipt_group_identity_topology']
            self.assertEqual(t['components'],expected);self.assertEqual(t['distinct_identity_group_edges'],len(edges))
    def test_aggregate_has_no_observed_graph(self):
        self.assertIsNone(m.owner_claim_matrix(5,{'startup_label':5},{'startup_label':2},'b'*40)['receipt_group_identity_topology'])
