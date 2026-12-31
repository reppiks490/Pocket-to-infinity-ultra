import os, json
os.environ["HOME"] = "/tmp"
os.environ["MPLCONFIGDIR"] = "/tmp/mplconfig"
import importlib.metadata as md
import numpy as np
import pandas as pd

rng = np.random.default_rng(11)
n = 200
ref = pd.DataFrame({"a": rng.normal(0, 1, n), "b": rng.normal(5, 2, n)})
cur = pd.DataFrame({"a": rng.normal(1.5, 1, n), "b": rng.normal(5, 2, n)})

payload = None
route = None
try:
    # evidently >= 0.7 API
    from evidently import Report, Dataset, DataDefinition
    from evidently.presets import DataDriftPreset
    definition = DataDefinition(numerical_columns=["a", "b"])
    ref_ds = Dataset.from_pandas(ref, data_definition=definition)
    cur_ds = Dataset.from_pandas(cur, data_definition=definition)
    report = Report([DataDriftPreset()])
    snapshot = report.run(current_data=cur_ds, reference_data=ref_ds)
    if hasattr(snapshot, "json"):
        out = snapshot.json()
        payload = out if isinstance(out, str) else json.dumps(out, default=str)
    elif hasattr(snapshot, "dict"):
        payload = json.dumps(snapshot.dict(), default=str)
    else:
        payload = str(snapshot)
    route = "evidently>=0.7 Report/DataDriftPreset snapshot"
except Exception as e:
    # Older API fallback
    from evidently.report import Report
    from evidently.metric_preset import DataDriftPreset
    report = Report(metrics=[DataDriftPreset()])
    report.run(reference_data=ref, current_data=cur)
    payload = json.dumps(report.as_dict(), default=str)
    route = f"legacy Report API (new API raised {type(e).__name__}: {e})"

assert payload and "drift" in payload.lower(), (payload or "")[:500]
print("PASS evidently", md.version("evidently"), route,
      "payload_chars", len(payload), "drift_present", "drift" in payload.lower())
