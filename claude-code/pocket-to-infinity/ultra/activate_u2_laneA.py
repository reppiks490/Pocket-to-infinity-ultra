#!/usr/bin/env python3
"""Wave U2 Lane A activation: isolated venv, wheel-only pip, pinned freeze,
sandboxed offline smoke. No keys, no orders, no live quotes/trading.
Registry flip is a separate step (NOT done here)."""
import json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
MAX_VENV_BYTES = 6 * 1024**3
AIHF_TREE = ROOT / "references/installed/frontier/virattt-ai-hedge-fund"
# Deps from local tree pyproject.toml [tool.poetry.dependencies] (caret -> range),
# excluding optional x402 extra. poetry-core added for --no-build-isolation build.
AIHF_DEPS = [
    "langchain-anthropic==0.3.5", "langchain-openai>=0.3.5,<0.4.0",
    "langchain-deepseek>=0.1.2,<0.2.0", "langchain-google-genai>=2.0.11,<3.0.0",
    "langchain-xai>=0.2.5,<0.3.0", "pandas>=2.1.0,<3.0.0", "numpy>=1.24.0,<2.0.0",
    "python-dotenv==1.0.0", "matplotlib>=3.9.2,<4.0.0", "requests>=2.32.0,<3.0.0",
    "rich>=14.2.0,<15.0.0", "pydantic>=2.4.2,<3.0.0", "scipy>=1.11.0,<2.0.0",
    "pyyaml>=6.0.3,<7.0.0", "textual>=8.2.8,<9.0.0", "poetry-core",
]

SMOKES = {}
SMOKES["tradingmcp"] = '''
# Offline tool-list/construction only: import server, list registered MCP
# tools, call NONE of them (no live quotes / network).
import asyncio, importlib.metadata as md
from tradingmcp.server import mcp
assert mcp.name == "TradingMCP", mcp.name
tools = asyncio.run(mcp.list_tools())
names = sorted(t.name for t in tools)
assert len(names) >= 10, names
for expected in ("yahoo_price", "market_snapshot", "backtest_strategy",
                 "walk_forward_backtest_strategy", "smart_money_analysis"):
    assert expected in names, names
print("PASS tradingmcp", md.version("tradingmcp"), "tools", len(names), names)
'''
SMOKES["ai-hedge-fund"] = '''
# Local-tree aihf 2.7.2, synthetic/offline: cost model + broker models only.
import importlib.metadata as md
assert md.version("aihf") == "2.7.2", md.version("aihf")
from hedge_fund.brokers.costs import TradingCosts
from hedge_fund.brokers.models import Order, Position
c = TradingCosts()
buy = c.fill_price("buy", 100.0)   # 5bps half-spread, no impact
sell = c.fill_price("sell", 100.0)
assert abs(buy - 100.05) < 1e-9 and abs(sell - 99.95) < 1e-9, (buy, sell)
assert abs(c.commission(100) - 0.5) < 1e-9
assert c.impact(0.01, 0.02) > 0
o = Order(ticker="SYN", side="buy", quantity=10, price=100.0, adv=10000.0, volatility=0.02)
assert abs(o.participation - 0.001) < 1e-12
p = Position(ticker="SYN", shares=-5)
assert p.shares == -5
print("PASS ai-hedge-fund aihf", md.version("aihf"), "buy", buy, "sell", sell, "participation", o.participation)
'''
SMOKES["rdagent"] = '''
import rdagent
names=[n for n in dir(rdagent) if not n.startswith("_")]
print("PASS rdagent", getattr(rdagent,"__version__","?"), names[:20])
'''
SMOKES["neuralforecast"] = '''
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
'''
SMOKES["dspy"] = '''
import dspy
from dspy.utils.dummies import DummyLM
lm = DummyLM([{"answer": "42"}])
dspy.configure(lm=lm)
class QA(dspy.Signature):
    """Answer the question."""
    question: str = dspy.InputField()
    answer: str = dspy.OutputField()
pred = dspy.Predict(QA)(question="meaning of life?")
assert "42" in str(pred.answer), pred
print("PASS dspy DummyLM offline answer", pred.answer)
'''
SMOKES["autogen-agentchat"] = '''
# Offline AssistantAgent construction + run against a dummy in-process
# ChatCompletionClient (autogen-ext Replay client is not a dependency of
# autogen-agentchat, so the dummy is authored here). No network/keys.
import asyncio, importlib.metadata as md
from autogen_agentchat.agents import AssistantAgent
from autogen_core.models import (ChatCompletionClient, CreateResult,
                                 ModelFamily, RequestUsage)

class DummyClient(ChatCompletionClient):
    async def create(self, messages, **kwargs):
        return CreateResult(finish_reason="stop",
                            content="synthetic offline reply",
                            usage=RequestUsage(prompt_tokens=1, completion_tokens=3),
                            cached=False)
    async def create_stream(self, messages, **kwargs):
        yield "synthetic offline reply"
        yield await self.create(messages, **kwargs)
    async def close(self): pass
    def actual_usage(self): return RequestUsage(prompt_tokens=1, completion_tokens=3)
    def total_usage(self): return RequestUsage(prompt_tokens=1, completion_tokens=3)
    def count_tokens(self, messages, **kwargs): return 1
    def remaining_tokens(self, messages, **kwargs): return 1000
    @property
    def capabilities(self):
        return {"vision": False, "function_calling": False, "json_output": False}
    @property
    def model_info(self):
        return {"vision": False, "function_calling": False, "json_output": False,
                "family": ModelFamily.UNKNOWN, "structured_output": False}

agent = AssistantAgent(name="u2_smoke", model_client=DummyClient(),
                       system_message="You are a test agent.")
assert agent.name == "u2_smoke"
result = asyncio.run(agent.run(task="say hi"))
texts = [getattr(m, "content", "") for m in result.messages]
assert any("synthetic offline reply" in str(t) for t in texts), texts
print("PASS autogen-agentchat", md.version("autogen-agentchat"),
      "AssistantAgent dummy-client reply:", texts[-1])
'''

