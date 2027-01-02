import os
os.environ["HOME"] = "/tmp"
import importlib.metadata as md
import numpy as np
import pandas as pd
from gluonts.dataset.common import ListDataset
from gluonts.dataset.field_names import FieldName
from gluonts.transform import AsNumpyArray, Chain

start = pd.Period("2026-01-01", freq="D")
entries = [
    {FieldName.TARGET: [1.0, 2.0, 3.0, 4.0, 5.0], FieldName.START: start,
     FieldName.ITEM_ID: "synth_a"},
    {FieldName.TARGET: [2.0, 2.5, 3.0, 3.5], FieldName.START: start,
     FieldName.ITEM_ID: "synth_b"},
]
ds = ListDataset(entries, freq="D")
materialized = list(ds)
assert len(materialized) == 2
assert list(materialized[0][FieldName.TARGET]) == [1.0, 2.0, 3.0, 4.0, 5.0]

# Dataset-layer transform only; no training / no model.
transform = Chain([AsNumpyArray(field=FieldName.TARGET, expected_ndim=1)])
transformed = list(transform.apply(ds, is_train=True))
arr = transformed[0][FieldName.TARGET]
assert isinstance(arr, np.ndarray), type(arr)
assert arr.shape == (5,) and np.allclose(arr, [1, 2, 3, 4, 5]), arr
print("PASS gluonts", md.version("gluonts"), "entries", len(materialized),
      "transformed_target", arr.tolist(), "dtype", str(arr.dtype))
