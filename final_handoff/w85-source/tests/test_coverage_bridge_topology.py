"""Graph-only bottleneck and cycle rank; no independence or qualification claim."""
import random,unittest
import coverage_matrix as m
from test_coverage_matrix import row
def components(edges,vertices=None):
    graph={x:set() for x in vertices or []}
    for a,b in edges:
        x=(0,a);y=(1,b);graph.setdefault(x,set()).add(y);graph.setdefault(y,set()).add(x)
    unseen=set(graph);parts=[]
    while unseen:
        start=unseen.pop();pending=[start];part={start}
        while pending:
            for v in graph[pending.pop()]&unseen:
                unseen.remove(v);part.add(v);pending.append(v)
        parts.append(part)
    return parts
class BridgeTopology(unittest.TestCase):
    def test_explicit_cycle_tail_and_tree(self):
        edges={(0,0),(0,1),(1,0),(1,1),(2,1),(3,2)}
        rows=[row(i,str(a),'startup_label',f'{b:064x}')for i,(a,b)in enumerate(edges)]
        r=m.report(rows,'a'*40)['receipt_group_identity_topology']['label_graph_connectivity']
        self.assertEqual((r['tree_components'],r['cyclic_components'],r['independent_graph_cycle_rank'],r['bridge_edges'],r['cycle_participating_edges']),(1,1,1,2,4))
        self.assertFalse(r['evidence_independence_inferred'])
    def test_random_graph_against_edge_removal_oracle(self):
        rng=random.Random(5107)
        for _ in range(180):
            edges={(rng.randrange(7),rng.randrange(7))for i in range(rng.randrange(35))}
            parts=components(edges);vertices=set().union(*parts) if parts else set()
            bridges=sum(len(components(edges-{e},vertices))>len(parts)for e in edges)
            ranks=[sum((0,a)in part for a,b in edges)-len(part)+1 for part in parts]
            rows=[row(i,str(a),'startup_label',f'{b:064x}')for i,(a,b)in enumerate(edges)]
            r=m.report(rows,'a'*40)['receipt_group_identity_topology']['label_graph_connectivity']
            self.assertEqual((r['tree_components'],r['cyclic_components'],r['independent_graph_cycle_rank'],r['max_component_cycle_rank'],r['bridge_edges'],r['cycle_participating_edges']),(sum(x==0 for x in ranks),sum(x>0 for x in ranks),sum(ranks),max(ranks,default=0),bridges,len(edges)-bridges))
    def test_deep_chain_no_recursion_and_duplicate_edges_not_cycles(self):
        # 10,000 rows, 9,999 distinct edges, 10,000 distinct vertices.
        edges=[(i,i) for i in range(5000)]+[(i+1,i) for i in range(4999)]+[(0,0)]
        rows=[row(i,str(a),'startup_label',f'{b:064x}')for i,(a,b)in enumerate(edges)]
        t=m.report(rows,'a'*40)['receipt_group_identity_topology']
        self.assertEqual(t['duplicate_edge_rows'],1)
        r=t['label_graph_connectivity'];self.assertEqual((r['tree_components'],r['bridge_edges'],r['cycle_participating_edges']),(1,9999,0))
    def test_aggregate_unknown_and_empty_graph(self):
        self.assertIsNone(m.owner_claim_matrix(1,{'startup_label':1},{'startup_label':1},'a'*40)['receipt_group_identity_topology'])
        t=m.report([], 'a'*40)['receipt_group_identity_topology']['label_graph_connectivity']
        self.assertEqual(t['bridge_edges'],0);self.assertEqual(t['independent_graph_cycle_rank'],0)
