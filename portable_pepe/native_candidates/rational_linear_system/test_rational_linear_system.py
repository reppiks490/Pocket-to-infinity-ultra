import unittest, random, itertools
from fractions import Fraction as F
from rational_linear_system import solve, pair

def det(a):
    n=len(a)
    return sum(((-1)**sum(p[i]>p[j] for i in range(n) for j in range(i+1,n))*
        __import__("math").prod(a[i][p[i]] for i in range(n)) for p in itertools.permutations(range(n))), F())

def evaluate(a,b):
    return solve({"matrix":[[pair(v) for v in row] for row in a],"rhs":[pair(v) for v in b]})

class Tests(unittest.TestCase):
    def test_cramer(self):
        rng=random.Random(44311)
        checked=0
        for n in range(1,6):
            for _ in range(30):
                a=[[F(rng.randint(-9,9),rng.randint(1,9)) for _ in range(n)] for _ in range(n)]
                b=[F(rng.randint(-9,9),rng.randint(1,9)) for _ in range(n)]
                d=det(a)
                if not d: continue
                expected=[pair(det([[b[i] if j==k else a[i][j] for j in range(n)] for i in range(n)])/d) for k in range(n)]
                actual=evaluate(a,b)
                self.assertEqual(actual,{"status":"unique","rank":n,"dimension":n,"solution":expected,"residual":[[0,1]]*n})
                checked+=1
        self.assertGreaterEqual(checked,140)
        print("Cramer independent exact comparisons:",checked)
    def test_constructed(self):
        rng=random.Random(189)
        for n in range(1,9):
            for _ in range(16):
                a=[[F(rng.randint(-5,5)) if j<i else F(rng.randint(1,5)) if j==i else F(0) for j in range(n)] for i in range(n)]
                x=[F(rng.randint(-999,999),7) for _ in range(n)]
                b=[sum(v*w for v,w in zip(row,x)) for row in a]
                self.assertEqual(evaluate(a,b)["solution"],[pair(v) for v in x])
        print("Constructed exact systems: 128")
    def test_singular(self):
        for n in range(2,9):
            a=[[F(i==j) for j in range(n)] for i in range(n)]
            a[-1]=a[0][:]
            b=[F(1)]*n
            self.assertEqual(evaluate(a,b),{"status":"non_unique","rank":n-1,"dimension":n,"solution":None})
            b[-1]=F(2)
            self.assertEqual(evaluate(a,b),{"status":"inconsistent","rank":n-1,"dimension":n,"solution":None})
        self.assertEqual(evaluate([[F(0)]],[F(0)])["status"],"non_unique")
        self.assertEqual(evaluate([[F(0)]],[F(1)])["status"],"inconsistent")
        print("Singular classification checks: 16")
    def test_boundary(self):
        a=[[F(999999,1000000),F(999998,999999)],[F(999998,999999),F(999997,999998)]]
        b=[F(1),F(1)]
        d=det(a)
        self.assertNotEqual(d,0)
        self.assertEqual(evaluate(a,b)["solution"],[pair(det([[b[i] if j==k else a[i][j] for j in range(2)] for i in range(2)])/d) for k in range(2)])
        a=[[F(0),F(1)],[F(1),F(0)]]
        self.assertEqual(evaluate(a,[F(3),F(-1)])["solution"],[[-1,1],[3,1]])
        print("Cancellation and pivot checks: 2")
    def test_refusals(self):
        good={"matrix":[[[1,1]]],"rhs":[[1,1]]}
        cases=[None,{},{"matrix":[],"rhs":[]},{"matrix":[[[1,1]]]*9,"rhs":[[1,1]]*9},
          {**good,"x":1},{**good,"rhs":[]},{**good,"matrix":[[]]},
          *[{**good,"rhs":[v]} for v in [[1,0],[1,-1],[1000001,1],[1,1000001],[True,1],[1,True],["1",1],[1.0,1],[1],[1,1,1],None]]]
        for case in cases:
            with self.assertRaises(ValueError):solve(case)
        print("Refusals:",len(cases))

if __name__ == "__main__": unittest.main()
