"""Synthetic weighted-score coverage and bounded possible result; no official grade."""
import json,math,re,sys
from fractions import Fraction
from score_round import summary,threshold,policy,parse
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")
def require(ok,msg):
    if not ok:raise ValueError(msg)
def label(v):return type(v) is str and ID.fullmatch(v) is not None
def bound_exact_percent(ratio):
    if ratio is not None:
        p=ratio*100
        require(abs(p.numerator)<10**1000 and p.denominator<10**1000,"exact aggregate exceeds 1000-digit bound")
def audit(a):
    require(type(a) is dict and set(a)=={"items","observations","threshold_percent","places","mode"},"coverage schema")
    t=threshold(a["threshold_percent"]);places=a["places"];mode=a["mode"];policy(places,mode)
    items,obs=a["items"],a["observations"]
    require(type(items) is list and len(items)<=500 and type(obs) is list and len(obs)<=500,"item limit")
    declared={};observed={}
    for i in items:
        require(type(i) is dict and set(i)=={"id","maximum","weight"},"declared schema")
        k=i["id"];require(label(k) and k not in declared,"duplicate or invalid id")
        require(type(i["maximum"]) is int and 1<=i["maximum"]<=10**12 and type(i["weight"]) is int and 1<=i["weight"]<=10**9,"point/weight bounds")
        declared[k]=i
    for o in obs:
        require(type(o) is dict and {"id"}<=set(o)<={"id","earned"},"observation schema")
        k=o["id"];require(label(k) and k in declared and k not in observed,"observation id")
        if "earned" in o:
            v=o["earned"];require(v is None or type(v) in (int,bool,float,str),"scalar only")
            if type(v) is float:require(math.isfinite(v),"nonfinite")
            if type(v) is str:require(len(v)<=128,"text limit")
        observed[k]=o
    out=[];ow=0;total=0;known=Fraction(0);count=0
    for k,i in sorted(declared.items()):
        w,m=i["weight"],i["maximum"];total+=w
        r={"id":k,"maximum":m,"weight":w,"score":None}
        if k not in observed:status="absent"
        else:
            o=observed[k];r["observation"]=o
            if "earned" not in o:status="missing"
            elif o["earned"] is None:status="null"
            elif type(o["earned"]) is str and not o["earned"].strip():status="blank"
            elif type(o["earned"]) is int and 0<=o["earned"]<=m:
                status="observed";ratio=Fraction(o["earned"],m);ow+=w;known+=ratio*w;count+=1
                r["score"]=summary(ratio,a["threshold_percent"],places,mode)
            else:status="invalid"
        r["status"]=status;out.append(r)
    lower=known/total if total else None;upper=(known+total-ow)/total if total else None
    for ratio in (lower,upper,known/ow if ow else None):bound_exact_percent(ratio)
    state="no_items" if not total else "guaranteed_meets" if lower*100>=t else "guaranteed_below" if upper*100<t else "unresolved"
    return {"policy":{"threshold_percent":str(t),"places":places,"mode":mode},"summary":{"total_items":len(out),"observed_items":count,"total_weight":total,"observed_weight":ow,"weight_coverage":str(Fraction(ow,total)) if total else None,"observed_score":summary(known/ow,a["threshold_percent"],places,mode) if ow else None,"lower_percent":str(lower*100) if total else None,"upper_percent":str(upper*100) if total else None,"threshold_state":state},"items":out}
if __name__=="__main__":
    try:print(json.dumps(audit(parse(sys.stdin.read(500001))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
