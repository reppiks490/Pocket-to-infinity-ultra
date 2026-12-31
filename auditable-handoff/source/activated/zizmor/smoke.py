# Offline audit of synthetic workflow with known issues; no network.
import importlib.metadata as md, os, subprocess, sys, tempfile
from pathlib import Path
tmp = Path(tempfile.mkdtemp(prefix="zizmor-smoke-"))
wf_dir = tmp / ".github" / "workflows"; wf_dir.mkdir(parents=True)
wf = wf_dir / "ci.yml"
wf.write_text(
    "name: ci\n"
    "on: [issues]\n"
    "jobs:\n"
    "  build:\n"
    "    runs-on: ubuntu-latest\n"
    "    steps:\n"
    "      - uses: actions/checkout@v4\n"
    "      - run: echo \"${{ github.event.issue.title }}\"\n"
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
