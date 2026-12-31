from sklearn.ensemble import RandomForestRegressor
import numpy as np
rng=np.random.default_rng(7); X=rng.normal(size=(200,3)); y=X[:,0]*2-X[:,1]
m=RandomForestRegressor(n_estimators=20,random_state=7).fit(X,y)
s=m.score(X,y); assert s>0.8, s
import sklearn; print("PASS scikit-learn", sklearn.__version__, round(float(s),3))
