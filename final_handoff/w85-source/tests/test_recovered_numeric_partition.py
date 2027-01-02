import unittest,itertools
import pocket
class RecoveredNumericPartition(unittest.TestCase):
    def test_nested_oracle(self):
        fn=getattr(pocket,'numeric_support_partition',None);self.assertIsNotNone(fn)
        states=[(a,m,v,i)for a,m,v,i in itertools.product((0,1),repeat=4)if i<=m]
        for n in range(5):
            exact={}
            for rows in itertools.product(states,repeat=n):
                a,m,v,i=map(sum,zip(*rows)) if rows else (0,0,0,0)
                s=sum(x and y and z for x,y,z,_ in rows)
                inside=sum(x and y and z and t for x,y,z,t in rows)
                for p in range(s+1):
                    k=n,a,m,v,i,p,s
                    lo,hi=exact.get(k,(inside,inside));exact[k]=(min(lo,inside),max(hi,inside))
            for (n,a,m,v,i,p,s),(lo,hi) in exact.items():
                r=fn(n,a,m,v,(i,i),s,inspected_paths=p)
                self.assertEqual(r,{'inside':(lo,hi),'outside':(s-hi,s-lo)})
