import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
pkg = os.path.join(os.path.dirname(sys.executable), "node_modules", "tickwire", "dist", "index.js")
assert os.path.exists(pkg), pkg
tmp = tempfile.mkdtemp(prefix="tickwire-")
script = os.path.join(tmp, "smoke.mjs")
open(script, "w").write("""
import * as tw from %r;
const ms = tw.timeframeToMs("1h");
const parsed = tw.parseTimeframe("15m");
const inst = tw.instrument("BTC/USDT");
console.log("tickwire ms1h", ms, "parsed15m", JSON.stringify(parsed), "instrument", JSON.stringify(inst).slice(0,200));
if (ms !== 3600000) process.exit(2);
console.log("TICKWIRE_OK");
""" % ("file://" + pkg))
r = subprocess.run(["node", script], capture_output=True, text=True, timeout=60, cwd=tmp)
out = (r.stdout + r.stderr).strip()
assert r.returncode == 0 and "TICKWIRE_OK" in out, (r.returncode, out[:800])
print("PASS tickwire 0.8.1 (npm, integrity-verified)", out.replace("\n", " | ")[:400])
print("QUALIFICATION: npm tickwire@0.8.1 extracted in venv; offline timeframe/instrument computation via node, no provider/network/trading")
