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
