"""Transpose a small typed rectangular table, including empty dimensions."""
import json,math,sys
def transpose(a):
    if type(a) is not dict or set(a)!={"row_count","column_count","rows"}:raise ValueError()
    n,m,rows=a["row_count"],a["column_count"],a["rows"]
    if type(n) is not int or type(m) is not int or not 0<=n<=128 or not 0<=m<=128 or type(rows) is not list or len(rows)!=n:raise ValueError()
    for row in rows:
        if type(row) is not list or len(row)!=m:raise ValueError()
        for x in row:
            if x is None or type(x) is bool:continue
            if type(x) is int and abs(x)<=2**53-1:continue
            if type(x) is float and math.isfinite(x):continue
            if type(x) is str and len(x.encode("utf-8","strict"))<=4096:continue
            raise ValueError()
    return {"row_count":m,"column_count":n,"rows":[[rows[i][j] for i in range(n)] for j in range(m)]}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError()
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        print(json.dumps(transpose(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),ensure_ascii=True,allow_nan=False,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
