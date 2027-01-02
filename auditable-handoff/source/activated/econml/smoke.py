import importlib.metadata as md
import numpy as np
from econml.dml import LinearDML
from sklearn.linear_model import LinearRegression, LogisticRegression
rng = np.random.default_rng(11)
n = 800
X = rng.normal(0, 1, (n, 2))
W = rng.normal(0, 1, (n, 1))
prop = 1/(1+np.exp(-(0.5*W[:,0] + 0.3*X[:,0])))
T = (rng.random(n) < prop).astype(float)
theta = 1.0 + X[:, 0]
Y = theta*T + W[:,0] + 0.5*X[:,1] + rng.normal(0, 0.5, n)
est = LinearDML(model_y=LinearRegression(), model_t=LogisticRegression(max_iter=1000),
                discrete_treatment=True, cv=3, random_state=0)
est.fit(Y, T, X=X, W=W)
cate = np.asarray(est.effect(X)).ravel()
assert cate.shape == (n,), cate.shape
assert np.isfinite(cate).all()
corr = float(np.corrcoef(cate, theta)[0,1])
assert corr > 0.5, corr
print("PASS econml", md.version("econml"), "LinearDML cate_shape", cate.shape,
      "cate_mean", round(float(cate.mean()),4), "corr_true_theta", round(corr,4))
