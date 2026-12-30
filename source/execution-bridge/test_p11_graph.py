import itertools, random, unittest
from pocket_executor import Executor
class P11(unittest.TestCase):
    def setUp(self): self.e=Executor(lambda *a:self.fail("unexpected network"))
    def runr(self,r,a):
        v=self.e.run(r,a,"execute"); self.assertEqual(v["status"],"EXECUTED",v); return v["result"]
    def test_basic(self):
        self.assertEqual(self.runr("graph.scc",{"nodes":5,"edges":[[0,1],[1,0],[1,2],[2,3],[3,2]]})["components"],[[0,1],[2,3],[4]])
        self.assertEqual(self.runr("graph.transitive_reduction",{"nodes":3,"edges":[[0,1],[0,2],[1,2]]})["edges"],[[0,1],[1,2]])
        self.assertEqual(self.runr("graph.minimum_cut",{"nodes":4,"edges":[[0,1,3],[0,2,2],[1,2,1],[1,3,2],[2,3,3]],"source":0,"sink":3})["flow"],5)
        self.assertEqual(self.runr("graph.articulation",{"nodes":4,"edges":[[0,1],[1,2],[2,0],[2,3]]}),{"articulation_points":[2],"bridges":[[2,3]]})
        self.assertEqual(self.runr("graph.euler_trail",{"nodes":3,"edges":[[0,1],[1,2],[2,0],[0,1]]})["trail"],[0,1,2,0,1])
        self.assertEqual(self.runr("graph.greedy_coloring",{"nodes":3,"edges":[[0,1],[1,2],[2,0]]})["colors_used"],3)
        self.assertEqual(self.runr("optimize.assignment",{"costs":[[4,1,3],[2,0,5],[3,2,2]]})["cost"],5)
        self.assertEqual(self.runr("optimize.interval_partition",{"intervals":[[0,4],[2,3],[3,5],[5,6]]})["resource_count"],2)
if __name__=="__main__":unittest.main()
