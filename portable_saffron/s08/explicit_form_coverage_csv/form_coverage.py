"""Offline audit of explicitly declared form-field applicability."""
import json, re, sys
from fractions import Fraction
STATES=("absent","null","blank","invalid","valid")
ROLES=("required","optional","not_applicable")
TYPES={"integer":int,"boolean":bool,"text":str}
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")
def require(ok,message):
    if not ok: raise ValueError(message)
def label(s):
    return isinstance(s,str) and ID.fullmatch(s) is not None
def ratio(n,d):
    return str(Fraction(n,d)) if d else None
def state(values,field,kind):
    if field not in values:return "absent"
    v=values[field]
    require(v is None or type(v) in (int,bool,str),"unsupported scalar")
    if v is None:return "null"
    if type(v) is str:
        require(len(v)<=4096,"text limit")
        if not v.strip():return "blank"
    if type(v) is int:require(abs(v)<=10**100,"integer limit")
    return "valid" if type(v) is TYPES[kind] else "invalid"
def counts():
    return dict.fromkeys(STATES,0)
def audit(request):
    require(type(request) is dict and set(request)=={"fields","rows"},"request schema")
    fields,rows=request["fields"],request["rows"]
    require(type(fields) is dict and 1<=len(fields)<=32,"field limit")
    require(all(label(k) and type(v) is str and v in TYPES for k,v in fields.items()),"field schema")
    require(type(rows) is list and len(rows)<=100,"row limit")
    keys=sorted(fields)
    stats={k:{"type":fields[k],"states":counts(),"required":0,"required_valid":0,"optional":0,"not_applicable":0,"unexpected_nonblank":0} for k in keys}
    summary={"required":0,"required_valid":0,"optional":0,"not_applicable":0,"unexpected_nonblank":0,"complete_required_rows":0,"rows_with_required":0}
    seen=set();out=[]
    for row in rows:
        require(type(row) is dict and set(row)=={"id","roles","values"},"row schema")
        rid,roles,values=row["id"],row["roles"],row["values"]
        require(label(rid) and rid not in seen,"invalid or duplicate row id")
        seen.add(rid)
        require(type(roles) is dict and set(roles)==set(fields) and all(type(r) is str and r in ROLES for r in roles.values()),"declare each role")
        require(type(values) is dict and set(values)<=set(fields),"undeclared field")
        cells=[];n=d=0
        for k in keys:
            role=roles[k];s=state(values,k,fields[k]);f=stats[k]
            unexpected=role=="not_applicable" and s in ("invalid","valid")
            f["states"][s]+=1;f[role]+=1;summary[role]+=1
            if role=="required":
                d+=1
                if s=="valid":
                    n+=1;f["required_valid"]+=1;summary["required_valid"]+=1
            if unexpected:f["unexpected_nonblank"]+=1;summary["unexpected_nonblank"]+=1
            cell={"field":k,"role":role,"state":s,"unexpected_nonblank":unexpected}
            if k in values:cell["value"]=values[k]
            cells.append(cell)
        summary["rows_with_required"]+=int(d>0)
        summary["complete_required_rows"]+=int(d>0 and n==d)
        out.append({"id":rid,"required":d,"required_valid":n,"required_fraction":ratio(n,d),"cells":cells})
    for f in stats.values():f["required_fraction"]=ratio(f["required_valid"],f["required"])
    summary["required_fraction"]=ratio(summary["required_valid"],summary["required"])
    return {"summary":summary,"fields":stats,"rows":sorted(out,key=lambda r:r["id"])}
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,"duplicate JSON key");d[k]=v
    return d
def parse(text):
    require(len(text)<=2_000_000,"input size limit")
    return json.loads(text,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite number")))
def main():
    try:
        print(json.dumps(audit(parse(sys.stdin.read(2_000_001))),ensure_ascii=True,sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as exc:
        print(str(exc),file=sys.stderr);return 2
    return 0
if __name__=="__main__":sys.exit(main())
