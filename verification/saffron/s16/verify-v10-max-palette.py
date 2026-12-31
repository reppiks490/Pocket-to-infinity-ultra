"""Maximum adopted palette source workload against independent Decimal reference."""
from decimal import Decimal as D,localcontext
from pathlib import Path
import hashlib,json
p=Path(__file__).with_name("saffron_palette.py")
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=="ba476033189d1e87fe5c44d80fec8e6c96e896dca80eeb9564e5c8bc26c65021"
from saffron_palette import evaluate
def make():
    colors={f"c{i:03d}":f"#{(i*17)%256:02X}{(255-i*29)%256:02X}{(i*43+13)%256:02X}" for i in range(128)}
    pairs=[]
    for i in range(128):
        a,b=f"c{i:03d}",f"c{(i*7+11)%128:03d}"
        pairs.extend([{"id":f"p{i}a","foreground":a,"background":b,"minimum":4.5},
                      {"id":f"p{i}b","foreground":b,"background":a,"minimum":4.5}])
    return {"colors":colors,"pairs":pairs}
def enc(x):return json.dumps(x,separators=(",",":"),sort_keys=True).encode()
data=make();raw=enc(data);actual=evaluate(raw)
assert len(actual["pairs"])==256
checked=[];wrong=0;maxerr=D(0)
with localcontext() as ctx:
    ctx.prec=50
    def linear(c):
        return c/D("12.92") if c<=D("0.04045") else ((c+D("0.055"))/D("1.055"))**D("2.4")
    weights=[D("0.2126"),D("0.7152"),D("0.0722")]
    def lum(rgb,correct=True):
        values=[D(int(rgb[i:i+2],16))/255 for i in (1,3,5)]
        return sum(w*(linear(v) if correct else v) for w,v in zip(weights,values))
    def contrast(x,y):
        lo,hi=sorted((x,y));return (hi+D("0.05"))/(lo+D("0.05"))
    for a,b in zip(actual["pairs"],data["pairs"]):
        fg,bg=(data["colors"][b[k]] for k in ("foreground","background"))
        ref=contrast(lum(fg),lum(bg));err=abs(D(str(a["ratio"]))-ref);maxerr=max(maxerr,err)
        target=D(str(b["minimum"]))
        assert a["id"]==b["id"] and err<D("0.000000001") and a["meets_minimum"] is (ref>=target)
        mutant=contrast(lum(fg,False),lum(bg,False))
        wrong+=(mutant>=target)!=(ref>=target)
        checked.append({"id":a["id"],"meets":a["meets_minimum"],"ratio":a["ratio"]})
assert all(actual["pairs"][i]["ratio"]==actual["pairs"][i+1]["ratio"] for i in range(0,256,2))
assert wrong>0
ref=[]
for name,bad in [("129_colors",data|{"colors":data["colors"]|{"extra":"#000000"}}),("257_pairs",data|{"pairs":data["pairs"]+[{"id":"extra","foreground":"c000","background":"c001","minimum":1}]})]:
    try:evaluate(enc(bad))
    except ValueError:ref.append(name)
    else:raise AssertionError("maximum exceeded")
print(json.dumps({"grade":"actual isolated adopted v10 direct source, no installed/runtime or rendering claim",
 "source_sha256":sha(p.read_bytes()),"input_sha256":sha(raw),"colors":128,"pairs":len(checked),
 "max_decimal_ratio_error":str(maxerr),"wrong_unlinearized_threshold_cases":wrong,
 "symmetry_exact":True,"reference_rows_sha256":sha(enc(checked)),"refusals":ref},indent=2,sort_keys=True))
