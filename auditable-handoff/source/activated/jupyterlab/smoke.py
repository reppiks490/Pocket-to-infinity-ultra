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
