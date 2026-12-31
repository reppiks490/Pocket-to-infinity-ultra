"""Bounded reversible runs for typed scalar columns; exact JSON scalar equality."""
import json,math,sys
def key(x):
    if x is None or type(x) is bool:pass
    elif type(x) is int and abs(x)<=2**53-1:pass
    elif type(x) is float and math.isfinite(x):pass
    elif type(x) is str and len(x.encode("utf-8","strict"))<=1024:pass
    else:raise ValueError()
    return json.dumps(x,ensure_ascii=True,allow_nan=False,separators=(",",":"))
def encode(values):
    if type(values) is not list or len(values)>4096:raise ValueError()
    runs=[];prior=None
    for x in values:
        k=key(x)
        if runs and k==prior:runs[-1]["count"]+=1
        else:runs.append({"value":x,"count":1});prior=k
    result={"length":len(values),"runs":runs}
    if len(json.dumps(values,ensure_ascii=True,separators=(",",":")))>1048576 or len(json.dumps(result,ensure_ascii=True,separators=(",",":")))>1048576:raise ValueError()
    return result
def decode(length,runs):
    if type(length) is not int or not 0<=length<=4096 or type(runs) is not list or len(runs)>length:raise ValueError()
    values=[];prior=None
    for row in runs:
        if type(row) is not dict or set(row)!={"value","count"}:raise ValueError()
        x,n=row["value"],row["count"];k=key(x)
        if type(n) is not int or n<1 or len(values)+n>length or k==prior:raise ValueError()
        prior=k;values.extend([x]*n)
    if len(values)!=length:raise ValueError()
    # A compact input can expand; cap serialized output just as for raw value inputs.
    if len(json.dumps(values,ensure_ascii=True,separators=(",",":")))>1048576:raise ValueError()
    return {"values":values}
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
        a=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)
        if type(a) is not dict:raise ValueError()
        if set(a)=={"values"}:result=encode(a["values"])
        elif set(a)=={"length","runs"}:result=decode(a["length"],a["runs"])
        else:raise ValueError()
        print(json.dumps(result,ensure_ascii=True,allow_nan=False,separators=(",",":")))
    except (ValueError,TypeError,OverflowError,UnicodeError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
