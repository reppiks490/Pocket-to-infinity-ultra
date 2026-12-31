"""AQ12-V2 explicit legacy anchor migration ledger; no executable redirects."""
import hashlib, json, pathlib, re, sys
MAX_BYTES=524288
MAX_MAPPINGS=120
PIN="043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53"
ID=re.compile(r"[a-z][a-z0-9-]{0,59}")
def require(ok):
    if not ok: raise ValueError("invalid_request")
def unique(pairs):
    result={}
    for k,v in pairs:
        require(k not in result);result[k]=v
    return result
def constant(_): raise ValueError("invalid_request")
def ident(x):
    require(isinstance(x,str) and ID.fullmatch(x) is not None)
    return x
def compiler():
    # Read exactly the audited bytes once, then compile only those bytes.
    data=pathlib.Path(__file__).with_name("manual_pinned.py").read_bytes()
    require(hashlib.sha256(data).hexdigest()==PIN)
    ns={"__name__":"pinned_manual"}
    exec(compile(data,"manual_pinned.py","exec"),ns)
    return ns["compile_manual"]
def migrate(req):
    require(isinstance(req,dict) and set(req)=={"old","new","mappings"})
    compile_manual=compiler()
    old={x["id"]:x["anchor"] for x in compile_manual(req["old"])["outline"]}
    new={x["id"]:x["anchor"] for x in compile_manual(req["new"])["outline"]}
    edges=req["mappings"]
    require(isinstance(edges,list) and len(edges)<=MAX_MAPPINGS)
    removed=set(old)-set(new)
    mapping={};destinations=set()
    for edge in edges:
        require(isinstance(edge,dict) and set(edge)=={"from","to"})
        a,b=ident(edge["from"]),ident(edge["to"])
        require(a in removed and a not in mapping and b in set(old)|set(new) and b not in destinations)
        mapping[a]=b;destinations.add(b)
    redirect={};chains={}
    for source in sorted(mapping):
        seen=set();seq=[source];cur=source
        while cur not in new:
            require(cur in mapping and cur not in seen)
            seen.add(cur);cur=mapping[cur];seq.append(cur)
        start="#"+old[source]
        redirect[start]="#"+new[cur]
        chains[start]=["#"+(new[x] if x in new else old[x]) for x in seq]
    def fragments(ids,lookup):return ["#"+lookup[x] for x in sorted(ids)]
    return {"old_anchors":fragments(old,old),"new_anchors":fragments(new,new),
        "retained":fragments(set(old)&set(new),new),"added":fragments(set(new)-set(old),new),
        "unresolved":fragments(removed-set(mapping),old),
        "redirect_index":redirect,"chains":chains}
def main():
    try:
        data=sys.stdin.buffer.read(MAX_BYTES+1);require(len(data)<=MAX_BYTES)
        req=json.loads(data.decode("utf-8"),object_pairs_hook=unique,parse_constant=constant)
        print(json.dumps(migrate(req),ensure_ascii=True,sort_keys=True,allow_nan=False))
        return 0
    except (OSError,ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":"invalid_request"}',file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())

