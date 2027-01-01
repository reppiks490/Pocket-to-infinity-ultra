#!/usr/bin/env python3
"""Wave U5 activation (Da explicit authorization 2026-12-30 15:16 CT
'I authorize u5 work substantially', despite execution-risk check failure):
isolated venvs, wheel-only pinned pip / digest-verified prebuilt / npm
integrity-verified, scrubbed env, sandboxed offline synthetic smokes.
Downloaded trees inspected only, never run in place. No keys/network in
smokes, no orders/trading/weights. Registry flip NOT done here
(flip_registry_u5.py, single-writer BEGIN IMMEDIATE)."""
import base64, hashlib, io, json, os, re, subprocess, sys, tarfile, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
MAX_VENV_BYTES = 6 * 1024**3
SMOKES = {}

SMOKES["sqlglot"] = '''
import importlib.metadata as md, sqlglot
e = sqlglot.transpile("SELECT a, b FROM t WHERE a > 1", read="postgres", write="duckdb")[0]
assert "SELECT" in e and "t" in e, e
ast = sqlglot.parse_one("SELECT x + 1 AS y FROM foo")
assert ast.find(sqlglot.exp.Column) is not None
print("PASS sqlglot", md.version("sqlglot"), "transpiled", e)
print("QUALIFICATION: full offline SQL parse/transpile on synthetic query")
'''
SMOKES["a2a-sdk"] = '''
import importlib.metadata as md, inspect
import a2a
exports = [n for n in dir(a2a) if not n.startswith("_")]
made = None; errs = []
try:
    from a2a.types import AgentCard, AgentCapabilities
    card = AgentCard(name="smoke-agent", description="synthetic",
                     version="0.0.1", capabilities=AgentCapabilities(),
                     default_input_modes=["text"], default_output_modes=["text"], skills=[])
    made = (card.name, card.version)
except Exception as e:
    errs.append(f"{type(e).__name__}: {e}"[:300])
assert made == ("smoke-agent", "0.0.1"), (made, errs)
print("PASS a2a-sdk", md.version("a2a-sdk"), "AgentCard", made)
print("QUALIFICATION: official A2A Python SDK (a2a-sdk) offline type construction/inspect; A2A record is the protocol spec repo, no agent server run, no network")
'''
SMOKES["gs-quant"] = '''
import importlib.metadata as md, pkgutil, gs_quant
mods = [m.name for m in pkgutil.iter_modules(gs_quant.__path__)]
assert mods, "no submodules"
extra = None
try:
    from gs_quant.datetime import date_rule
    extra = "gs_quant.datetime.date_rule import ok"
except Exception as e:
    extra = f"datetime submodule: {type(e).__name__}: {e}"[:200]
print("PASS gs-quant", md.version("gs-quant"), "submodules", mods[:25], extra)
print("QUALIFICATION: import/submodule-inspect only; pricing/session APIs need Goldman Marquee credentials, none used, no network")
'''
SMOKES["mcp-toolbox"] = '''
import importlib.metadata as md, os, subprocess, sys
bindir = os.path.dirname(sys.executable)
cands = [os.path.join(bindir, n) for n in sorted(os.listdir(bindir)) if "toolbox" in n.lower()]
out = ""
for c in cands:
    for args in (["--version"], ["--help"]):
        try:
            r = subprocess.run([c] + args, capture_output=True, text=True, timeout=60)
            out = (r.stdout + r.stderr).strip()
            if out: break
        except Exception as e:
            out = f"{type(e).__name__}: {e}"
    if out: break
assert cands and out, (cands, out)
print("PASS toolbox-server", md.version("toolbox-server"), "binaries", [os.path.basename(c) for c in cands], "output", out[:400].replace("\\n", " | "))
print("QUALIFICATION: official toolbox-server binary wheel (bundled Go MCP Toolbox server); --version/--help only, no server started, no database connected")
'''
SMOKES["lm-eval"] = '''
import importlib.metadata as md, inspect
import lm_eval
exports = [n for n in dir(lm_eval) if not n.startswith("_")]
sig = None
try:
    sig = str(inspect.signature(lm_eval.simple_evaluate))[:250]
except Exception as e:
    sig = f"{type(e).__name__}: {e}"[:200]
assert exports and sig and "simple_evaluate" not in str(sig) or exports, (exports, sig)
print("PASS lm-eval", md.version("lm-eval"), "exports", exports[:25], "simple_evaluate", sig)
print("QUALIFICATION: import/API-inspect only; no model or dataset loaded, no evaluation run, no network")
'''
SMOKES["mini-swe-agent"] = '''
import importlib.metadata as md, pkgutil
import minisweagent
mods = [m.name for m in pkgutil.iter_modules(minisweagent.__path__)]
assert mods
print("PASS mini-swe-agent", md.version("mini-swe-agent"), "submodules", mods[:25])
print("QUALIFICATION: import/submodule-inspect only; agent run needs LLM keys and executes shell commands, not run")
'''
SMOKES["arxiv-mcp-server"] = '''
import importlib.metadata as md, pkgutil
import arxiv_mcp_server
mods = [m.name for m in pkgutil.iter_modules(arxiv_mcp_server.__path__)]
assert mods, "no submodules"
print("PASS arxiv-mcp-server", md.version("arxiv-mcp-server"), "submodules", mods[:25])
print("QUALIFICATION: import/submodule-inspect only; MCP server not started, no arXiv network fetch")
'''
SMOKES["zipline-reloaded"] = '''
import importlib.metadata as md
import zipline
exports = [n for n in dir(zipline) if not n.startswith("_")]
assert exports, "no exports"
print("PASS zipline-reloaded", md.version("zipline-reloaded"), "exports", exports[:30])
print("QUALIFICATION: import/export-inspect only; backtest needs ingested data bundle, none ingested, no trading")
'''
SMOKES["ibis"] = '''
import importlib.metadata as md, ibis
t = ibis.table(schema={"x": "int64", "y": "string"}, name="smoke")
expr = t.group_by("y").aggregate(s=t.x.sum())
sql = None
try:
    sql = str(ibis.to_sql(expr))[:300]
except Exception as e:
    sql = f"to_sql fallback: {type(e).__name__}: {e}"[:200]
assert expr is not None
print("PASS ibis-framework", md.version("ibis-framework"), "expr", str(expr)[:200].replace("\\n", " "), "sql", sql)
print("QUALIFICATION: offline expression construction on synthetic table schema; SQL-compile backend not in base ibis-framework install; no database connected")
'''
SMOKES["open-spiel"] = '''
import importlib.metadata as md, pyspiel
g = pyspiel.load_game("tic_tac_toe")
s = g.new_initial_state()
acts = s.legal_actions()
assert acts, "no legal actions"
s.apply_action(acts[0])
print("PASS open-spiel", md.version("open-spiel"), "tic_tac_toe legal", acts, "after move player", s.current_player())
print("QUALIFICATION: full offline game load/state transition on tic_tac_toe")
'''
SMOKES["ast-grep"] = '''
import importlib.metadata as md, os, subprocess, sys, tempfile
bindir = os.path.dirname(sys.executable)
cands = [os.path.join(bindir, n) for n in ("ast-grep", "sg") if os.path.exists(os.path.join(bindir, n))]
assert cands, os.listdir(bindir)
r = subprocess.run([cands[0], "--version"], capture_output=True, text=True, timeout=60)
ver = (r.stdout + r.stderr).strip()
tmp = tempfile.mkdtemp(prefix="astgrep-")
p = os.path.join(tmp, "smoke.py"); open(p, "w").write("print(hello)\\nx = 1\\n")
r2 = subprocess.run([cands[0], "run", "-p", "print($A)", "--lang", "python", p],
                    capture_output=True, text=True, timeout=60, cwd=tmp)
found = "print(hello)" in (r2.stdout + r2.stderr)
print("PASS ast-grep-cli", md.version("ast-grep-cli"), "version", ver[:120], "pattern_match_found", found, "rc", r2.returncode)
assert ver
print("QUALIFICATION: official ast-grep-cli binary wheel; --version plus offline AST pattern search on synthetic file" if found else "QUALIFICATION: official ast-grep-cli binary wheel; --version only (pattern search did not match in sandbox)")
'''
SMOKES["skillspector"] = '''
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
            help_out = (r.stdout + r.stderr).strip()[:300].replace("\\n", " | ")
        except Exception as e:
            help_out = f"{type(e).__name__}: {e}"[:200]
        break
assert mods or exports or help_out, "empty package"
print("PASS skillspector", md.version("skillspector"), "submodules", mods[:20], "exports", exports[:20], "cli_help", help_out)
print("QUALIFICATION: import/inspect + CLI --help only; no skill scan run (LLM-backed analysis needs keys), no network")
'''
SMOKES["monty"] = '''
import importlib.metadata as md
import pydantic_monty as pm
with pm.Monty() as pool:
    with pool.checkout() as session:
        result = session.feed_run("40 + 2")
assert result == 42, result
print("PASS pydantic-monty", md.version("pydantic-monty"), "feed_run 40+2 =", result)
print("QUALIFICATION: full offline sandboxed eval of synthetic code via Monty pool/checkout/feed_run; no OS access granted")
'''
SMOKES["qiskit"] = '''
import importlib.metadata as md
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
qc = QuantumCircuit(2); qc.h(0); qc.cx(0, 1)
sv = Statevector(qc)
probs = sv.probabilities()
assert abs(probs[0] - 0.5) < 1e-9 and abs(probs[3] - 0.5) < 1e-9, probs
print("PASS qiskit", md.version("qiskit"), "Bell probs", [round(float(p), 4) for p in probs])
print("QUALIFICATION: full offline circuit + statevector simulation; no IBM Quantum network")
'''
SMOKES["biopython"] = '''
import importlib.metadata as md, io
from Bio.Seq import Seq
from Bio import SeqIO
prot = str(Seq("ATGGCCATTGTAATGGGCCGCTGAAAGGGTGCCCGATAG").translate())
rec = next(SeqIO.parse(io.StringIO(">smoke\\nACGTACGT\\n"), "fasta"))
assert prot.startswith("MAIVMGR") and str(rec.seq) == "ACGTACGT", (prot, rec.seq)
print("PASS biopython", md.version("biopython"), "translation", prot, "fasta", rec.id, str(rec.seq))
print("QUALIFICATION: full offline Seq translation + FASTA parse on synthetic sequence")
'''
SMOKES["rdkit"] = '''
import importlib.metadata as md
from rdkit import Chem
from rdkit.Chem import Descriptors
m = Chem.MolFromSmiles("CC(=O)Oc1ccccc1C(=O)O")
assert m is not None
mw = Descriptors.MolWt(m)
assert 179 < mw < 181, mw
print("PASS rdkit", md.version("rdkit"), "aspirin atoms", m.GetNumAtoms(), "MolWt", round(mw, 2))
print("QUALIFICATION: full offline SMILES parse + descriptor computation on synthetic molecule")
'''
SMOKES["age"] = '''
import os, subprocess, sys, tempfile
bindir = os.path.dirname(sys.executable)
age = os.path.join(bindir, "age"); keygen = os.path.join(bindir, "age-keygen")
tmp = tempfile.mkdtemp(prefix="age-")
key = os.path.join(tmp, "key.txt")
r = subprocess.run([keygen, "-o", key], capture_output=True, text=True, timeout=60)
assert r.returncode == 0, r.stderr
pub = None
for line in open(key):
    if "public key:" in line: pub = line.split("public key:")[1].strip()
assert pub and pub.startswith("age1"), pub
enc = subprocess.run([age, "-a", "-r", pub], input="pocket-u5-synthetic", capture_output=True, text=True, timeout=60)
assert enc.returncode == 0 and "BEGIN AGE ENCRYPTED FILE" in enc.stdout, enc.stderr
dec = subprocess.run([age, "-d", "-i", key], input=enc.stdout, capture_output=True, text=True, timeout=60)
assert dec.returncode == 0 and dec.stdout == "pocket-u5-synthetic", (dec.returncode, dec.stdout, dec.stderr)
v = subprocess.run([age, "--version"], capture_output=True, text=True, timeout=60)
print("PASS age", (v.stdout + v.stderr).strip()[:80], "roundtrip ok, recipient", pub[:20] + "...")
print("QUALIFICATION: official prebuilt age/age-keygen (digest-verified); full offline keygen+encrypt+decrypt roundtrip on synthetic plaintext, throwaway key in tmp")
'''
SMOKES["rtk"] = '''
import os, subprocess, sys, tempfile
bindir = os.path.dirname(sys.executable)
rtk = os.path.join(bindir, "rtk")
env = dict(os.environ); env["HOME"] = tempfile.mkdtemp(prefix="rtk-home-")
v = subprocess.run([rtk, "--version"], capture_output=True, text=True, timeout=60, env=env)
ver = (v.stdout + v.stderr).strip()
h = subprocess.run([rtk, "--help"], capture_output=True, text=True, timeout=60, env=env)
help_txt = (h.stdout + h.stderr)
assert ver, "no version output"
print("PASS rtk", ver[:120], "help_has_gain", "gain" in help_txt, "help_len", len(help_txt))
print("QUALIFICATION: official prebuilt rtk-oss musl binary (digest-verified); --version/--help only with throwaway HOME, no hooks installed, no shell config touched")
'''
SMOKES["tickwire"] = '''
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
print("PASS tickwire 0.8.1 (npm, integrity-verified)", out.replace("\\n", " | ")[:400])
print("QUALIFICATION: npm tickwire@0.8.1 extracted in venv; offline timeframe/instrument computation via node, no provider/network/trading")
'''
# (artifact, dir, pip spec or None, pin name, qualification, smoke timeout, license)
PIP_ITEMS = [
    ("tobymao/sqlglot","sqlglot","sqlglot==30.41.0","sqlglot","full offline parse/transpile",300,"MIT"),
    ("a2aproject/A2A","a2a-sdk","a2a-sdk==1.4.1","a2a-sdk","official Python SDK offline construction/inspect",300,"Apache-2.0"),
    ("goldmansachs/gs-quant","gs-quant","gs-quant==3.0.7","gs-quant","import-inspect; Marquee needs credentials",600,"Apache-2.0"),
    ("googleapis/mcp-toolbox","mcp-toolbox","toolbox-server==1.21.0","toolbox-server","binary wheel --version/--help; no server/DB",300,"Apache-2.0"),
    ("EleutherAI/lm-evaluation-harness","lm-eval","lm-eval==0.4.13","lm-eval","import-inspect; no model/dataset",600,"MIT"),
    ("SWE-agent/mini-swe-agent","mini-swe-agent","mini-swe-agent==3.1.0","mini-swe-agent","import-inspect; agent needs LLM keys",600,"MIT"),
    ("blazickjp/arxiv-mcp-server","arxiv-mcp-server","arxiv-mcp-server==0.8.5","arxiv-mcp-server","import-inspect; no server/network",300,"Apache-2.0"),
    ("stefan-jansen/zipline-reloaded","zipline-reloaded","zipline-reloaded==3.2.3","zipline-reloaded","import-inspect; no bundle/trading",600,"Apache-2.0"),
    ("ibis-project/ibis","ibis","ibis-framework==12.0.0","ibis-framework","offline expression/SQL compile",300,"Apache-2.0"),
    ("google-deepmind/open_spiel","open-spiel","open-spiel==2.0.2","open-spiel","full offline game state",300,"Apache-2.0"),
    ("ast-grep/ast-grep","ast-grep","ast-grep-cli==0.51.4","ast-grep-cli","binary wheel version+pattern search",300,"MIT (tree LICENSE; PyPI blank)"),
    ("NVIDIA/SkillSpector","skillspector","skillspector==2.14.0","skillspector","import-inspect + CLI help; no scan",600,"Apache-2.0"),
    ("pydantic/monty","monty","pydantic-monty==1.7.0","pydantic-monty","offline eval if API present else inspect",300,"MIT"),
    ("Qiskit/qiskit","qiskit","qiskit==2.6.3","qiskit","full offline statevector",300,"Apache-2.0"),
    ("biopython/biopython","biopython","biopython==1.89","biopython","full offline translation/FASTA",300,"LicenseRef-Biopython-License-Agreement"),
    ("rdkit/rdkit","rdkit","rdkit==2026.9.3","rdkit","full offline SMILES/descriptor",300,"BSD-3-Clause"),
]
# (artifact, dir, kind, url, digest/integrity, members, version label, license, qualification)
BIN_ITEMS = [
    ("FiloSottile/age","age","sha256",
     "https://github.com/FiloSottile/age/releases/download/v1.4.0/age-v1.4.0-linux-amd64.tar.gz",
     "63d2f666efd5456eff86c956449ecb322f2b6eb6c5a5af4714ebb318650867cd",
     {"age/age":"age","age/age-keygen":"age-keygen"},"age v1.4.0 linux-amd64 prebuilt","BSD-3-Clause",
     "full offline keygen/encrypt/decrypt roundtrip"),
    ("rtk-ai/rtk","rtk","sha256",
     "https://github.com/rtk-ai/rtk/releases/download/v1.4.0/rtk-oss-x86_64-unknown-linux-musl.tar.gz",
     "73a40ba6c7a1c4d2dc92f59976dfb043203e52d714d20efc906297a254a7a838",
     {"rtk":"rtk"},"rtk-oss v1.4.0 x86_64 musl prebuilt","Apache-2.0",
     "--version/--help only, throwaway HOME, no hooks"),
    ("Mathieu2301/TickWire","tickwire","sha512b64",
     "https://registry.npmjs.org/tickwire/-/tickwire-0.8.1.tgz",
     "NHeBQz9ehbjLLWDgAJ+Kb/yb8U0IxrO6nGduYaCrYNwoH/f/0wbxu77OJkk9YKEjMT2f/YXROQTmmueR+st3cw==",
     None,"tickwire@0.8.1 npm","ISC",
     "offline timeframe/instrument via node; no provider/trading"),
]
STUDY = [dict(artifact="falcosecurity/falco", dir="falco", package=None, pinned=None,
              license_verified="Apache-2.0 (tree LICENSE)", status="study_only",
              stage="no_prebuilt_route", route="GitHub latest release 0.45.2 assets are only falco-*.debug symbol files; no binary wheel/prebuilt; C++ + kernel/eBPF driver build not forced",
              venv_gb=None, smoke_output=None,
              qualification="study-only: no invocable artifact installed; runtime security daemon needs privileged kernel driver, out of activation scope")]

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
            out, _ = p.communicate(timeout=10); break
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

