from importlib.metadata import version
import numpy as np, pandas as pd
from darts import TimeSeries
from darts.models import NaiveMean
idx = pd.date_range("2026-01-01", periods=12, freq="D")
vals = np.array([100.,102,101,103,102,104,103,105,104,106,105,107])
ts = TimeSeries.from_times_and_values(idx, vals)
model = NaiveMean()
model.fit(ts)
fc = model.predict(3)
out = [float(v) for v in fc.values().flatten()]
assert len(out) == 3 and all(abs(v - float(vals.mean())) < 1e-6 for v in out), out
print("PASS darts", version("darts"), "naive-mean forecast", out, "series mean", float(vals.mean()))
