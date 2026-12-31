"""Fixed S14/S16 comparison; alpha-bearing source is not an opaque token."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
pins={"rgba_audit.py":"a7b0ba2d8059929b41d6fce4558b06ac0a158813aede86b7bbd3ff1423c89ec9",
      "grid.json":"45e603b9a7e16068988962e671e7f2f21d6a057aa0f326327274d20797893135",
      "palette.py":"ba476033189d1e87fe5c44d80fec8e6c96e896dca80eeb9564e5c8bc26c65021"}
def sha(b):return hashlib.sha256(b).hexdigest()
for file,h in pins.items():assert sha((here/file).read_bytes())==h
grid=json.loads(subprocess.check_output([sys.executable,str(here/"rgba_audit.py")],input=(here/"grid.json").read_bytes()))
results=[]
def pair(color):
    p=subprocess.run([sys.executable,str(here/"palette.py")],input=json.dumps({"colors":{"fg":color,"bg":"#FFFFFF"},"pairs":[{"id":"test","foreground":"fg","background":"bg","minimum":4.5}]}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
for entry in grid["palette"]:
    color=entry["rgba"]
    rc,reject=pair(color)
    assert rc==2 and "opaque" in reject["error"]
    if color[-2:]=="FF":
        rc,x=pair(color[:7]);assert rc==0
        results.append({"rgba":color,"approved_opaque_token":color[:7],"ratio":x["pairs"][0]["ratio"]})
    else:
        results.append({"rgba":color,"approved_opaque_token":None,"reason":"alpha not opaque; no contrast claim without compositing"})
rc,naive=pair("#000000")
assert rc==0 and naive["pairs"][0]["ratio"]==21
assert results[0]["rgba"]=="#00000000" and results[0]["approved_opaque_token"] is None
print(json.dumps({"grade":"actual isolated direct CLI composition, no rendered contrast/accessibility claim","source_hashes":pins,
 "results":results,"wrong_strip_alpha_would_report_ratio":21,"transparent_token_correctly_withheld":True},indent=2,sort_keys=True))