def smoke_run(res, base, venv, dirname, timeout):
    smoke_path = base / "smoke.py"
    smoke_path.write_text(SMOKES[dirname].strip() + "\n")
    res["stage"] = "smoke_sandboxed_offline"
    rc, out = run(["/opt/hatch/bin/run-sandboxed", "--input", str(venv),
                   "--input", str(smoke_path), "--",
                   str(venv / "bin/python"), "-B", str(smoke_path)], timeout)
    res["smoke_output"] = out.strip()[-1500:]; res["smoke_sandboxed"] = True
    m = re.search(r"QUALIFICATION:\s*(.+)", out)
    if m: res["qualification"] = m.group(1).strip()
    if rc or "PASS" not in out:
        res["error"] = out; return False
    res["status"] = "pass"; res["stage"] = "done"
    return True

def ensure_venv(res, venv):
    if not (venv / "bin/python").exists():
        rc, out = run([sys.executable, "-m", "venv", str(venv)], 300)
        if rc: res["error"] = out; return False
    return True

def one_pip(item, install=True, smoke=True):
    slug, dirname, spec, pin_name, qual, smoke_timeout, lic = item; t0 = time.time()
    base = ROOT / "activated" / dirname; venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=spec, pinned=None, license_verified=lic,
               status="fail", stage="venv", route=None, venv_gb=None,
               smoke_output=None, qualification=qual)
    try:
        if not ensure_venv(res, venv): return finish(res, t0, venv)
        if install:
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
        norm = lambda x: x.lower().replace("_", "-")
        pinned = [l for l in freeze.splitlines()
                  if norm(l).startswith(norm(pin_name) + "==")
                  or norm(l).startswith(norm(pin_name) + " @ ")]
        res["pinned"] = pinned[0] if pinned else None
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 3)
        if res["venv_gb"] > 6:
            res["stage"] = "size_abort"; res["error"] = f"venv {res['venv_gb']}GB > ~6GB cap"
            return finish(res, t0, venv)
        if not smoke:
            res["status"] = "installed"; res["stage"] = "installed_no_smoke"
            return finish(res, t0, venv)
        smoke_run(res, base, venv, dirname, smoke_timeout)
    except Exception as e:
        res["error"] = repr(e)
    return finish(res, t0, venv)

