"""Audit the 32x32 synthetic pattern and partition only opaque design tokens."""
import hashlib,json,sys,subprocess
from pathlib import Path
from decimal import Decimal as D,localcontext
root=Path(sys.argv[1]).resolve()
pins={"saffron_palette.py":"ba476033189d1e87fe5c44d80fec8e6c96e896dca80eeb9564e5c8bc26c65021","saffron_rgba_audit.py":"a7b0ba2d8059929b41d6fce4558b06ac0a158813aede86b7bbd3ff1423c89ec9"}
for n,h in pins.items():assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
def run(n,a,ok=True):
    r=subprocess.run([sys.executable,str(root/n)],input=json.dumps(a,separators=(",",":")).encode(),capture_output=True)
    assert r.returncode==(0 if ok else 2)
    return json.loads(r.stdout)
p=[bytes(((x*17+y*3)%256,(x*7+y*19)%256,(x*11+y*13)%256,[0,1,127,254,255][(x+2*y)%5])) for y in range(32) for x in range(32)]
audit=run("saffron_rgba_audit.py",{"width":32,"height":32,"pixels":["#"+v.hex() for v in p]})
assert audit["rgba_bytes_sha256"]=="641e63b77f1ce90a62b3679bc13ba4a151da85b28c92cc20a8c38056b76be737"
opaque=sorted({v["rgba"][:7] for v in audit["palette"] if v["rgba"].endswith("FF")})
assert len(opaque)==204
def batch(xs):
    return {"colors":{"white":"#FFFFFF",**{str(i):x for i,x in enumerate(xs)}},"pairs":[{"id":str(i),"foreground":str(i),"background":"white","minimum":4.5} for i in range(len(xs))]}
assert run("saffron_palette.py",batch(opaque),False)["error"]=="expected 1–128 colors"
def linear(c):
    x=D(c)/255
    return x/D("12.92") if x<=D("0.04045") else ((x+D(".055"))/D("1.055"))**D("2.4")
cases=[]
with localcontext() as ctx:
    ctx.prec=50
    for offset in (0,127):
        xs=opaque[offset:offset+127];q=run("saffron_palette.py",batch(xs))
        for x,r in zip(xs,q["pairs"]):
            ch=bytes.fromhex(x[1:]);y=sum(linear(c)*w for c,w in zip(ch,map(D,(".2126",".7152",".0722"))))
            expected=D("1.05")/(y+D(".05"))
            err=abs(D(str(r["ratio"]))-expected)
            assert err<=D("0.00000000051") and r["meets_minimum"]==(expected>=D("4.5"))
            cases.append({"color":x,"meets":r["meets_minimum"],"ratio":r["ratio"],"reference":str(expected),"abs_err":str(err)})
assert len(cases)==204
# Only opaque colors eligible. Attempt to use a partial raw token must refuse.
bad={"colors":{"white":"#FFFFFF","fg":"#00000001"},"pairs":[{"id":"x","foreground":"fg","background":"white","minimum":4.5}]}
assert run("saffron_palette.py",bad,False)["error"]=="colors must use opaque #RRGGBB"
print(json.dumps({"schema":"saffron-pattern-opaque-contrast-v1","source_commit":"68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9","pins":pins,"source_pattern_receipt":"429","counts":audit["alpha_counts"],"partition_sizes":[127,77],"eligible":204,"excluded":820,"meets":sum(c["meets"] for c in cases),"does_not_meet":sum(not c["meets"] for c in cases),"cases":cases,"limitations":"Opaque synthetic colors against white at supplied 4.5 threshold only. No rendered accessibility, actual text-size, viewport or partial-alpha compositing claim."},indent=2,sort_keys=True))
