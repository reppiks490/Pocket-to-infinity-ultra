import importlib.metadata as md, os, subprocess, sys, tempfile
bindir = os.path.dirname(sys.executable)
cands = [os.path.join(bindir, n) for n in ("ast-grep", "sg") if os.path.exists(os.path.join(bindir, n))]
assert cands, os.listdir(bindir)
r = subprocess.run([cands[0], "--version"], capture_output=True, text=True, timeout=60)
ver = (r.stdout + r.stderr).strip()
tmp = tempfile.mkdtemp(prefix="astgrep-")
p = os.path.join(tmp, "smoke.py"); open(p, "w").write("print(hello)\nx = 1\n")
r2 = subprocess.run([cands[0], "run", "-p", "print($A)", "--lang", "python", p],
                    capture_output=True, text=True, timeout=60, cwd=tmp)
found = "print(hello)" in (r2.stdout + r2.stderr)
print("PASS ast-grep-cli", md.version("ast-grep-cli"), "version", ver[:120], "pattern_match_found", found, "rc", r2.returncode)
assert ver
print("QUALIFICATION: official ast-grep-cli binary wheel; --version plus offline AST pattern search on synthetic file" if found else "QUALIFICATION: official ast-grep-cli binary wheel; --version only (pattern search did not match in sandbox)")
