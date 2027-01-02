import importlib.metadata as md, numpy as np
import arviz as az
rng=np.random.default_rng(1)
idata=az.from_dict({"posterior": {"mu": rng.normal(0,1,size=(2,500))}})
summ=None
try:
    s=az.summary(idata)
    summ=str(s)[:300]
except Exception as e:
    summ=f"summary fallback: {type(e).__name__}: {e}"[:300]
print("PASS arviz", md.version("arviz"), "from_dict ok", summ)
print("QUALIFICATION: offline InferenceData construction (+summary if API present) on synthetic posterior")
