import math, unittest
from pocket_executor import Executor
from galaxy_compute import CASES

class GalaxyTests(unittest.TestCase):
    def compare(self,received,expected):
        if isinstance(expected,dict):
            self.assertEqual(received.keys(),expected.keys())
            for k,v in expected.items(): self.compare(received[k],v)
        elif isinstance(expected,list):
            self.assertEqual(len(received),len(expected))
            for a,b in zip(received,expected): self.compare(a,b)
        elif isinstance(expected,(float,int)):
            self.assertTrue(math.isclose(received,expected,rel_tol=1e-8,abs_tol=1e-9),(received,expected))
        else: self.assertEqual(received,expected)
    def check(self,spec):
        exe=Executor(lambda *args:self.fail('unexpected network access'))
        route=spec['route']
        r=exe.run(route,spec['args'],'execute')
        self.assertEqual(r['status'],'EXECUTED',r)
        self.compare(r['result'],spec['expected'])
        self.assertEqual(exe.run(route,spec['invalid'],'execute')['status'],'REFUSED')
for case in CASES:
    setattr(GalaxyTests,'test_'+case['route'].replace('.','_'),lambda self,c=case:self.check(c))
