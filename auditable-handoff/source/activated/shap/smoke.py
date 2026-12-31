import shap, numpy as np
from sklearn.ensemble import RandomForestRegressor
rng=np.random.default_rng(3); X=rng.normal(size=(100,3)); y=X[:,0]*3
m=RandomForestRegressor(n_estimators=10,random_state=3).fit(X,y)
vals=shap.TreeExplainer(m).shap_values(X[:5])
assert np.asarray(vals).shape==(5,3)
print("PASS shap", shap.__version__, np.asarray(vals).shape)
