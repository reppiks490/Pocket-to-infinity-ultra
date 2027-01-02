import numpy as np, scipy
from scipy import optimize, stats
res = optimize.minimize(lambda x: (x[0]-2)**2 + (x[1]+1)**2, x0=np.array([0.0, 0.0]))
assert res.success and np.allclose(res.x, [2.0, -1.0], atol=1e-4), res.x
assert abs(stats.norm.cdf(0.0) - 0.5) < 1e-12
lr = stats.linregress([1, 2, 3, 4], [2, 4, 6, 8])
assert abs(lr.slope - 2.0) < 1e-9 and abs(lr.rvalue - 1.0) < 1e-9, lr
print("PASS scipy", scipy.__version__, np.round(res.x, 6).tolist(), "slope", lr.slope)
