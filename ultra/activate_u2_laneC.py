#!/usr/bin/env python3
"""Wave U2 lane C activation: isolated venv, wheel-only pip, pinned freeze,
sandboxed offline smoke. No keys, no orders, no live trading, no registry flip.
TradingAgents is TypeScript: copy tree, npm ci --ignore-scripts, build, --help smoke."""
import json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
TMP = ROOT / "ultra/tmp"; TMP.mkdir(parents=True, exist_ok=True)

SMOKES = {}
SMOKES["aider-chat"] = '''
import importlib.metadata as md
import aider
v = md.version("aider-chat")
assert v
print("PASS aider-chat", v, getattr(aider, "__version__", ""))
'''
SMOKES["browser-use"] = '''
import os
os.environ["BROWSER_USE_SETUP_LOGGING"] = "false"
os.environ["ANONYMIZED_TELEMETRY"] = "false"
import importlib.metadata as md
# 1.0 API: lazy top-level exports (dir() does not list them); no launch, no keys.
from browser_use import Agent, Browser, Tools
assert Agent is not None and Browser is not None
tools = Tools()
browser = Browser("chromium", headless=True)  # config-only ctor; start() never called
assert browser.kind == "chromium" and browser.headless is True
print("PASS browser-use", md.version("browser-use"),
      "constructed Tools+Browser('chromium',headless=True) not started",
      type(tools).__name__, type(browser).__name__)
'''
SMOKES["graphiti-core"] = '''
import importlib.metadata as md
import graphiti_core
from graphiti_core import Graphiti
assert Graphiti is not None
constructed = None
try:
    from graphiti_core.nodes import EntityNode
    node = EntityNode(name="synthetic-entity", group_id="smoke")
    assert node.name == "synthetic-entity"
    constructed = "EntityNode"
except Exception as e:
    constructed = f"EntityNode-failed:{type(e).__name__}"
print("PASS graphiti-core", md.version("graphiti-core"), "constructed", constructed)
'''
SMOKES["smolagents"] = '''
import importlib.metadata as md
from smolagents import CodeAgent, tool
from smolagents.models import Model, ChatMessage
try:
    from smolagents.models import MessageRole
    ROLE = MessageRole.ASSISTANT
except Exception:
    ROLE = "assistant"

class Dummy(Model):
    def generate(self, messages, stop_sequences=None, **kwargs):
        return ChatMessage(role=ROLE, content="Thought: done.\\n```py\\nfinal_answer(42)\\n```<end_code>")

@tool
def add(a: int, b: int) -> int:
    """Add two integers.

    Args:
        a: first integer
        b: second integer
    """
    return a + b

assert add(20, 22) == 42
try:
    agent = CodeAgent(tools=[add], model=Dummy(), max_steps=3, verbosity_level=0)
    out = agent.run("Return the answer 42.")
    assert str(out).strip() == "42", out
    mode = f"dummy-agent out={out}"
except Exception as e:
    # Fallback per task: import + tool construction already proven above.
    mode = f"import+tool only (dummy agent failed: {type(e).__name__}: {e})"
print("PASS smolagents", md.version("smolagents"), mode)
'''
SMOKES["dagster"] = '''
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
'''

PY_ITEMS = [
    ("Aider-AI/aider", "aider-chat", "aider-chat"),
    ("browser-use/browser-use", "browser-use", "browser-use"),
    ("getzep/graphiti", "graphiti-core", "graphiti-core"),
    ("huggingface/smolagents", "smolagents", "smolagents"),
    ("dagster-io/dagster", "dagster", "dagster"),
]

def scrubbed_env(extra=None):
    env = {k: v for k, v in os.environ.items()
           if not re.search(r"(_API_KEY|_TOKEN|_SECRET)$", k.upper())}
    env["TMPDIR"] = str(TMP)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["DAGSTER_TELEMETRY_ENABLED"] = "false"
    env["DO_NOT_TRACK"] = "1"
    env["CI"] = "1"
    if extra:
        env.update(extra)
    return env

def run(cmd, timeout, cwd=None):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                       env=scrubbed_env(), cwd=cwd, stdin=subprocess.DEVNULL)
    return p.returncode, (p.stdout + p.stderr)

def one_py(item):
    slug, dirname, pkg = item; t0 = time.time()
    base = ROOT / "activated" / dirname; venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=pkg, status="fail", stage="venv",
               pinned=[], smoke_output="", error="")
    try:
        if not (venv / "bin/python").exists():
            rc, out = run([sys.executable, "-m", "venv", str(venv)], 300)
            if rc: res["error"] = out[-3000:]; return finish(res, t0)
        res["stage"] = "pip_install_wheel_only"
        rc, out = run([str(venv / "bin/pip"), "install", "--only-binary=:all:",
                       "--disable-pip-version-check", "-q", pkg], 1200)
        if rc: res["error"] = out[-3000:]; return finish(res, t0)
        rc, freeze = run([str(venv / "bin/pip"), "freeze"], 120)
        (base / "requirements.lock.txt").write_text(freeze)
        norm = pkg.lower().replace("_", "-")
        res["pinned"] = [l for l in freeze.splitlines()
                         if l.lower().replace("_", "-").startswith(norm + "==")]
        smoke_path = base / "smoke.py"
        smoke_path.write_text(SMOKES[dirname].strip() + "\n")
        res["stage"] = "smoke_sandboxed_offline"
        rc, out = run(["/opt/hatch/bin/run-sandboxed", "--input", str(venv),
                       "--input", str(smoke_path), "--",
                       str(venv / "bin/python"), "-B", str(smoke_path)], 300)
        pass_lines = [l for l in out.splitlines() if "PASS" in l]
        res["smoke_output"] = pass_lines[-1].strip() if pass_lines else out.strip()[-1500:]
        res["smoke_sandboxed"] = True
        if rc or "PASS" not in out:
            res["error"] = out[-3000:]; return finish(res, t0)
        res["status"] = "pass"; res["stage"] = "done"; res["error"] = ""
    except subprocess.TimeoutExpired:
        res["error"] = f"timeout at {res['stage']}"
    except Exception as e:
        res["error"] = repr(e)
    return finish(res, t0)

