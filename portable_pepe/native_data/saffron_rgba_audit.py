"""Inspect an explicit small row-major RGBA grid without decoding image files."""
from collections import Counter
from fractions import Fraction
import hashlib,json,re,sys
LIMIT=65536
COLOR=re.compile(r"#[0-9A-Fa-f]{8}\Z")
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON field")
        d[k]=v
    return d
def bounds(points):
    if not points:return None
    return [min(x for x,y in points),min(y for x,y in points),max(x for x,y in points)+1,max(y for x,y in points)+1]
def evaluate(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 65536 bytes")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"width","height","pixels"}:raise ValueError("expected width,height,pixels")
    w,h,p=a["width"],a["height"],a["pixels"]
    if type(w) is not int or type(h) is not int or not 1<=w<=32 or not 1<=h<=32:raise ValueError("dimensions must be integer 1–32")
    if type(p) is not list or len(p)!=w*h:raise ValueError("pixel count mismatch")
    if any(type(x) is not str or not COLOR.fullmatch(x) for x in p):raise ValueError("pixels must be #RRGGBBAA")
    p=[x.upper() for x in p]
    alpha={"transparent":0,"partial":0,"opaque":0};visible=[];opaque=[]
    for i,x in enumerate(p):
        v=int(x[-2:],16);k="transparent" if v==0 else "opaque" if v==255 else "partial"
        alpha[k]+=1
        if v:visible.append((i%w,i//w))
        if v==255:opaque.append((i%w,i//w))
    return {"schema":"saffron-rgba-grid-audit-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "width":w,"height":h,"aspect_ratio":str(Fraction(w,h)),
            "rgba_bytes_sha256":hashlib.sha256(bytes.fromhex("".join(x[1:] for x in p))).hexdigest(),
            "alpha_counts":alpha,"visible_bounds":bounds(visible),"opaque_bounds":bounds(opaque),
            "palette":[{"rgba":x,"count":n} for x,n in sorted(Counter(p).items())],
            "bounds_convention":"left,top,right-exclusive,bottom-exclusive; alpha>0 is visible, alpha=255 is opaque"}
def main():
    try:r=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print(json.dumps({"error":str(exc)}));return 2
    print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
