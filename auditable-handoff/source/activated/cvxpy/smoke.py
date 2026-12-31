import cvxpy as cp, numpy as np
w=cp.Variable(3); mu=np.array([0.10,0.05,0.02])
prob=cp.Problem(cp.Maximize(mu@w),[cp.sum(w)==1,w>=0])
prob.solve(); assert prob.status in ("optimal","optimal_inaccurate")
assert abs(float(np.sum(w.value))-1)<1e-4
print("PASS cvxpy", cp.__version__, np.round(w.value,3).tolist())
