"""Convert explicit Unicode scalar boundaries across codepoints, UTF-8 and UTF-16."""
import json,sys
UNITS={"codepoint":0,"utf8_byte":1,"utf16_unit":2}
def convert(a):
    if type(a) is not dict or set(a)!={"text","unit","offsets"}:raise ValueError()
    text,unit,offsets=a["text"],a["unit"],a["offsets"]
    if type(text) is not str or len(text)>65536 or type(unit) is not str or unit not in UNITS or type(offsets) is not list or len(offsets)>4096 or any(type(x) is not int or x<0 for x in offsets):raise ValueError()
    text.encode("utf-8","strict")
    b=u=0;points=[(0,0,0)]
    for i,c in enumerate(text,1):
        b+=len(c.encode("utf-8"));u+=1 if ord(c)<=0xffff else 2;points.append((i,b,u))
    k=UNITS[unit];lookup={p[k]:p for p in points}
    results=[]
    for x in offsets:
        if x not in lookup:raise ValueError()
        cp,byte,utf16=lookup[x]
        results.append({"codepoint":cp,"utf8_byte":byte,"utf16_unit":utf16})
    return {"boundaries":results,"lengths":{"codepoint":len(text),"utf8_byte":b,"utf16_unit":u},"scope":"Unicode scalar boundaries; no normalization or grapheme inference"}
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
        print(json.dumps(convert(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
