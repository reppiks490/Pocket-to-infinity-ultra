import numpy as np, ruptures as rpt
sig=np.concatenate([np.zeros(50),np.full(50,5.0)])+np.random.default_rng(1).normal(0,0.1,100)
bkps=rpt.Pelt(model="rbf").fit(sig).predict(pen=10)
assert any(abs(b-50)<=2 for b in bkps), bkps
print("PASS ruptures", rpt.__version__ if hasattr(rpt,"__version__") else "?", bkps)
