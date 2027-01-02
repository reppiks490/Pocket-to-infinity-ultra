import importlib.metadata as md
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.optimize import minimize
from pymoo.problems import get_problem
res=minimize(get_problem("zdt1"), NSGA2(pop_size=10), ("n_gen",3), seed=1, verbose=False)
assert res.F is not None and res.F.shape[1]==2 and res.F.shape[0]>0, res.F
print("PASS pymoo", md.version("pymoo"), "NSGA2 zdt1 F shape", res.F.shape, "F0", [round(float(v),4) for v in res.F[0]])
print("QUALIFICATION: full offline NSGA2 optimization on synthetic ZDT1, 3 generations")
