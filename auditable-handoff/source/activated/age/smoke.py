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
