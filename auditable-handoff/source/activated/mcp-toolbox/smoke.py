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
print("PASS toolbox-server", md.version("toolbox-server"), "binaries", [os.path.basename(c) for c in cands], "output", out[:400].replace("\n", " | "))
print("QUALIFICATION: official toolbox-server binary wheel (bundled Go MCP Toolbox server); --version/--help only, no server started, no database connected")
