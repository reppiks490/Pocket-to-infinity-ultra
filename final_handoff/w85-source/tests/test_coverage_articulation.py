"""Articulation labels identify topology concentration, not evidence independence."""
import random,unittest
import coverage_matrix as m
from test_coverage_matrix import row
from test_coverage_bridge_topology import components

class Articulation(unittest.TestCase):
    def observe(self,edges):
        rows=[row(i,str(a),'startup_label',f'{b:064x}')for i,(a,b)in enumerate(edges)]
        return m.report(rows,'a'*40)['receipt_group_identity_topology']['label_graph_connectivity']
    def test_two_cycles_join_at_one_group(self):
        edges={(0,0),(0,1),(1,0),(1,1),(2,1),(2,2),(3,1),(3,2)}
        r=self.observe(edges);self.assertEqual(r['bridge_edges'],0)
        self.assertEqual((r['articulation_identity_labels'],r['articulation_group_labels'],r['max_component_increase_after_one_label_removal']),(0,1,1))
    def test_160_independent_vertex_removal_oracles(self):
        rng=random.Random(5207)
        for _ in range(160):
            edges={(rng.randrange(7),rng.randrange(7))for _ in range(rng.randrange(35))}
            parts=components(edges);vertices=set().union(*parts) if parts else set()
            increases={v:len(components({(a,b)for a,b in edges if (0,a)!=v and (1,b)!=v},vertices-{v}))-len(parts) for v in vertices}
            r=self.observe(edges)
            self.assertEqual((r['articulation_identity_labels'],r['articulation_group_labels'],r['max_component_increase_after_one_label_removal']),(sum(v[0]==0 and n>0 for v,n in increases.items()),sum(v[0]==1 and n>0 for v,n in increases.items()),max([0,*increases.values()])))
            self.assertFalse(r['evidence_independence_inferred'])
    def test_deep_chain_and_star(self):
        r=self.observe([(i,i)for i in range(5000)]+[(i+1,i)for i in range(4999)])
        self.assertEqual((r['articulation_identity_labels'],r['articulation_group_labels'],r['max_component_increase_after_one_label_removal']),(4999,4999,1))
        r=self.observe([(i,0)for i in range(50)]);self.assertEqual((r['articulation_identity_labels'],r['articulation_group_labels'],r['max_component_increase_after_one_label_removal']),(0,1,49))
