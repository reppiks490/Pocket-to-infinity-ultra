import os, tempfile
os.environ["DAGSTER_TELEMETRY_ENABLED"] = "false"
os.environ["DO_NOT_TRACK"] = "1"
_home = tempfile.mkdtemp(prefix="dagster-home-")
os.environ["DAGSTER_HOME"] = _home
import importlib.metadata as md
from dagster import asset, materialize

@asset
def base_value():
    return 21

@asset
def doubled(base_value):
    return base_value * 2

result = materialize([base_value, doubled])
assert result.success
out = result.output_for_node("doubled")
assert out == 42, out
print("PASS dagster", md.version("dagster"), "doubled", out)
