import subprocess
from importlib.metadata import version
from pathlib import Path
base = Path(__file__).parent
ruff = base / "venv" / "bin" / "ruff"
snippet = base / "snippet.py"
assert ruff.exists() and snippet.exists(), (ruff, snippet)
p = subprocess.run([str(ruff), "check", "--isolated", "--no-cache", str(snippet)],
                   capture_output=True, text=True, timeout=120)
out = p.stdout + p.stderr
assert p.returncode == 1, (p.returncode, out)
assert "F401" in out, out
print("PASS ruff", version("ruff"), "exit", p.returncode, "found F401 on synthetic snippet")
print(out.strip()[:500])
