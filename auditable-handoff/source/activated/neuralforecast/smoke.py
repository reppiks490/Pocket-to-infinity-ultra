import os, tempfile
os.chdir(tempfile.mkdtemp())
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import numpy as np, pandas as pd
from neuralforecast import NeuralForecast
from neuralforecast.models import MLP
rng = np.random.default_rng(7)
y = 100 + np.cumsum(rng.normal(0, 1, 72)) + 3*np.sin(np.arange(72)*2*np.pi/12)
df = pd.DataFrame({"unique_id": ["SYN"]*72,
                   "ds": pd.date_range("2026-01-01", periods=72, freq="D"), "y": y})
model = MLP(h=4, input_size=12, max_steps=10, accelerator="cpu", devices=1,
            enable_progress_bar=False, logger=False)
nf = NeuralForecast(models=[model], freq="D")
nf.fit(df=df)
fc = nf.predict()
assert len(fc) == 4, fc
col = [c for c in fc.columns if c not in ("unique_id", "ds")][0]
assert fc[col].notna().all(), fc
print("PASS neuralforecast MLP synthetic forecast", col, [round(float(v),3) for v in fc[col]])
