import importlib.metadata as md, os, pkgutil, subprocess, sys
import skillspector
mods = []
try:
    mods = [m.name for m in pkgutil.iter_modules(skillspector.__path__)]
except Exception:
    pass
exports = [n for n in dir(skillspector) if not n.startswith("_")]
bindir = os.path.dirname(sys.executable)
help_out = ""
for n in sorted(os.listdir(bindir)):
    if "skill" in n.lower():
        try:
            r = subprocess.run([os.path.join(bindir, n), "--help"], capture_output=True, text=True, timeout=60)
            help_out = (r.stdout + r.stderr).strip()[:300].replace("\n", " | ")
        except Exception as e:
            help_out = f"{type(e).__name__}: {e}"[:200]
        break
assert mods or exports or help_out, "empty package"
print("PASS skillspector", md.version("skillspector"), "submodules", mods[:20], "exports", exports[:20], "cli_help", help_out)
print("QUALIFICATION: import/inspect + CLI --help only; no skill scan run (LLM-backed analysis needs keys), no network")