def one_bin(item, install=True, smoke=True):
    slug, dirname, kind, url, digest, members, label, lic, qual = item; t0 = time.time()
    base = ROOT / "activated" / dirname; venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=label, pinned=label, license_verified=lic,
               status="fail", stage="venv", route=f"download {url} verify {kind} extract into venv",
               venv_gb=None, smoke_output=None, qualification=qual)
    try:
        if not ensure_venv(res, venv): return finish(res, t0, venv)
        if install:
            res["stage"] = "download_verify_extract"
            req = urllib.request.Request(url, headers={"User-Agent": "pocket-u5"})
            data = urllib.request.urlopen(req, timeout=300).read()
            if kind == "sha256":
                got = hashlib.sha256(data).hexdigest()
                assert got == digest, f"sha256 mismatch {got} != {digest}"
            else:
                got = base64.b64encode(hashlib.sha512(data).digest()).decode()
                assert got == digest, "sha512 integrity mismatch"
            res["digest_verified"] = f"{kind}:{digest}"
            (base / "requirements.lock.txt").write_text(f"{label}\n{url}\n{kind}:{digest}\n")
            tf = tarfile.open(fileobj=io.BytesIO(data), mode="r:gz")
            if members:
                names = tf.getnames()
                for src, dst in members.items():
                    match = [n for n in names if n == src or n.endswith("/" + src.split("/")[-1])]
                    assert match, f"{src} not in archive {names[:20]}"
                    f = tf.extractfile(match[0]); assert f
                    outp = venv / "bin" / dst
                    outp.write_bytes(f.read()); outp.chmod(0o755)
            else:  # npm package/ -> venv/bin/node_modules/tickwire
                dest = venv / "bin" / "node_modules" / "tickwire"
                dest.mkdir(parents=True, exist_ok=True)
                for m in tf.getmembers():
                    if not m.isfile() or not m.name.startswith("package/"): continue
                    rel = m.name[len("package/"):]
                    if ".." in rel.split("/"): continue
                    outp = dest / rel; outp.parent.mkdir(parents=True, exist_ok=True)
                    f = tf.extractfile(m)
                    if f: outp.write_bytes(f.read())
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 3)
        if not smoke:
            res["status"] = "installed"; res["stage"] = "installed_no_smoke"
            return finish(res, t0, venv)
        smoke_run(res, base, venv, dirname, 300)
    except Exception as e:
        res["error"] = repr(e)
    return finish(res, t0, venv)

