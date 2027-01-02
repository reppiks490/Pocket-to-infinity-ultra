import itertools,unittest
import pocket
class RecoveredJointPartition(unittest.TestCase):
    def test_exhaustive_split(self):
        fn=getattr(pocket,'active_joint_partition_bounds',None);self.assertIsNotNone(fn)
        for n in range(6):
            expected={}
            for values in itertools.product(range(8),repeat=n):
                a=sum(bool(x&4) for x in values);m=sum(bool(x&2) for x in values);v=sum(bool(x&1) for x in values)
                s=values.count(7);x=values.count(6);y=values.count(5);b=values.count(4)
                for p in range(s+1):
                    k=(n,a,m,v,a-s,x+y+2*b,p)
                    prev=expected.get(k,[(s,s),(x,x),(y,y),(b,b)])
                    expected[k]=[(min(lo,q),max(hi,q)) for (lo,hi),q in zip(prev,(s,x,y,b))]
            for (n,a,m,v,affected,flags,p),bounds in expected.items():
                self.assertEqual(list(fn(n,a,m,v,affected,flags,inspected_paths=p).values()),bounds)
        self.assertIsNone(fn(2,2,2,2,1,1))
        self.assertIsNone(fn(2,2,1,1,1,True))
