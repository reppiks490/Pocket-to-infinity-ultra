"""Unique adjacent moves form disjoint chains/cycles, not implicit remaps."""
import random,unittest
import registry_version_audit as m
import test_registry_version_audit as f

class PermutationTopology(unittest.TestCase):
    setUp=f.VersionAudit.setUp
    make=f.VersionAudit.make
    pair=f.VersionAudit.pair

    def test_cycle_and_chain_are_distinct(self):
        a=[(1,'local','a'),(2,'local','b'),(3,'local','c'),(4,'local','d'),(5,'local','e'),(6,'local','f')]
        b=[(2,'local','a'),(1,'local','b'),(4,'local','c'),(8,'local','d'),(5,'local','e'),(9,'local','f')]
        v=self.pair(a,b)['identity_move_topology']
        self.assertEqual((v['cycle_components'],v['cycle_moves'],v['chain_components'],v['chain_moves']),(1,2,2,3))
        self.assertEqual((v['max_cycle_moves'],v['max_chain_moves']),(2,2))
        self.assertFalse(v['automatic_remap_authorized'])

    def test_ambiguity_and_nonadjacent_gaps_not_edges(self):
        a=self.make('a',[(1,'local','a'),(2,'local','b')])
        b=self.make('b',[(2,'local','a'),(3,'local','a')])
        c=self.make('c',[(2,'local','a'),(1,'local','b')])
        h=m.compare_history([a,b,c])
        self.assertEqual([x['move_observations'] for x in h['adjacent_identity_move_topology']], [0,0])
        self.assertGreater(h['identity_crosswalk']['gap_changed_unique_identities'],0)

    def test_history_cycle_reappears_as_two_observations(self):
        a=self.make('a',[(1,'local','a'),(2,'local','b')])
        b=self.make('b',[(2,'local','a'),(1,'local','b')])
        c=self.make('c',[(1,'local','a'),(2,'local','b')])
        h=m.compare_history([a,b,c])
        self.assertEqual([x['cycle_moves'] for x in h['adjacent_identity_move_topology']], [2,2])
        self.assertEqual(h['identity_crosswalk']['adjacent_move_observations'],4)

    def test_random_directed_matching_against_component_oracle(self):
        rng=random.Random(4917)
        for _ in range(200):
            n=rng.randrange(1,24);old=rng.sample(range(35),n);new=rng.sample(range(35),n)
            edges={a:b for a,b in zip(old,new) if a!=b}
            graph={}
            for a,b in edges.items():
                graph.setdefault(a,set()).add(b);graph.setdefault(b,set()).add(a)
            unseen=set(graph);cycles=[];chains=[]
            CO=(set(edges),set(edges.values()))
            while unseen:
                stack=[unseen.pop()];seen=set(stack)
                while stack:
                    x=stack.pop()
                    for y in graph[x]&unseen:
                        unseen.remove(y);seen.add(y);stack.append(y)
                length=sum(x in edges for x in seen)
                (cycles if seen<=CO[0] and seen<=CO[1] else chains).append(length)
            got=m.move_topology(edges)
            self.assertEqual((got['cycle_components'],got['cycle_moves'],got['chain_components'],got['chain_moves'],got['max_cycle_moves'],got['max_chain_moves']),
              (len(cycles),sum(cycles),len(chains),sum(chains),max(cycles,default=0),max(chains,default=0)))

    def test_compatibility_preserves_topology_not_authorization(self):
        import registry_compatibility as c
        a=self.make('a',[(1,'local','a'),(2,'local','b')])
        b=self.make('b',[(2,'local','a'),(1,'local','b')])
        result=c.compare_compatibility([a,b])
        self.assertEqual(result['observed_adjacent_identity_move_topology'][0]['cycle_moves'],2)
        self.assertEqual(result['status'],'REVIEW')
        self.assertFalse(result['execution_authorized'])
