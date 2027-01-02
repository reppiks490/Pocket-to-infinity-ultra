import importlib.metadata as md
from ortools.sat.python import cp_model
m=cp_model.CpModel(); x=m.NewIntVar(0,10,"x"); y=m.NewIntVar(0,10,"y")
m.Add(x+y==7); m.Maximize(2*x+y)
s=cp_model.CpSolver(); st=s.Solve(m)
assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), st
assert s.Value(x)==7 and s.Value(y)==0, (s.Value(x),s.Value(y))
print("PASS ortools", md.version("ortools"), "CP-SAT x,y,obj", s.Value(x), s.Value(y), s.ObjectiveValue())
print("QUALIFICATION: full offline CP-SAT solve on synthetic model")