# (artifact slug, activated dir, pip spec or None for local tree, pinned-name)
ITEMS = [
    ("atilaahmettaner/tradingmcp", "tradingmcp", "tradingmcp==1.0.0", "tradingmcp"),
    ("virattt/ai-hedge-fund", "ai-hedge-fund", None, "aihf"),
    ("microsoft/RD-Agent", "rdagent", "rdagent", "rdagent"),
    ("Nixtla/neuralforecast", "neuralforecast", "neuralforecast", "neuralforecast"),
    ("stanfordnlp/dspy", "dspy", "dspy", "dspy"),
    ("microsoft/autogen", "autogen-agentchat", "autogen-agentchat", "autogen-agentchat"),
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

def run(cmd, timeout, size_guard_dir=None):
    """Run with scrubbed env; optionally kill if size_guard_dir exceeds cap."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, env=scrubbed_env())
    t0 = time.time(); aborted = False
    while True:
        try:
            out, _ = p.communicate(timeout=10)
            break
        except subprocess.TimeoutExpired:
            if time.time() - t0 > timeout:
                p.kill(); out, _ = p.communicate()
                return 124, (out or "")[-3000:] + f"\nTIMEOUT after {timeout}s"
            if size_guard_dir and dir_bytes(size_guard_dir) > MAX_VENV_BYTES:
                p.kill(); out, _ = p.communicate(); aborted = True
                return 125, (out or "")[-2000:] + "\nSIZE_ABORT venv exceeded ~6GB"
    return p.returncode, (out or "")[-3000:]

def one(item, install=True, smoke=True):
    slug, dirname, spec, pin_name = item; t0 = time.time()
    base = ROOT / "activated" / dirname; venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=spec or "aihf (local tree)",
               status="fail", stage="venv", route=None)
    try:
        if install:
            if not (venv / "bin/python").exists():
                rc, out = run([sys.executable, "-m", "venv", str(venv)], 300)
                if rc: res["error"] = out; return finish(res, t0)
            pip = [str(venv / "bin/pip"), "install", "--only-binary=:all:",
                   "--disable-pip-version-check", "--no-cache-dir", "-q"]
            if spec is None:
                res["route"] = ("local tree only (PyPI ai-hedge-fund NOT installed): "
                    "wheel-only deps from pyproject [tool.poetry.dependencies] ranges + poetry-core, "
                    "then pip install --no-deps --no-build-isolation <local tree>")
                res["stage"] = "pip_install_deps_wheel_only"
                rc, out = run(pip + AIHF_DEPS, 1200, size_guard_dir=venv)
                if rc: res["error"] = out; return finish(res, t0, venv)
                res["stage"] = "pip_install_local_tree_no_deps_no_build_isolation"
                rc, out = run([str(venv / "bin/pip"), "install", "--no-deps",
                               "--no-build-isolation", "--disable-pip-version-check",
                               "--no-cache-dir", "-q", str(AIHF_TREE)], 600,
                              size_guard_dir=venv)
                if rc: res["error"] = out; return finish(res, t0, venv)
            elif dirname == "neuralforecast":
                # Default PyPI torch on Linux pulls the CUDA bundle (multi-GB
                # nvidia-* wheels) and would breach the ~6GB venv cap; the
                # smoke is CPU-only, so pre-install CPU torch wheel-only from
                # the PyTorch CPU index, then neuralforecast wheel-only PyPI.
                res["route"] = ("pip install --only-binary=:all: --extra-index-url "
                    "https://download.pytorch.org/whl/cpu 'torch==2.9.1+cpu' (CPU build, "
                    "to stay under ~6GB venv cap; PyPI default is CUDA bundle), then "
                    "pip install --only-binary=:all: neuralforecast")
                res["stage"] = "pip_install_torch_cpu_wheel_only"
                rc, out = run(pip + ["--timeout", "120", "--retries", "10",
                    "--extra-index-url", "https://download.pytorch.org/whl/cpu",
                    "torch==2.9.1+cpu"],
                    1500, size_guard_dir=venv)
                if rc: res["error"] = out; return finish(res, t0, venv)
                res["stage"] = "pip_install_wheel_only"
                rc, out = run(pip + [spec], 1500, size_guard_dir=venv)
                if rc: res["error"] = out; return finish(res, t0, venv)
            else:
                res["route"] = f"pip install --only-binary=:all: {spec}"
                res["stage"] = "pip_install_wheel_only"
                rc, out = run(pip + [spec], 1500, size_guard_dir=venv)
                if rc:
                    res["error"] = out
                    if dirname == "rdagent":
                        res["error"] += ("\nDIAGNOSIS (pip install --dry-run "
                            "--only-binary=:all: rdagent==1.0.0): Could not find a "
                            "version that satisfies the requirement pandarallel "
                            "(from rdagent) (from versions: none) / No matching "
                            "distribution found for pandarallel — pandarallel "
                            "publishes no wheel, so wheel-only install is "
                            "impossible; resolver rejects rdagent 0.0.1-1.0.0.")
                    return finish(res, t0, venv)
        else:
            res["route"] = "smoke-only rerun (install from earlier phase, see requirements.lock.txt)"
        rc, freeze = run([str(venv / "bin/pip"), "freeze"], 120)
        (base / "requirements.lock.txt").write_text(freeze)
        res["pinned"] = [l for l in freeze.splitlines()
                         if l.lower().startswith(pin_name.lower() + "==")
                         or l.lower().startswith(pin_name.lower() + " @ ")]
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 2)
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
                      600 if dirname == "neuralforecast" else 300)
        res["smoke_output"] = out.strip()[-1500:]; res["smoke_sandboxed"] = True
        if rc or "PASS" not in out:
            res["error"] = out; return finish(res, t0, venv)
        res["status"] = "pass"; res["stage"] = "done"
    except Exception as e:
        res["error"] = repr(e)
    return finish(res, t0, venv)

def finish(res, t0, venv=None):
    res["seconds"] = round(time.time() - t0, 1)
    if venv and venv.exists() and "venv_gb" not in res:
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 2)
    return res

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
                  r.get("smoke_output", "")[:200].replace("\n", " "),
                  (r.get("error", "")[:400].replace("\n", " ") if r["status"] not in ("pass", "installed") else ""),
                  flush=True)
    out = ROOT / "ultra/wave-u2-laneA.json"
    prev = json.loads(out.read_text()) if out.exists() and only else []
    merged = {r["dir"]: r for r in prev}; merged.update({r["dir"]: r for r in results})
    # preserve ITEMS order
    ordered = [merged[i[1]] for i in ITEMS if i[1] in merged]
    out.write_text(json.dumps(ordered, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results), "/", len(results),
          "->", out)

if __name__ == "__main__":
    main()