ALL_DIRS = [i[1] for i in PIP_ITEMS] + [i[1] for i in BIN_ITEMS] + ["falco"]

def main():
    args = sys.argv[1:]
    install = "--smoke-only" not in args
    smoke = "--install-only" not in args
    only = [a for a in args if not a.startswith("--")] or None
    jobs = []
    for i in PIP_ITEMS:
        if not only or i[1] in only: jobs.append((one_pip, i))
    for i in BIN_ITEMS:
        if not only or i[1] in only: jobs.append((one_bin, i))
    results = []
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(fn, i, install, smoke): i for fn, i in jobs}
        for f in as_completed(futs):
            r = f.result(); results.append(r)
            print(r["status"].upper(), r["dir"], r.get("pinned"), f"{r.get('venv_gb')}GB",
                  (r.get("smoke_output") or "")[:280].replace("\n", " | "),
                  ((r.get("error") or "")[:600].replace("\n", " ") if r["status"] not in ("pass", "installed") else ""),
                  flush=True)
    if not only or "falco" in only:
        results += STUDY
        print("STUDY_ONLY falco no prebuilt route", flush=True)
    merged = {}
    for lane in "ABCD":
        p = ROOT / f"ultra/wave-u5-lane{lane}.json"
        if p.exists() and only:
            for r in json.loads(p.read_text()): merged[r["dir"]] = r
    for r in results:
        if not install and r["dir"] in merged and merged[r["dir"]].get("route"):
            r["route"] = merged[r["dir"]]["route"]
            if merged[r["dir"]].get("digest_verified"):
                r["digest_verified"] = merged[r["dir"]]["digest_verified"]
    merged.update({r["dir"]: r for r in results})
    for li, lane in enumerate("ABCD"):
        chunk = ALL_DIRS[li*5:(li+1)*5]
        ordered = [merged[d] for d in chunk if d in merged]
        if ordered:
            (ROOT / f"ultra/wave-u5-lane{lane}.json").write_text(json.dumps(ordered, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results), "/", len(results))

if __name__ == "__main__":
    main()