def finish(res, t0):
    res["seconds"] = round(time.time() - t0, 1)
    return res

def one_ts():
    slug = "TauricResearch/TradingAgents"; dirname = "tradingagents"
    t0 = time.time()
    src = ROOT / "references/installed/frontier/TauricResearch-TradingAgents"
    base = ROOT / "activated" / dirname; app = base / "app"
    res = dict(artifact=slug, dir=dirname, package="tradingagents (TypeScript, private)",
               status="fail", stage="copy", pinned=[], smoke_output="", error="")
    try:
        rc, node_v = run(["node", "--version"], 30)
        node_v = node_v.strip()
        res["node_version"] = node_v
        major = int(re.search(r"v(\d+)", node_v).group(1)) if re.search(r"v(\d+)", node_v) else 0
        pkg_json = json.loads((src / "package.json").read_text())
        res["pinned"] = [f"{pkg_json['name']}@{pkg_json['version']}", f"node {node_v}",
                         f"engines {pkg_json.get('engines')}"]
        if major < 22:
            res["status"] = "blocked"
            res["error"] = f"node {node_v} < required >=22"
            return finish(res, t0)
        if not (app / "package.json").exists():
            base.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, app, ignore=shutil.ignore_patterns(".git"))
        res["stage"] = "npm_ci_ignore_scripts"
        if not (app / "node_modules").exists():
            rc, out = run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                          1200, cwd=str(app))
            res["npm_ci_tail"] = out.strip()[-800:]
            if rc: res["error"] = out[-3000:]; return finish(res, t0)
        res["stage"] = "npm_run_build"
        rc, out = run(["npm", "run", "build"], 900, cwd=str(app))
        res["build_tail"] = out.strip()[-800:]
        if rc: res["error"] = out[-3000:]; return finish(res, t0)
        entry = app / "dist/cli/main.js"
        if not entry.exists():
            res["error"] = f"build ok but entry missing: {entry}"
            return finish(res, t0)
        res["stage"] = "smoke_sandboxed_offline"
        rc, out = run(["/opt/hatch/bin/run-sandboxed", "--input", str(app), "--",
                       "/usr/bin/node", str(entry), "--help"], 120)
        res["smoke_output"] = out.strip()[-1500:]
        res["smoke_sandboxed"] = True
        res["smoke_rc"] = rc
        if rc != 0 or not out.strip():
            # Record exact blocker; try --version sandboxed as alternate probe.
            rc2, out2 = run(["/opt/hatch/bin/run-sandboxed", "--input", str(app), "--",
                             "/usr/bin/node", str(entry), "--version"], 120)
            res["smoke_version_rc"] = rc2
            res["smoke_version_output"] = out2.strip()[-1500:]
            if rc2 == 0 and out2.strip():
                res["smoke_output"] = out2.strip()[-1500:]
            else:
                res["error"] = (f"--help rc={rc}: {out[-1200:]} | "
                                f"--version rc={rc2}: {out2[-1200:]}")
                return finish(res, t0)
        # PASS for TS = exit 0 with help/version output (no PASS marker in CLI).
        res["status"] = "pass"; res["stage"] = "done"; res["error"] = ""
    except subprocess.TimeoutExpired:
        res["error"] = f"timeout at {res['stage']}"
        res["status"] = "blocked" if res["stage"].startswith("smoke") else "fail"
    except Exception as e:
        res["error"] = repr(e)
    return finish(res, t0)

def main():
    only = sys.argv[1:] or None
    results = []
    py_items = [i for i in PY_ITEMS if not only or i[1] in only]
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(one_py, i): i[1] for i in py_items}
        if not only or "tradingagents" in only:
            futs[ex.submit(one_ts)] = "tradingagents"
        for f in as_completed(futs):
            r = f.result(); results.append(r)
            print(r["status"].upper(), r["dir"], r.get("pinned"),
                  (r.get("smoke_output", "")[:200].replace("\n", " ")),
                  (r.get("error", "")[:400].replace("\n", " ") if r["status"] != "pass" else ""),
                  flush=True)
    out = ROOT / "ultra/wave-u2-laneC.json"
    prev = json.loads(out.read_text()) if out.exists() and only else []
    if isinstance(prev, dict): prev = prev.get("results", [])
    merged = {r["dir"]: r for r in prev}; merged.update({r["dir"]: r for r in results})
    ordered = [merged[k] for k in
               ["aider-chat", "browser-use", "graphiti-core", "smolagents", "dagster", "tradingagents"]
               if k in merged]
    out.write_text(json.dumps(ordered, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results), "/", len(results))

if __name__ == "__main__":
    main()
