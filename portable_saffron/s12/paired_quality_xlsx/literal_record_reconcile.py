"""Compare two supplied literal records; retain conflicts and absent-vs-null."""
import json
import hashlib
def safe_text(x,n):
    return type(x) is str and len(x)<=n and not any(0xd800<=ord(c)<=0xdfff for c in x)
def scalar(x):
    return x is None or type(x) is bool or (type(x) is int and abs(x)<=9007199254740991) or safe_text(x,1024)
def equal(a,b):
    return type(a) is type(b) and a==b
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def reconcile(a):
    if type(a) is not dict or set(a)!={"left","right"}:raise ValueError("expected two record snapshots")
    left,right=a["left"],a["right"]
    for r in (left,right):
        if type(r) is not dict or len(r)>128 or any(not safe_text(k,128) or not k or not scalar(v) for k,v in r.items()):
            raise ValueError("bounded literal scalar record required")
    merged={}; fields=[];counts={k:0 for k in ("agreed","left_only","right_only","conflict")}
    for k in sorted(left.keys()|right.keys()):
        l=k in left;r=k in right
        item={"field":k,"left":{"present":l},"right":{"present":r}}
        if l:item["left"]["value"]=left[k]
        if r:item["right"]["value"]=right[k]
        if l and r:
            if equal(left[k],right[k]):s="agreed";merged[k]=left[k]
            else:s="conflict"
        elif l:s="left_only";merged[k]=left[k]
        else:s="right_only";merged[k]=right[k]
        item["status"]=s;counts[s]+=1;fields.append(item)
    return {"uncontested":merged,"fields":fields,"counts":counts,"complete":counts["conflict"]==0,"left_sha256":digest(left),"right_sha256":digest(right),"note":"Conflict values preserved; no inferred choice or identity match."}
