import os
os.environ["HOME"] = "/tmp"
os.environ["PYTENSOR_FLAGS"] = "base_compiledir=/tmp/pytensor_cache,linker=py,cxx="
os.environ["MPLCONFIGDIR"] = "/tmp/mplconfig"
import importlib.metadata as md
import numpy as np
import pymc as pm

rng = np.random.default_rng(7)
y = rng.normal(0.5, 1.0, 20)
with pm.Model() as model:
    mu = pm.Normal("mu", mu=0.0, sigma=1.0)
    obs = pm.Normal("obs", mu=mu, sigma=1.0, observed=y)
    # Prior-predictive compile only (tiny, offline); no MCMC sampling.
    prior = pm.sample_prior_predictive(draws=25, random_seed=7)
mu_prior = np.asarray(prior.prior["mu"].values if hasattr(prior, "prior") else prior["mu"])
assert mu_prior.size == 25, mu_prior.shape
assert np.isfinite(mu_prior).all()
# Distribution logp compile/eval, synthetic point.
lp = float(pm.logp(pm.Normal.dist(mu=0.0, sigma=1.0), 0.0).eval())
assert abs(lp - (-0.9189385332046727)) < 1e-6, lp
print("PASS pymc", md.version("pymc"), "prior_mu_shape", mu_prior.shape,
      "prior_mu_mean", round(float(mu_prior.mean()), 4), "logp0", round(lp, 6))
