import importlib.metadata as md, sympy as sp
x=sp.symbols("x")
assert sp.integrate(x**2,(x,0,3))==9
assert sp.solve(x**2-4,x)==[-2,2]
print("PASS sympy", md.version("sympy"), "integral", sp.integrate(x**2,(x,0,3)), "roots", sp.solve(x**2-4,x))
print("QUALIFICATION: full offline symbolic computation")
