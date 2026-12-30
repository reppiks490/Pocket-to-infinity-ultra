"""Offline, single-currency ledger workbench over supplied entries only."""
from collections import defaultdict
from datetime import date
import re

from .contracts import Route, Refused, fields


DESCRIPTIONS = {
    "ledger.normalize": "Normalize signed decimal ledger strings, compute control totals and flag repeated entries.",
    "ledger.match": "Match two statements by reference, signed amount and date tolerance. Hold ambiguous pairs.",
    "ledger.prove": "Independently verify ledger matches, check control totals and export discrepancies as CSV.",
    "ledger.aging": "Age open amounts against a supplied date using due dates and signed credits.",
}
DATE = {"type":"string","pattern":"^(19|20)[0-9]{2}-[0-9]{2}-[0-9]{2}$"}
ID = {"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,19}$"}
REFERENCE = {"type":"string","minLength":1,"maxLength":32,"pattern":"^ *[A-Za-z0-9][A-Za-z0-9 ._:/#-]*$"}
AMOUNT = {"type":"string","minLength":1,"maxLength":32,
          "description":"Signed decimal string with up to 12 whole digits and 2 fractional digits."}
CONTROL = {**AMOUNT,"description":"Independently supplied total with up to 14 whole and 2 fractional digits."}
DAYS = {"type":"integer","minimum":0,"maximum":31,"default":0}
COLUMNS = ["side","id","date","reference","amount","reason","candidate_count"]
PRICE = re.compile(r"([+-]?)([0-9]{1,14}|[0-9]{1,3}(?:,[0-9]{3}){1,4})(?:\.([0-9]{1,2}))?")


def obj(props, optional=()):
    return {"type":"object","properties":props,"required":[k for k in props if k not in optional],
            "additionalProperties":False}


ROWS = {"type":"array","maxItems":80,"items":obj(dict(id=ID,date=DATE,amount=AMOUNT,reference=REFERENCE))}
PAIRS = {"type":"array","maxItems":80,"items":obj(dict(left=ID,right=ID,day_gap=DAYS))}
SCHEMAS = {
    "ledger.normalize":obj(dict(rows=ROWS)),
    "ledger.match":obj(dict(left=ROWS,right=ROWS,days=DAYS),["days"]),
    "ledger.prove":obj(dict(left=ROWS,right=ROWS,pairs=PAIRS,days=DAYS,left_control=CONTROL,right_control=CONTROL),
                       ["days","left_control","right_control"]),
    "ledger.aging":obj(dict(rows=ROWS,as_of=DATE)),
}


def need(ok, why="Invalid ledger input"):
    if not ok:
        raise Refused(why)


def day(s):
    need(isinstance(s,str) and re.fullmatch(DATE["pattern"],s),"Use a calendar date YYYY-MM-DD from 1900 to 2099")
    try:
        return date.fromisoformat(s).toordinal()
    except ValueError:
        raise Refused("Invalid ledger calendar date") from None


def cents(s, width=12):
    need(isinstance(s,str) and 1<=len(s)<=32,"Supply amounts as two-place decimal strings")
    s=s.strip(" ")
    credit=s.startswith("(") and s.endswith(")")
    m=PRICE.fullmatch(s[1:-1] if credit else s)
    need(m is not None and not (credit and m[1]),"Malformed signed amount or excess fractional precision")
    whole=m[2].replace(",","")
    need(len(whole)<=width,"Amount exceeds digit limit")
    n=100*int(whole)+int((m[3] or "").ljust(2,"0"))
    return -n if credit or m[1]=="-" else n


