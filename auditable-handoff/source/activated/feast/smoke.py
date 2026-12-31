import os, tempfile
os.environ["HOME"] = "/tmp"
tmp = tempfile.mkdtemp(prefix="feast_synth_")
os.chdir(tmp)
import importlib.metadata as md
from datetime import timedelta
from feast import Entity, FeatureView, Field, FileSource, FeatureStore
from feast.types import Float32, Int64

from feast.value_type import ValueType
driver = Entity(name="driver", join_keys=["driver_id"], value_type=ValueType.INT64,
                description="synthetic driver entity")
source = FileSource(name="driver_stats_source",
                    path=os.path.join(tmp, "driver_stats.parquet"),
                    timestamp_field="event_timestamp",
                    created_timestamp_column="created")
fv = FeatureView(
    name="driver_stats",
    entities=[driver],
    ttl=timedelta(days=1),
    schema=[Field(name="driver_id", dtype=Int64),
            Field(name="conv_rate", dtype=Float32),
            Field(name="acc_rate", dtype=Float32)],
    online=True,
    source=source,
    tags={"synthetic": "true"},
)
assert driver.name == "driver" and fv.name == "driver_stats"
assert sorted(f.name for f in fv.schema) == ["acc_rate", "conv_rate", "driver_id"], fv.schema

os.makedirs(os.path.join(tmp, "data"), exist_ok=True)
with open(os.path.join(tmp, "feature_store.yaml"), "w") as fh:
    fh.write(
        "project: synthetic_u3\n"
        "provider: local\n"
        "offline_store:\n"
        "  type: duckdb\n"
        "registry: data/registry.db\n"
        "online_store:\n"
        "  type: sqlite\n"
        "  path: data/online_store.db\n"
        "entity_key_serialization_version: 3\n"
    )
# Construction only: no apply/materialize, no external stores touched.
store = FeatureStore(repo_path=tmp)
project = getattr(getattr(store, "config", None), "project", None) or getattr(store, "project", None)
assert project == "synthetic_u3", project
print("PASS feast", md.version("feast"), "entity", driver.name,
      "feature_view", fv.name, "fields", [f.name for f in fv.schema],
      "store_project", project)
