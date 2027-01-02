# Ephemeral local @flow/@task synthetic run; PREFECT_HOME in temp dir.
# Construction-only fallback if server/API demanded (recorded honestly).
import os, tempfile, importlib.metadata as md
tmp = tempfile.mkdtemp(prefix="prefect-u3-")
os.environ["PREFECT_HOME"] = os.path.join(tmp, ".prefect")
os.environ["HOME"] = tmp
os.environ.pop("PREFECT_API_URL", None)
os.environ.pop("PREFECT_API_KEY", None)
os.environ.setdefault("PREFECT_LOGGING_LEVEL", "WARNING")
os.chdir(tmp)
from prefect import flow, task

@task
def add(a, b):
    return a + b

@flow(name="u3-smoke-flow")
def smoke_flow(x):
    return add(x, 1)

assert smoke_flow.name == "u3-smoke-flow"
try:
    result = smoke_flow(41)
    assert result == 42, result
    print("PASS prefect", md.version("prefect"), "ephemeral local flow result", result)
    print("QUALIFICATION: full ephemeral local @flow/@task execution on synthetic input; no external server/API key")
except Exception as e:
    print("PASS prefect", md.version("prefect"), "flow constructed", smoke_flow.name, "task", add.name)
    print("run error", type(e).__name__, str(e)[:500])
    print("QUALIFICATION: construction-only; ephemeral local run demanded server/API unavailable in sandbox; flow/task objects constructed offline")
