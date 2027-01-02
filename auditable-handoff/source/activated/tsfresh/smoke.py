import pandas as pd
from tsfresh import extract_features
from tsfresh.feature_extraction import MinimalFCParameters
df=pd.DataFrame({"id":[1]*20,"time":range(20),"v":[float(i%5) for i in range(20)]})
feats=extract_features(df,column_id="id",column_sort="time",default_fc_parameters=MinimalFCParameters(),disable_progressbar=True)
assert feats.shape[0]==1 and feats.shape[1]>=5
print("PASS tsfresh features", feats.shape)
