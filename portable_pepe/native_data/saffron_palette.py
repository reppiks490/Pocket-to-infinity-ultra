"""Check explicitly paired opaque sRGB design tokens against user thresholds."""
import hashlib,json,math,re,sys

LIMIT=65536
HEX=re.compile(r"#[0-9A-Fa-f]{6}\Z")

def unique(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError("duplicate JSON key")
        out[k]=v
    return out

def luminance(color):
    if not isinstance(color,str) or not HEX.fullmatch(color):
        raise ValueError("colors must use opaque #RRGGBB")
    def linear(c):
        return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
    r,g,b=(linear(int(color[i:i+2],16)/255) for i in (1,3,5))
    return 0.2126*r+0.7152*g+0.0722*b

def evaluate(raw):
    if len(raw)>LIMIT: raise ValueError("input exceeds 65536 bytes")
    data=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if not isinstance(data,dict) or set(data)!={"colors","pairs"}:
        raise ValueError("expected colors and pairs")
    colors,pairs=data["colors"],data["pairs"]
    if not isinstance(colors,dict) or not 1<=len(colors)<=128:
        raise ValueError("expected 1–128 colors")
    if not isinstance(pairs,list) or not 1<=len(pairs)<=256:
        raise ValueError("expected 1–256 pairs")
    y={k:luminance(v) for k,v in colors.items()}
    found=set()
    result=[]
    for p in pairs:
        if not isinstance(p,dict) or set(p)!={"id","foreground","background","minimum"}:
            raise ValueError("invalid pair fields")
        name,fg,bg,target=(p[k] for k in ("id","foreground","background","minimum"))
        if not all(isinstance(v,str) and 1<=len(v)<=128 for v in (name,fg,bg)):
            raise ValueError("invalid pair name")
        if name in found or fg not in y or bg not in y:
            raise ValueError("duplicate id or unknown color token")
        if type(target) not in (int,float) or not 1<=target<=21 or not math.isfinite(target):
            raise ValueError("minimum must be finite numeric 1–21")
        found.add(name)
        low,high=sorted((y[fg],y[bg]))
        ratio=(high+0.05)/(low+0.05)
        result.append({"id":name,"foreground":fg,"background":bg,"minimum":target,
                       "ratio":round(ratio,9),"meets_minimum":ratio>=target})
    return {"schema":"saffron-opaque-contrast-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "pairs":result,"all_meet_minimum":all(p["meets_minimum"] for p in result)}

def main():
    try: value=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print(json.dumps({"error":str(exc)},ensure_ascii=True))
        return 2
    print(json.dumps(value,ensure_ascii=True,indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