def money(n):
    return ("-" if n<0 else "")+str(abs(n)//100)+"."+str(abs(n)%100).zfill(2)


def identifier(s):
    need(isinstance(s,str) and re.fullmatch(ID["pattern"],s),"Invalid ledger ID")


def window(n):
    need(type(n) in (float,int) and 0<=n<=31 and int(n)==n,"Date tolerance must be 0 to 31 days")
    return int(n)


def normalized(rows):
    need(isinstance(rows,list) and len(rows)<=80,"Supply at most 80 entries per side")
    ids=set()
    result=[]
    for r in rows:
        fields(r,ROWS["items"]["required"])
        identifier(r["id"])
        need(r["id"] not in ids,"Each row requires a distinct ID within its statement")
        ids.add(r["id"])
        day(r["date"])
        ref=r["reference"]
        need(isinstance(ref,str) and len(ref)<=32 and re.fullmatch(REFERENCE["pattern"],ref),
             "Reference must begin with an alphanumeric and use at most 32 safe ASCII characters")
        result.append(dict(id=r["id"],date=r["date"],amount=money(cents(r["amount"])),
                           reference=" ".join(ref.split()).upper()))
    return sorted(result,key=lambda r:r["id"])


def validate(route,a):
    schema=SCHEMAS[route]
    fields(a,schema["required"],schema["properties"])
    if route in ("ledger.normalize","ledger.aging"):
        result={"rows":normalized(a["rows"])}
        if route=="ledger.aging":
            day(a["as_of"])
            result["as_of"]=a["as_of"]
        return result
    result={k:normalized(a[k]) for k in ("left","right")}
    need(result["left"] or result["right"],"Supply at least one statement entry")
    result["days"]=window(a.get("days",0))
    if route=="ledger.prove":
        pairs=a["pairs"]
        need(isinstance(pairs,list) and len(pairs)<=80,"Supply at most 80 pairs")
        result["pairs"]=[]
        for p in pairs:
            fields(p,PAIRS["items"]["required"])
            identifier(p["left"])
            identifier(p["right"])
            result["pairs"].append(dict(left=p["left"],right=p["right"],day_gap=window(p["day_gap"])))
        for k in ("left_control","right_control"):
            if k in a:
                result[k]=money(cents(a[k],14))
    return result


def total(rows):
    return sum(cents(x["amount"]) for x in rows)


def normalize(rows):
    groups=defaultdict(list)
    for x in rows:
        groups[(x["date"],x["reference"],x["amount"])].append(x["id"])
    return dict(rows=rows,count=len(rows),total=money(total(rows)),
                duplicate_groups=[g for g in groups.values() if len(g)>1])


def candidates(rows,other,days):
    """Index the peer side, keeping every candidate even for duplicated keys."""
    by_ref=set()
    groups=defaultdict(list)
    for x in other:
        by_ref.add(x["reference"])
        groups[x["reference"],x["amount"]].append((x["id"],day(x["date"])))
    options={}
    reasons={}
    for x in rows:
        ref=x["reference"]
        at=day(x["date"])
        group=groups[ref,x["amount"]]
        available=[(key,abs(at-when)) for key,when in group if abs(at-when)<=days]
        options[x["id"]]=available
        reasons[x["id"]]=("AMBIGUOUS" if available else "DATE_GAP" if group else
                          "AMOUNT_MISMATCH" if ref in by_ref else "REFERENCE_ABSENT")
    return options,reasons


def unmatched(side,rows,used,options,reasons):
    return [dict(side=side,**x,reason=reasons[x["id"]],candidate_count=len(options[x["id"]]))
            for x in rows if x["id"] not in used]


def match(left,right,days):
    lo,lr=candidates(left,right,days)
    ro,rr=candidates(right,left,days)
    pairs=[]
    for key,targets in lo.items():
        if len(targets)==1 and len(ro[targets[0][0]])==1:
            peer,gap=targets[0]
            pairs.append(dict(left=key,right=peer,day_gap=gap))
    pending=unmatched("left",left,{p["left"] for p in pairs},lo,lr)
    pending+=unmatched("right",right,{p["right"] for p in pairs},ro,rr)
    return dict(pairs=pairs,matched_count=len(pairs),unmatched=pending,unmatched_count=len(pending),
                ambiguous_count=sum(x["reason"]=="AMBIGUOUS" for x in pending))


def proof_matrix(left,right,days):
    # A separate full pairwise pass. Never trust the matcher or its counts.
    matrix=[{x["id"]:[] for x in side} for side in (left,right)]
    reasons=[{x["id"]:"REFERENCE_ABSENT" for x in side} for side in (left,right)]
    grade=["REFERENCE_ABSENT","AMOUNT_MISMATCH","DATE_GAP","AMBIGUOUS"]
    for a in left:
        for b in right:
            if a["reference"]!=b["reference"]:
                continue
            gap=abs(day(a["date"])-day(b["date"]))
            level=1 if cents(a["amount"])!=cents(b["amount"]) else 2 if gap>days else 3
            for i,(u,v) in enumerate(((a,b),(b,a))):
                uid=u["id"]
                if level>grade.index(reasons[i][uid]):
                    reasons[i][uid]=grade[level]
                if level==3:
                    matrix[i][uid].append((v["id"],gap))
    expected={}
    for key,targets in matrix[0].items():
        if len(targets)==1:
            peer,gap=targets[0]
            if matrix[1][peer]==[(key,gap)]:
                expected[key]=(peer,gap)
                reasons[0][key]=reasons[1][peer]="MISSING_PROOF"
    return expected,matrix,reasons


def prove(left,right,pairs,days,left_control=None,right_control=None):
    expected,matrix,reasons=proof_matrix(left,right,days)
    used=[set(),set()]
    issues=[]
    for index,p in enumerate(pairs,1):
        key,peer=p["left"],p["right"]
        if expected.get(key)!=(peer,p["day_gap"]):
            issues.append(f"PAIR_{index}_UNSUPPORTED")
        elif key in used[0] or peer in used[1]:
            issues.append(f"PAIR_{index}_REUSED")
        else:
            used[0].add(key)
            used[1].add(peer)
    if len(expected)!=len(used[0]):
        issues.append("MISSING_PAIRS")
    lt,rt=total(left),total(right)
    for label,control,n in [("LEFT",left_control,lt),("RIGHT",right_control,rt)]:
        if control is not None and cents(control,14)!=n:
            issues.append(label+"_CONTROL_MISMATCH")
    pending=unmatched("left",left,used[0],matrix[0],reasons[0])
    pending+=unmatched("right",right,used[1],matrix[1],reasons[1])
    matched=total(x for x in left if x["id"] in used[0])
    lres=total(x for x in pending if x["side"]=="left")
    rres=total(x for x in pending if x["side"]=="right")
    if lt!=lres+matched or rt!=rres+matched or len(pending)+2*len(used[0])!=len(left)+len(right):
        issues.append("CONTROL_IDENTITY_FAILED")
    # All fields use restricted ASCII alphabets. Numeric cells are fixed decimals.
    csv=",".join(COLUMNS)+"\r\n"+"".join(",".join(str(r[k]) for k in COLUMNS)+"\r\n" for r in pending)
    status="INVALID" if issues else "REVIEW" if pending else "BALANCED"
    return dict(status=status,valid=not issues,balanced=status=="BALANCED",matched_count=len(used[0]),
                unmatched_count=len(pending),left_total=money(lt),right_total=money(rt),difference=money(lt-rt),
                matched_total=money(matched),left_residual=money(lres),right_residual=money(rres),
                issues=issues,exceptions=pending,csv=csv)


def aging(rows,as_of):
    at=day(as_of)
    labels=["CURRENT","1-30","31-60","61-90","91+"]
    groups=[[] for _ in labels]
    for x in rows:
        age=at-day(x["date"])
        groups[sum(age>threshold for threshold in (0,30,60,90))].append(x)
    buckets=[dict(label=label,count=len(g),total=money(total(g)),ids=[x["id"] for x in g])
             for label,g in zip(labels,groups)]
    return dict(as_of=as_of,total=money(total(rows)),overdue_total=money(total(rows)-total(groups[0])),
                overdue_count=len(rows)-len(groups[0]),buckets=buckets)


def routes():
    operations={"ledger.normalize":normalize,"ledger.match":match,"ledger.prove":prove,"ledger.aging":aging}
    return {r:Route(DESCRIPTIONS[r],"Pocket local statement reconciliation","local_compute",
                    lambda a,_,r=r:operations[r](**a),lambda a,r=r:validate(r,a),input_schema=SCHEMAS[r])
            for r in operations}
