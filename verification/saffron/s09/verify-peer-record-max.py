"""Independent type-preserving maximum two-record reconstruction."""
import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1]);pin="08e4c424b204e9cc8ed5d2dec7b703b62d16b35f763e0db35bb1158ad49b4828"
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(d):return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
assert sha((root/"literal_record_reconcile.py").read_bytes())==pin
sys.path.insert(0,str(root))
from literal_record_reconcile import reconcile
def key(i):return ("Aé中🟦e\u0301"*22)[:124]+f"{i:04d}"
assert len(key(0))==128
text=("Aé中🟦e\u0301\n"*147)[:1024];assert len(text)==1024
l={key(i):text for i in range(128)}
cases=[("disjoint",l,{key(i):text for i in range(128,256)}),("same",l,l.copy()),("mixed",{key(i):[None,False,0,"",text,"-0",9007199254740991,-9007199254740991][i%8] for i in range(128)},{key(i):[None,0,False,"",text,"0",9007199254740991,-9007199254740991][i%8] for i in range(64,192)})]
results=[]
for name,left,right in cases:
    a=reconcile({"left":left,"right":right});ex_l={};ex_r={};counts={k:0 for k in ("agreed","left_only","right_only","conflict")};merged={}
    union=sorted(set(left)|set(right));assert [f["field"] for f in a["fields"]]==union
    for f in a["fields"]:
        k=f["field"];lpres=k in left;rpres=k in right
        assert f["left"]["present"] is lpres and f["right"]["present"] is rpres
        if lpres:ex_l[k]=f["left"]["value"]
        if rpres:ex_r[k]=f["right"]["value"]
        if lpres and rpres:s="agreed" if canon(left[k])==canon(right[k]) else "conflict"
        else:s="left_only" if lpres else "right_only"
        assert f["status"]==s;counts[s]+=1
        if s!="conflict":merged[k]=left[k] if lpres else right[k]
    assert canon(ex_l)==canon(left) and canon(ex_r)==canon(right)
    assert canon(a["uncontested"])==canon(merged) and counts==a["counts"]
    assert a["left_sha256"]==sha(canon(left)) and a["right_sha256"]==sha(canon(right))
    assert a==reconcile({"left":dict(reversed(list(left.items()))),"right":dict(reversed(list(right.items())))})
    results.append({"case":name,"fields":len(union),"counts":counts,"exact_roundtrip":True,"result_sha256":sha(canon(a))})
for bad in [{"left":{key(i):0 for i in range(129)},"right":{}},{"left":{key(0)+"X":0},"right":{}},{"left":{key(0):text+"X"},"right":{}},{"left":{key(0):2**53},"right":{}}]:
    try:reconcile(bad)
    except ValueError:pass
    else:raise AssertionError("boundary accepted")
print(json.dumps({"scope":"actual isolated synthetic literal two-record comparison; not external identity or host","source_ref":"7438574e4939e9854df49ec3ad59533bdc941d60","source_sha256":pin,"results":results,"refusals":4,"max_key_codepoints":128,"max_text_codepoints":1024,"python":sys.version.split()[0]},sort_keys=True,indent=2))
