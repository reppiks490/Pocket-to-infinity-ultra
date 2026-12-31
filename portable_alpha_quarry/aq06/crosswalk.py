"""Map parsed RIS field arrays into a deliberately limited CSL-JSON subset."""
import json, re, sys, datetime
from calendar import monthrange
LIMIT=1048576
TYPES={"JOUR":"article-journal","BOOK":"book","CHAP":"chapter","RPRT":"report","THES":"thesis","CONF":"paper-conference"}
SIMPLE={"TI":"title","T1":"title","JO":"container-title","JF":"container-title","VL":"volume","IS":"issue","DO":"DOI","UR":"URL","PB":"publisher","CY":"publisher-place","LA":"language","AB":"abstract"}
def fail(msg):
    raise ValueError(msg)
def uniq(pairs):
    d={}
    for k,v in pairs:
        if k in d: fail("duplicate key")
        d[k]=v
    return d
def date(s):
    m=re.fullmatch(r"([0-9]{4})(?:/([0-9]{2})(?:/([0-9]{2})/?)?)?",s)
    if not m: fail("unsupported date syntax")
    d=[int(x) for x in m.groups() if x is not None]
    if not 1<=d[0]<=9999: fail("invalid year")
    if len(d)>1 and not 1<=d[1]<=12: fail("invalid month")
    if len(d)>2 and not 1<=d[2]<=monthrange(*d[:2])[1]: fail("invalid day")
    return {"date-parts":[d]}
def crosswalk(req):
    if type(req) is not dict or set(req)!={"records","entries"} or type(req["records"]) is not list or type(req["entries"]) is not int or req["entries"]!=len(req["records"]) or not 1<=req["entries"]<=512: fail("bad parser envelope")
    items=[]; reports=[]
    for i,r in enumerate(req["records"],1):
        if type(r) is not dict or not 1<=len(r)<=100: fail("bad record")
        for k,v in r.items():
            if not re.fullmatch(r"[A-Z][A-Z0-9]",k) or type(v) is not list or not 1<=len(v)<=512 or any(type(s) is not str or len(s)>8192 for s in v): fail("bad tag array")
        used=set()
        def one(k):
            if k not in r: return None
            if len(r[k])!=1 or not r[k][0].strip(): fail("ambiguous or blank "+k)
            used.add(k); return r[k][0]
        ty=one("TY")
        if ty not in TYPES: fail("unsupported TY")
        item={"id":"ris-"+str(i),"type":TYPES[ty]}
        for tag,key in SIMPLE.items():
            v=one(tag)
            if v is not None:
                if key in item and item[key]!=v: fail("conflicting "+key)
                item[key]=v
        # Distinct tag arrays lose cross-tag author order; refuse mixing.
        authors=[k for k in ("AU","A1") if k in r]
        if len(authors)>1: fail("ambiguous AU/A1 order")
        if authors:
            k=authors[0]; used.add(k)
            if any(not s.strip() for s in r[k]): fail("blank author")
            # Literal is lossless; do not guess family name or institution.
            item["author"]=[{"literal":s} for s in r[k]]
        for k in ("PY","Y1"):
            v=one(k)
            if v is not None:
                d=date(v)
                if "issued" in item and item["issued"]!=d: fail("conflicting dates")
                item["issued"]=d
        sp,ep=one("SP"),one("EP")
        if ep is not None and sp is None: fail("EP without SP")
        if sp is not None: item["page"]=sp+("-"+ep if ep is not None else "")
        items.append(item)
        reports.append({"id":item["id"],"unmapped":{k:v for k,v in r.items() if k not in used}})
    return {"items":items,"reports":reports}
def main():
    try:
        b=sys.stdin.buffer.read(LIMIT+1)
        if len(b)>LIMIT: fail("input limit")
        req=json.loads(b.decode("utf-8"),object_pairs_hook=uniq,parse_constant=lambda _:fail("nonfinite"))
        print(json.dumps(crosswalk(req),ensure_ascii=True,allow_nan=False,separators=(",",":")))
        return 0
    except (ValueError,TypeError,RecursionError,UnicodeError) as e:
        print(json.dumps({"error":"invalid_request"}))
        return 2
if __name__=="__main__":
    sys.exit(main())
