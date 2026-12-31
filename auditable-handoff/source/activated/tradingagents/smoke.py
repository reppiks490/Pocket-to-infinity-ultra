import subprocess, pathlib
app = pathlib.Path(__file__).parent / "app"
p = subprocess.run(["/usr/bin/node", str(app/"dist/cli/main.js"), "--help"], capture_output=True, text=True, timeout=60)
out = p.stdout + p.stderr
assert p.returncode == 0, out[-2000:]
assert "usage" in out.lower() or "tradingagents" in out.lower(), out[:500]
print("PASS tradingagents 1.0.4 cli --help exit 0")
print(out[:300].replace("\n"," | "))
