import itertools,random,unittest
from unittest.mock import patch
import intent_prefix as p
class PrefixCoverageOracle(unittest.TestCase):
    def test_injective_matching_against_exhaustive_assignments(self):
        rng=random.Random(271)
        tokens=['alpha','alphabet','alpine','beta','betamax','gamma','delta','deltax']
        prefixes=['al','alp','alph','alpha','alphabet','bet','beta','gam','del','delt','z']
        for _ in range(600):
            a=frozenset(rng.sample(tokens,rng.randrange(0,8)))
            q=frozenset(rng.sample(prefixes,rng.randrange(0,5)))
            oracle=any(all(t.startswith(s) for s,t in zip(sorted(q),chosen)) for chosen in itertools.permutations(a,len(q)))
            self.assertEqual(p._covers(q,a),oracle,(q,a))
    def test_sorted_once_and_binary_search(self):
        tokens=frozenset('prefix%03d'%i for i in range(128))
        prefixes=frozenset('prefix%03d'%i for i in range(64))
        with patch.object(p,'bisect_left',wraps=p.bisect_left) as find:
            self.assertTrue(p._covers(prefixes,tokens))
            self.assertEqual(find.call_count,len(prefixes))
    def test_lexical_neighbor_nonprefix_refused(self):
        self.assertFalse(p._covers({'abc'},{'abb','abd','abz'}))
        self.assertTrue(p._covers({'abc','ab'},{'abc','abz'}))
