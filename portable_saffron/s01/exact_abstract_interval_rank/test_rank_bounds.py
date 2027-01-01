import unittest,itertools
from rank_bounds import calculate,load
class Ranks(unittest.TestCase):
    def test_touch(self):
        r=calculate({"items":{"a":["0","1"],"b":["1","2"],"c":["1","1"]}})["items"]
        self.assertEqual((r["a"]["rank_min"],r["a"]["rank_max"],r["a"]["possible_ties"]),(1,1,2))
        self.assertEqual((r["b"]["rank_min"],r["b"]["rank_max"]),(1,3))
    def test_exact_exhaustive(self):
        boxes=[(0,0),(0,1),(1,2),(2,2)]
        for v in itertools.product(boxes,repeat=3):
            data={"items":{str(i):list(map(str,x)) for i,x in enumerate(v)}}
            r=calculate(data)["items"]
            samples=[list(range(a,b+1)) for a,b in v]
            ranks=[[1+sum(y<x for y in row) for x in row] for row in itertools.product(*samples)]
            for i in range(3):
                self.assertEqual((r[str(i)]["rank_min"],r[str(i)]["rank_max"]),(min(x[i] for x in ranks),max(x[i] for x in ranks)))
    def test_large_offset(self):
        v={"items":{str(i):[str(10**25+i)]*2 for i in range(64)}}
        r=calculate(v)["items"]; self.assertEqual([r[str(i)]["rank_min"] for i in range(64)],list(range(1,65)))
    def test_ties(self):
        r=calculate({"items":{"a":["1","1"],"b":["1","1"]}})["items"]["a"]
        self.assertEqual((r["rank_min"],r["rank_max"],r["certain_ties"]),(1,1,1))
    def test_refusals(self):
        for d in [{},{"items":{}},{"items":{"x":["2","1"]}},{"items":{"x":[True,"1"]}},{"items":{"x":["1/0","2"]}},{"items":{"x\n":["1","2"]}}]:
            with self.assertRaises(ValueError):calculate(d)
        with self.assertRaises(ValueError):load('{"items":{},"items":{}}')
if __name__=="__main__":unittest.main()
