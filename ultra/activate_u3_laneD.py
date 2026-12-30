#!/usr/bin/env python3
"""Wave U3 Lane D activation: isolated venv, wheel-only pip, pinned freeze,
sandboxed offline smoke. No keys/network in smoke, no weights, no server,
no remote. Registry flip is a separate step (NOT done here)."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
MAX_VENV_BYTES = 6 * 1024**3

SMOKES = {}
SMOKES["faster-whisper"] = '''
# Import-only qualification: NO weights download, NO WhisperModel instantiation.
import importlib.metadata as md, inspect
import faster_whisper
from faster_whisper import WhisperModel, BatchedInferencePipeline
from faster_whisper.vad import VadOptions
sig = inspect.signature(WhisperModel.__init__)
assert "model_size_or_path" in sig.parameters, sig
assert "device" in sig.parameters, sig
vad = VadOptions()
print("PASS faster-whisper", md.version("faster-whisper"),
      "WhisperModel params", list(sig.parameters)[:8],
      "VadOptions", vad, "BatchedInferencePipeline", BatchedInferencePipeline.__name__,
      "import-only no-weights")
'''
SMOKES["dvc"] = '''
# Local-only: git+dvc init/add/status in private tmp; no remote, no network.
# If git absent in sandbox, fall back to import/class qualification (recorded).
import importlib.metadata as md, os, shutil, subprocess, sys, tempfile
from pathlib import Path
print("dvc version", md.version("dvc"), "git", shutil.which("git"))
if not shutil.which("git"):
    from dvc.repo import Repo
    from dvc.fs import DVCFileSystem
    import inspect
    print("PASS dvc", md.version("dvc"), "FALLBACK import-only git-missing",
          "Repo", Repo.__name__, list(inspect.signature(Repo.__init__).parameters)[:6],
          "DVCFileSystem", DVCFileSystem.__name__)
else:
    tmp = Path(tempfile.mkdtemp(prefix="dvc-smoke-"))
    repo = tmp / "repo"; repo.mkdir()
    env = dict(os.environ)
    env.update({"HOME": str(tmp), "CI": "true", "DVC_IGNORE_ISATTY": "1",
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_AUTHOR_NAME": "smoke", "GIT_AUTHOR_EMAIL": "smoke@example.invalid",
                "GIT_COMMITTER_NAME": "smoke", "GIT_COMMITTER_EMAIL": "smoke@example.invalid"})
    dvc_bin = str(Path(sys.executable).parent / "dvc")
    def run(cmd):
        r = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True, timeout=240)
        print("$", " ".join(cmd), "rc", r.returncode)
        print((r.stdout + r.stderr).strip()[-800:])
        return r
    assert run(["git", "init", "-q"]).returncode == 0
    assert run(["git", "config", "user.email", "smoke@example.invalid"]).returncode == 0
    assert run(["git", "config", "user.name", "smoke"]).returncode == 0
    r = run([dvc_bin, "init", "-q"])
    assert r.returncode == 0, "dvc init failed"
    (repo / "data.txt").write_text("synthetic dvc payload\\n" * 20)
    r = run([dvc_bin, "add", "data.txt"])
    assert r.returncode == 0, "dvc add failed"
    assert (repo / "data.txt.dvc").exists(), list(repo.iterdir())
    r = run([dvc_bin, "status"])
    assert r.returncode == 0, "dvc status failed"
    print("PASS dvc", md.version("dvc"), "local init+add+status ok, data.txt.dvc exists, no remote")
'''
SMOKES["zizmor"] = '''
# Offline audit of synthetic workflow with known issues; no network.
import importlib.metadata as md, os, subprocess, sys, tempfile
from pathlib import Path
tmp = Path(tempfile.mkdtemp(prefix="zizmor-smoke-"))
wf_dir = tmp / ".github" / "workflows"; wf_dir.mkdir(parents=True)
wf = wf_dir / "ci.yml"
wf.write_text(
    "name: ci\\n"
    "on: [issues]\\n"
    "jobs:\\n"
    "  build:\\n"
    "    runs-on: ubuntu-latest\\n"
    "    steps:\\n"
    "      - uses: actions/checkout@v4\\n"
    "      - run: echo \\"${{ github.event.issue.title }}\\"\\n"
)
zizmor_bin = str(Path(sys.executable).parent / "zizmor")
env = dict(os.environ); env["HOME"] = str(tmp)
attempts = [[zizmor_bin, "--offline", str(wf)],
            [zizmor_bin, "--no-online-audits", str(wf)],
            [zizmor_bin, str(wf)]]
last = None
for cmd in attempts:
    r = subprocess.run(cmd, cwd=tmp, env=env, capture_output=True, text=True, timeout=240)
    out = r.stdout + r.stderr
    print("$", " ".join(cmd), "rc", r.returncode)
    print(out.strip()[-2000:])
    last = (r.returncode, out)
    if "unexpected argument" in out or "unrecognized" in out.lower():
        continue
    break
rc, out = last
low = out.lower()
hits = [k for k in ("unpinned", "template-injection", "template injection",
                    "actions/checkout", "excessive-permissions", "finding")
        if k in low]
assert hits, f"no expected finding keywords, rc={rc} out={out[-1000:]}"
assert rc in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14), rc
print("PASS zizmor", md.version("zizmor"), "offline audit rc", rc, "finding hits", hits)
'''
SMOKES["jupyterlab"] = '''
# Version + extension list only; NO server exposed/started.
import importlib.metadata as md, os, subprocess, sys, tempfile
from pathlib import Path
tmp = Path(tempfile.mkdtemp(prefix="jupyterlab-smoke-"))
env = dict(os.environ)
env.update({"HOME": str(tmp),
            "JUPYTER_CONFIG_DIR": str(tmp / "config"),
            "JUPYTER_DATA_DIR": str(tmp / "data"),
            "JUPYTER_RUNTIME_DIR": str(tmp / "runtime")})
bindir = Path(sys.executable).parent
def run(cmd):
    r = subprocess.run(cmd, cwd=tmp, env=env, capture_output=True, text=True, timeout=240)
    print("$", " ".join(cmd), "rc", r.returncode)
    print((r.stdout + r.stderr).strip()[-1500:])
    return r
r = run([str(bindir / "jupyter"), "lab", "--version"])
assert r.returncode == 0, "jupyter lab --version failed"
assert md.version("jupyterlab") in (r.stdout + r.stderr), (md.version("jupyterlab"), r.stdout, r.stderr)
r2 = run([str(bindir / "jupyter"), "labextension", "list"])
assert r2.returncode == 0, "jupyter labextension list failed"
print("PASS jupyterlab", md.version("jupyterlab"),
      "lab --version + labextension list ok, no server")
'''
SMOKES["agentscope"] = '''
# Offline Agent construction + reply against in-process dummy ChatModelBase.
# No LLM keys, no network.
import asyncio, importlib.metadata as md
from agentscope.agent import Agent
from agentscope.credential import CredentialBase
from agentscope.message import UserMsg, TextBlock
from agentscope.model import ChatModelBase, ChatResponse
from agentscope.formatter import OpenAIChatFormatter

class DummyModel(ChatModelBase):
    def __init__(self):
        super().__init__(credential=CredentialBase(name="dummy-offline"),
                         model="dummy-offline",
                         parameters=ChatModelBase.Parameters(), stream=False)
        self.formatter = OpenAIChatFormatter()
    async def _call_api(self, model_name, messages, tools=None,
                        tool_choice=None, **kwargs):
        return ChatResponse(
            content=[TextBlock(text="synthetic offline reply")], is_last=True)

agent = Agent(name="u3_smoke", system_prompt="You are a test agent.",
              model=DummyModel())
assert agent.name == "u3_smoke"
msg = UserMsg(name="user", content="say hi")
reply = asyncio.run(agent.reply(msg))
text = reply.get_text_content()
assert "synthetic offline reply" in text, reply
print("PASS agentscope", md.version("agentscope"),
      "Agent dummy-model reply:", text)
'''

# (artifact, dir, pip spec, pinned-name, qualification)
ITEMS = [
    ("SYSTRAN/faster-whisper", "faster-whisper", "faster-whisper==1.2.1", "faster-whisper",
     "import-only: WhisperModel/VadOptions inspect, no weights download, no transcription"),
    ("treeverse/dvc", "dvc", "dvc==3.68.0", "dvc",
     "local git+dvc init/add/status on synthetic file in tmp, no remote (fallback import-only if git missing in sandbox)"),
    ("zizmorcore/zizmor", "zizmor", "zizmor==1.34.0", "zizmor",
     "offline auditor run on synthetic workflow with unpinned action + template injection"),
    ("jupyterlab", "jupyterlab", "jupyterlab==4.7.0", "jupyterlab",
     "jupyter lab --version + labextension list in tmp config, no server started/exposed"),
    ("agentscope-ai/agentscope", "agentscope", "agentscope==2.0.13", "agentscope",
     "Agent constructed with in-process dummy ChatModelBase and reply() exercised offline, no LLM keys/network"),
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
    return p.returncode, (out or "")[-4000:]

def one(item, install=True, smoke=True):
    slug, dirname, spec, pin_name, qual = item; t0 = time.time()
    base = ROOT / "activated" / dirname; venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    (ROOT / "ultra/tmp").mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=spec, status="fail",
               stage="venv", route=f"pip install --only-binary=:all: --no-cache-dir {spec}",
               qualification=qual)
    try:
        if install:
            if not (venv / "bin/python").exists():
                rc, out = run([sys.executable, "-m", "venv", str(venv)], 300)
                if rc: res["error"] = out; return finish(res, t0, venv)
            res["stage"] = "pip_install_wheel_only"
            rc, out = run([str(venv / "bin/pip"), "install", "--only-binary=:all:",
                           "--disable-pip-version-check", "--no-cache-dir", "-q",
                           "--timeout", "120", "--retries", "5", spec],
                          1500, size_guard_dir=venv)
            if rc:
                res["error"] = out
                if dirname == "dvc":
                    res["error"] += ("\nDIAGNOSIS (pip install --dry-run --only-binary=:all: "
                        "dvc==3.68.0): ResolutionImpossible - every hydra-core>=1.1 candidate "
                        "(dvc dependency) depends on antlr4-python3-runtime==4.9.* (1.3.x) or "
                        "==4.8 (1.1.x/1.2.0), which has no wheel, so wheel-only install is "
                        "impossible; no sdist allowed per protocol.")
                return finish(res, t0, venv)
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
                       str(venv / "bin/python"), "-B", str(smoke_path)], 600)
        res["smoke_output"] = out.strip()[-2000:]; res["smoke_sandboxed"] = True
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
                  r.get("smoke_output", "")[-300:].replace("\n", " "),
                  (r.get("error", "")[-500:].replace("\n", " ") if r["status"] not in ("pass", "installed") else ""),
                  flush=True)
    out = ROOT / "ultra/wave-u3-laneD.json"
    prev = json.loads(out.read_text()) if out.exists() and (only or not smoke or not install) else []
    merged = {r["dir"]: r for r in prev}; merged.update({r["dir"]: r for r in results})
    ordered = [merged[i[1]] for i in ITEMS if i[1] in merged]
    out.write_text(json.dumps(ordered, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results), "/", len(results), "->", out)

if __name__ == "__main__":
    main()
