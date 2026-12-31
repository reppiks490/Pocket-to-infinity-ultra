"""Preview a literal typed rectangular paste, requiring the exact expected old cells."""
import json, math, re
CELL=re.compile(r"([A-Z]{1,2})([1-9][0-9]{0,2})")
def coord(x):
    if type(x) is not str:raise ValueError("invalid anchor")
    m=CELL.fullmatch(x)
    if not m:raise ValueError("invalid anchor")
    col=0
    for c in m[1]:col=col*26+ord(c)-64
    return int(m[2])-1,col-1
def label(r,c):
    n=c+1;s=""
    while n:n,k=divmod(n-1,26);s=chr(65+k)+s
    return s+str(r+1)
def key(x):
    if x is None or type(x) is bool:return (type(x),x)
    if type(x) is int and abs(x)<=2**53-1:return (int,x)
    if type(x) is float and math.isfinite(x):return (float,x.hex())
    if type(x) is str and len(x.encode("utf-8","strict"))<=4096:return (str,x)
    raise ValueError("invalid literal")
def grid(x):
    if type(x) is not list or not 1<=len(x)<=256 or type(x[0]) is not list or not 1<=len(x[0])<=128:raise ValueError("invalid grid")
    w=len(x[0])
    for row in x:
        if type(row) is not list or len(row)!=w:raise ValueError("ragged grid")
        for v in row:key(v)
    if len(json.dumps(x,ensure_ascii=True,separators=(",",":")))>1048576:raise ValueError("grid byte limit")
    return len(x),w
def preview(a):
    if type(a) is not dict or set(a)!={"rows","anchor","expected","replacement"}:raise ValueError("invalid input")
    rows,old,new=a["rows"],a["expected"],a["replacement"]
    h,w=grid(rows);ph,pw=grid(old)
    if grid(new)!=(ph,pw):raise ValueError("shape mismatch")
    r,c=coord(a["anchor"])
    if r+ph>h or c+pw>w:raise ValueError("paste outside grid")
    for i in range(ph):
        for j in range(pw):
            if key(rows[r+i][c+j])!=key(old[i][j]):raise ValueError("stale expected cell")
    out=[row[:] for row in rows];changes=[]
    for i in range(ph):
        for j in range(pw):
            previous=old[i][j];replacement=new[i][j]
            if key(previous)!=key(replacement):changes.append({"cell":label(r+i,c+j),"before":previous,"after":replacement})
            out[r+i][c+j]=replacement
    result={"rows":out,"changes":changes,"unchanged_cells":ph*pw-len(changes),"inverse":{"anchor":a["anchor"],"expected":[row[:] for row in new],"replacement":[row[:] for row in old]},"scope":"Literal JSON preview only; no formulas evaluated or file modified."}
    if len(json.dumps(result,ensure_ascii=True,separators=(",",":")))>1048576:raise ValueError("output byte limit")
    return result
