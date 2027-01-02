import importlib.metadata as md, json, os, subprocess, sys, tempfile
tmp=tempfile.mkdtemp(prefix="checkov-")
p=os.path.join(tmp,"main.tf")
open(p,"w").write('resource "aws_s3_bucket" "b" { bucket = "smoke-bucket" acl = "public-read" }\n')
env={k:v for k,v in os.environ.items() if not k.endswith(("_API_KEY","_TOKEN","_SECRET"))}
env["CHECKOV_DISABLE_TELEMETRY"]="true"; env["PRISMA_DISABLE_TELEMETRY"]="true"
r=subprocess.run([sys.executable,"-m","checkov.main","-f",p,"-o","json","--quiet","--skip-download"],
                 capture_output=True,text=True,timeout=240,env=env,cwd=tmp)
out=r.stdout or ""
failed=None
try:
    d=json.loads(out[out.index("{"):]); 
    if isinstance(d,list): d=d[0]
    failed=d.get("summary",{}).get("failed")
    if failed is None: failed=len(d.get("results",{}).get("failed_checks",[]))
except Exception as e:
    print("parse error",e,"rc",r.returncode,"stdout",out[:800],"stderr",(r.stderr or "")[:800])
assert failed is not None and failed>0, (r.returncode, out[:1000])
print("PASS checkov", md.version("checkov"), "synthetic tf scan failed_checks", failed, "rc", r.returncode)
print("QUALIFICATION: full offline IaC scan of synthetic insecure Terraform; no cloud/API calls (--skip-download)")
