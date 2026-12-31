"""Independent exact literal Unicode anchor and cooccurrence boundary qualification."""
import hashlib,itertools,json,pathlib,sys
root=pathlib.Path(sys.argv[1]);pin="867817eba151d882fc1b96491f62c75a116d65a6eb42012cd6de40f957f017eb"
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((root/"anchored_tag_index.py").read_bytes())==pin
sys.path.insert(0,str(root))
from anchored_tag_index import index
labels=["é","e\u0301","🟦","中"]+[f"Topic{i:02d}" for i in range(60)]
body=("Aé中🟦e\u0301\n"*1171)[:8192]
assert len(body)==8192
notes=[]
for i in range(64):
    claims=[]
    for j in range(4):
        s=7168+j*256
        claims.append({"tag":labels[(i+j*16)%64],"start":s,"end":s+256,"quote":body[s:s+256]})
    notes.append({"id":f"N{i:02d}","text":body,"sha256":sha(body.encode()),"tags":claims})
d=index({"notes":notes[::-1]});assert d==index({"notes":notes})
assert d["note_count"]==64 and d["anchor_count"]==256 and len(d["tags"])==64
expected={}
for n in notes:
    for t in n["tags"]:
        expected.setdefault(t["tag"],[]).append({"note_id":n["id"],"source_sha256":n["sha256"],"start":t["start"],"end":t["end"],"quote":t["quote"]})
assert {t["tag"]:t["anchors"] for t in d["tags"]}==expected
assert {t["tag"]:t["note_count"] for t in d["tags"]}=={k:len({x["note_id"] for x in v}) for k,v in expected.items()}
pairs={}
for x,y in itertools.combinations(sorted(labels),2):
    ns=sorted(n["id"] for n in notes if {x,y}<={c["tag"] for c in n["tags"]})
    if ns:pairs[x,y]=ns
assert {(p["left"],p["right"]):p["note_ids"] for p in d["cooccurrences"]}==pairs
assert "é" in expected and "e\u0301" in expected and d["untagged_note_ids"]==[]
# Independent byte-offset confusion, extra 257th anchor, and 65th note.
n=notes[0];t=n["tags"][0];byte=len(body[:t["start"]].encode())
bad=[{"notes":[{**n,"tags":[{**t,"start":byte,"end":byte+len(t["quote"].encode())}]}]},{"notes":notes+[{**n,"id":"N64"}]},{"notes":[{**n,"tags":n["tags"]+[{"tag":"é","start":0,"end":1,"quote":body[0]}]}]+notes[1:]}]
for b in bad:
    try:index(b)
    except ValueError:pass
    else:raise AssertionError("expected refusal")
print(json.dumps({"scope":"actual isolated literal synthetic text anchors, no source truth or inferred relationship","source_ref":"a8ab164b71ff8fd4225e3a195a28131f064eb310","source_sha256":pin,"python":sys.version.split()[0],"notes":64,"body_codepoints":len(body),"body_bytes":len(body.encode()),"anchors":256,"quote_codepoints_each":256,"distinct_labels":64,"cooccurrences":len(pairs),"exact_order_independent":True,"refusals":3,"result_sha256":sha(json.dumps(d,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode())},sort_keys=True,indent=2))
