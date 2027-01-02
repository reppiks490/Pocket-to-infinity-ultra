import itertools,unittest
import pocket

class RecoveredRepairProfile(unittest.TestCase):
    def test_exact_conditional_profile(self):
        for n in range(6):
            observed={}
            for a in itertools.product(range(8),repeat=n):
                active=sum(bool(x&4) for x in a);matched=sum(bool(x&2) for x in a);valid=sum(bool(x&1) for x in a)
                support=a.count(7);affected=active-support;flags=a.count(5)+a.count(6)+2*a.count(4)
                for p in range(support+1):
                    key=(n,active,matched,valid,p,affected)
                    lo,hi=observed.get(key,(flags,flags));observed[key]=(min(lo,flags),max(hi,flags))
            profiles={}
            for (n,a,m,v,p,affected),expected in observed.items():
                self.assertEqual(pocket.active_repair_flag_bounds(n,a,m,v,affected,inspected_paths=p),expected)
                key=(n,a,m,v,p);a0,a1,f0,f1=profiles.get(key,(affected,affected,*expected))
                profiles[key]=(min(a0,affected),max(a1,affected),min(f0,expected[0]),max(f1,expected[1]))
            for (n,a,m,v,p),(a0,a1,f0,f1) in profiles.items():
                self.assertEqual(pocket.active_repair_profile(n,a,m,v,inspected_paths=p),{"affected_active_rows":(a0,a1),"defect_flags":(f0,f1)})
    def test_invalid_and_impossible(self):
        fn=getattr(pocket,'active_repair_flag_bounds',lambda *a,**kw:'MISSING')
        self.assertIsNone(fn(4,4,4,4,1))
        self.assertIsNone(fn(4,4,4,4,True))
