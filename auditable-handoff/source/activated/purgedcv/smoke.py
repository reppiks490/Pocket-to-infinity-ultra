import numpy as np, pandas as pd
from purgedcv import PurgedKFold
pred=pd.date_range("2026-01-01",periods=100,freq="h")
cv=PurgedKFold(5,prediction_times=pred,evaluation_times=pred+pd.Timedelta(hours=2),embargo_fraction=0.02)
splits=list(cv.split(np.arange(100).reshape(-1,1),np.arange(100)))
assert len(splits)==5
for tr,te in splits: assert len(set(tr)&set(te))==0 and len(te)==20
print("PASS purgedcv splits", [(len(a),len(b)) for a,b in splits])
