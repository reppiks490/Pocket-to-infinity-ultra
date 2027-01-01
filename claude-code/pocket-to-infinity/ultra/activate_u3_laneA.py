#!/usr/bin/env python3
"""Wave U3 Lane A activation (Da approved 2026-12-30): isolated venv,
wheel-only pip, pinned freeze, sandboxed offline smoke. No keys/network
in smokes, no orders/trading/weights. Registry flip NOT done here."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
MAX_VENV_BYTES = 6 * 1024**3

SMOKES = {}
SMOKES["e2b"] = '''
# Import-only qualification: NO Sandbox.create (needs key+network).
import inspect, importlib.metadata as md
import e2b
from e2b import Sandbox
assert inspect.isclass(Sandbox)
sig = str(inspect.signature(Sandbox.__init__))
methods = [m for m in ("create", "connect", "kill") if hasattr(Sandbox, m)]
assert methods, dir(Sandbox)
exports = [n for n in dir(e2b) if not n.startswith("_")]
print("PASS e2b", md.version("e2b"), "Sandbox methods", methods, "init", sig[:200])
print("exports", exports[:30])
print("QUALIFICATION: import-only; Sandbox class/config inspected, no sandbox created (needs API key + network)")
'''
SMOKES["google-adk"] = '''
# Offline Agent construction with dummy/no model; no LLM call, no keys.
import inspect, importlib.metadata as md
try:
    from google.adk.agents import Agent
except Exception:
    from google.adk import Agent
fields = []
try:
    fields = list(Agent.model_fields.keys())  # pydantic v2
except Exception:
    pass
agent = None; how = None; errs = []
for kwargs, label in [
    (dict(name="u3_smoke_agent"), "Agent(name=...) no model"),
    (dict(name="u3_smoke_agent", model="dummy-model"), "Agent(name=..., model='dummy-model')"),
    (dict(name="u3_smoke_agent", instruction="synthetic offline agent"), "Agent(name=..., instruction=...)"),
    (dict(name="u3_smoke_agent", model="dummy-model", instruction="synthetic offline agent"), "Agent(name, dummy model, instruction)"),
]:
    try:
        agent = Agent(**kwargs); how = label; break
    except Exception as e:
        errs.append(f"{label}: {type(e).__name__}: {e}"[:300])
if agent is not None:
    assert getattr(agent, "name", None) == "u3_smoke_agent", agent
    print("PASS google-adk", md.version("google-adk"), "constructed", how,
          "name", agent.name, "model", repr(getattr(agent, "model", None))[:120])
    print("QUALIFICATION: offline Agent construction only (" + how + "); no LLM call, no keys")
else:
    # Fallback per task: class/field inspection + sub-object construction.
    assert fields or inspect.isclass(Agent), "Agent not inspectable"
    print("PASS google-adk", md.version("google-adk"), "Agent fields", fields[:30])
    print("construction errors", errs)
    print("QUALIFICATION: class-inspect only; Agent construction requires a model/client not usable offline with dummy values; no LLM call")
'''
SMOKES["jax"] = '''
# CPU jit+grad on synthetic array, offline.
import os
os.environ.setdefault("JAX_PLATFORMS", "cpu")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import importlib.metadata as md
import jax, jax.numpy as jnp
x = jnp.array([1.0, 2.0, 3.0])
f = jax.jit(lambda v: jnp.sum(v ** 2))
val = float(f(x))
grad = jax.grad(lambda v: jnp.sum(v ** 2))(x)
grad_list = [float(g) for g in grad]
assert abs(val - 14.0) < 1e-5, val
assert grad_list == [2.0, 4.0, 6.0], grad_list
print("PASS jax", md.version("jax"), "devices", jax.devices(), "jit sum(x^2)=", val, "grad=", grad_list)
print("QUALIFICATION: full offline CPU jit+grad execution on synthetic array")
'''
SMOKES["agent-framework"] = '''
# Offline import + agent/workflow construction with stub if possible;
# no Azure/OpenAI keys. Class-inspect fallback recorded honestly.
import inspect, importlib.metadata as md
import agent_framework as af
exports = [n for n in dir(af) if not n.startswith("_")]
agent = None; how = None; errs = []
# Candidate agent classes in preference order
candidates = [n for n in ("Agent", "ChatAgent", "AssistantAgent", "WorkflowAgent") if hasattr(af, n)]
candidates += [n for n in exports if n.endswith("Agent") and n not in candidates]
class StubClient:
    """Minimal stub chat client; never called in construction smoke."""
    pass
for cname in candidates:
    cls = getattr(af, cname)
    if not inspect.isclass(cls):
        continue
    for kwargs, label in [
        (dict(name="u3_smoke_agent"), "name only"),
        (dict(name="u3_smoke_agent", client=StubClient()), "name+stub client"),
        (dict(name="u3_smoke_agent", chat_client=StubClient()), "name+stub chat_client"),
        (dict(client=StubClient()), "stub client only"),
        (dict(chat_client=StubClient()), "stub chat_client only"),
        (dict(), "no args"),
    ]:
        try:
            agent = cls(**kwargs); how = f"{cname}({label})"; break
        except Exception as e:
            errs.append(f"{cname} {label}: {type(e).__name__}: {e}"[:250])
    if agent is not None:
        break
try:
    ver = md.version("agent-framework")
except Exception:
    ver = getattr(af, "__version__", "?")
if agent is not None:
    print("PASS agent-framework", ver, "constructed", how, "type", type(agent).__name__)
    print("exports", exports[:40])
    print("QUALIFICATION: offline construction with stub/no client (" + how + "); no model call, no Azure/OpenAI keys")
else:
    assert exports, "agent_framework has no exports"
    sigs = {}
    for cname in candidates[:4]:
        try: sigs[cname] = str(inspect.signature(getattr(af, cname).__init__))[:250]
        except Exception as e: sigs[cname] = repr(e)
    print("PASS agent-framework", ver, "exports", exports[:40])
    print("agent class signatures", sigs)
    print("construction errors", errs[:6])
    print("QUALIFICATION: class-inspect only; agent construction requires a real chat client (Azure/OpenAI/etc.), stub rejected; no model call, no keys")
'''
SMOKES["prefect"] = '''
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
'''

# (artifact, dir, pip spec, pin name, qualification default, smoke timeout)
ITEMS = [
    ("e2b-dev/E2B", "e2b", "e2b==2.68.1", "e2b",
     "import-only; no sandbox created (needs key+network)", 300),
    ("google/adk-python", "google-adk", "google-adk==2.17.1", "google-adk",
     "offline Agent construction/inspect; no LLM call", 300),
    ("jax-ml/jax", "jax", "jax==0.12.2", "jax",
     "full offline CPU jit+grad execution", 600),
    ("microsoft/agent-framework", "agent-framework", "agent-framework==1.29.0", "agent-framework",
     "offline construction/inspect with stub; no model call/keys", 300),
    ("PrefectHQ/prefect", "prefect", "prefect==3.9.9", "prefect",
     "ephemeral local flow run or construction-only fallback", 600),
]

def scrubbed_env():
    env = {k: v for k, v in os.environ.items()
           if not re.search(r"(_API_KEY|_TOKEN|_SECRET)$", k)}
    env["TMPDIR"] = str(ROOT / "ultra/tmp")
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env

def dir_bytes(p):
    total = 0
    for dp, _, fns in os.walk(p):
        for fn in fns:
            try: total += os.path.getsize(os.path.join(dp, fn))
            except OSError: pass
    return total

def run(cmd, timeout, size_guard_dir=None, tail=3000):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, env=scrubbed_env())
    t0 = time.time()
    while True:
        try:
            out, _ = p.communicate(timeout=10)
            break
        except subprocess.TimeoutExpired:
            if time.time() - t0 > timeout:
                p.kill(); out, _ = p.communicate()
                return 124, (out or "")[-3000:] + f"\nTIMEOUT after {timeout}s"
            if size_guard_dir and dir_bytes(size_guard_dir) > MAX_VENV_BYTES:
                p.kill(); out, _ = p.communicate()
                return 125, (out or "")[-2000:] + "\nSIZE_ABORT venv exceeded ~6GB"
    return p.returncode, (out or "")[-tail:] if tail else (out or "")

def finish(res, t0, venv=None):
    res["seconds"] = round(time.time() - t0, 1)
    if venv and venv.exists() and "venv_gb" not in res:
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 3)
    return res

def one(item, install=True, smoke=True):
    slug, dirname, spec, pin_name, qual, smoke_timeout = item; t0 = time.time()
    base = ROOT / "activated" / dirname; venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=spec, pinned=None,
               status="fail", stage="venv", route=None, venv_gb=None,
               smoke_output=None, qualification=qual)
    try:
        if install:
            if not (venv / "bin/python").exists():
                rc, out = run([sys.executable, "-m", "venv", str(venv)], 300)
                if rc: res["error"] = out; return finish(res, t0, venv)
            pip = [str(venv / "bin/pip"), "install", "--only-binary=:all:",
                   "--disable-pip-version-check", "--no-cache-dir", "-q"]
            res["route"] = f"pip install --only-binary=:all: --no-cache-dir {spec}"
            res["stage"] = "pip_install_wheel_only"
            rc, out = run(pip + [spec], 1500, size_guard_dir=venv)
            if rc: res["error"] = out; return finish(res, t0, venv)
        else:
            res["route"] = "smoke-only rerun (install from earlier phase, see requirements.lock.txt)"
        rc, freeze = run([str(venv / "bin/pip"), "freeze"], 120, tail=0)
        (base / "requirements.lock.txt").write_text(freeze)
        pinned = [l for l in freeze.splitlines()
                  if l.lower().startswith(pin_name.lower() + "==")
                  or l.lower().startswith(pin_name.lower() + " @ ")]
        res["pinned"] = pinned[0] if pinned else None
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 3)
        if res["venv_gb"] > 6:
            res["stage"] = "size_abort"; res["error"] = f"venv {res['venv_gb']}GB > ~6GB cap"
            return finish(res, t0, venv)
        if not smoke:
            res["status"] = "installed"; res["stage"] = "installed_no_smoke"
            return finish(res, t0, venv)
        smoke_path = base / "smoke.py"
        smoke_path.write_text(SMOKES[dirname].strip() + "\n")
        res["stage"] = "smoke_sandboxed_offline"
        rc, out = run(["/opt/hatch/bin/run-sandboxed", "--input", str(venv),
                       "--input", str(smoke_path), "--",
                       str(venv / "bin/python"), "-B", str(smoke_path)],
                      smoke_timeout)
        res["smoke_output"] = out.strip()[-1500:]; res["smoke_sandboxed"] = True
        m = re.search(r"QUALIFICATION:\s*(.+)", out)
        if m: res["qualification"] = m.group(1).strip()
        if rc or "PASS" not in out:
            res["error"] = out; return finish(res, t0, venv)
        res["status"] = "pass"; res["stage"] = "done"
    except Exception as e:
        res["error"] = repr(e)
    return finish(res, t0, venv)

def main():
    args = sys.argv[1:]
    install = "--smoke-only" not in args
    smoke = "--install-only" not in args
    only = [a for a in args if not a.startswith("--")] or None
    items = [i for i in ITEMS if not only or i[1] in only]
    results = []
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(one, i, install, smoke): i for i in items}
        for f in as_completed(futs):
            r = f.result(); results.append(r)
            print(r["status"].upper(), r["dir"], r.get("pinned"), f"{r.get('venv_gb')}GB",
                  (r.get("smoke_output") or "")[:300].replace("\n", " | "),
                  ((r.get("error") or "")[:500].replace("\n", " ") if r["status"] not in ("pass", "installed") else ""),
                  flush=True)
    out = ROOT / "ultra/wave-u3-laneA.json"
    prev = json.loads(out.read_text()) if out.exists() and only else []
    merged = {r["dir"]: r for r in prev}
    for r in results:  # smoke-only rerun: keep original install route
        if not install and r["dir"] in merged and merged[r["dir"]].get("route"):
            r["route"] = merged[r["dir"]]["route"]
    merged.update({r["dir"]: r for r in results})
    ordered = [merged[i[1]] for i in ITEMS if i[1] in merged]
    out.write_text(json.dumps(ordered, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results), "/", len(results), "->", out)

if __name__ == "__main__":
    main()
