import importlib.metadata as md
import numpy as np, pandas as pd
from dowhy import CausalModel
rng = np.random.default_rng(7)
n = 2000
W = rng.normal(0, 1, n)
T = (rng.random(n) < 1/(1+np.exp(-0.8*W))).astype(float)
Y = 2.0*T + 1.5*W + rng.normal(0, 0.5, n)   # true effect 2.0
df = pd.DataFrame({"W": W, "T": T, "Y": Y})
model = CausalModel(data=df, treatment="T", outcome="Y",
                    graph="digraph { W -> T; W -> Y; T -> Y; }")
identified = model.identify_effect(proceed_when_unidentifiable=True)
estimate = model.estimate_effect(identified, method_name="backdoor.linear_regression")
val = float(estimate.value)
assert 1.5 < val < 2.5, val
print("PASS dowhy", md.version("dowhy"), "true_effect 2.0 estimated", round(val, 4))
