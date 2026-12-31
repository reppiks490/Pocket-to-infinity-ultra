"""Select an explicit A1 rectangle from a caller-supplied literal typed grid."""
import json,math,re,sys
CELL=re.compile(r"([A-Z]{1,2})([1-9][0-9]{0,2})")
def coord(s):
    if type(s) is not str:raise ValueError()
    m=CELL.fullmatch(s)
    if m is None:raise ValueError()
    col=0
    for c in m.group(1):col=col*26+ord(c)-64
    return int(m.group(2))-1,col-1
def label(i):
    out="";i+=1
    while i:i,r=divmod(i-1,26);out=chr(65+r)+out
    return out
def select(a):
    if type(a) is not dict or set(a)!={"rows","start","end"}:raise ValueError()
    rows=a["rows"]
    if type(rows) is not list or not 1<=len(rows)<=256 or type(rows[0]) is not list or not 1<=len(rows[0])<=128:raise ValueError()
    w=len(rows[0])
    for row in rows:
        if type(row) is not list or len(row)!=w:raise ValueError()
        for x in row:
            if x is None or type(x) is bool:continue
            if type(x) is int and abs(x)<=2**53-1:continue
            if type(x) is float and math.isfinite(x):continue
            if type(x) is str and len(x.encode("utf-8","strict"))<=4096:continue
            raise ValueError()
    r0,c0=coord(a["start"]);r1,c1=coord(a["end"])
    if not 0<=r0<=r1<len(rows) or not 0<=c0<=c1<w:raise ValueError()
    out={"start":a["start"],"end":a["end"],"row_numbers":list(range(r0+1,r1+2)),"columns":[label(i) for i in range(c0,c1+1)],"rows":[r[c0:c1+1] for r in rows[r0:r1+1]],"scope":"literal values only; no formula evaluation"}
    if len(json.dumps(out,ensure_ascii=True,separators=(",",":")))>1048576:raise ValueError()
    return out
def unique(p):
    d={}
    for k,v in p:
        if k in d:raise ValueError()
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        print(json.dumps(select(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),ensure_ascii=True,allow_nan=False,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
