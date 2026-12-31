"""Compare two bounded compiled manuals' navigation, not arbitrary text or markup."""
import hashlib
import json
from collections import Counter,defaultdict
from html.parser import HTMLParser
from pathlib import Path
import sys

PIN="043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53"
MAX_BYTES=524288
MAX_MANUAL=262144
CATEGORIES=("newly_broken","newly_resolved","known_broken","unchanged_resolved",
            "added_broken","added_resolved","removed_broken","removed_resolved")

class Refusal(ValueError):
    def __init__(self,code,side=None):
        super().__init__(code)
        self.code,self.side=code,side

def load_compiler():
    """Execute only the statically reviewed original compiler bytes, never caller code."""
    try:
        with Path(__file__).resolve().with_name("manual_pinned.py").open("rb") as source:
            b=source.read(65537)
    except OSError:
        raise Refusal("compiler_pin") from None
    if hashlib.sha256(b).hexdigest()!=PIN:
        raise Refusal("compiler_pin")
    namespace={"__name__":"manual_pinned"}
    exec(compile(b,"manual_pinned.py","exec"),namespace) # only exact pinned first-party source
    return namespace["compile_manual"]

class NavigationParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.headings=[]
        self.links=[]
        self.all_ids=[]
    def handle_starttag(self,tag,attrs):
        ids=[v for k,v in attrs if k=="id"]
        self.all_ids.extend(ids)
        if tag in ("h2","h3","h4","h5"):
            self.headings.append((tag,ids))
        if tag=="a":
            self.links.extend(v for k,v in attrs if k=="href")

def verify_navigation(out):
    parser=NavigationParser()
    parser.feed(out["html"]);parser.close()
    outline=out["outline"]
    anchors=[x["anchor"] for x in outline]
    expected_headings=[("h"+str(x["level"]+1),[x["anchor"]]) for x in outline]
    expected_links=Counter("#"+a for a in anchors)
    expected_links.update("#s-"+r["target"] for r in out["reference_audit"] if r["status"]=="resolved")
    if parser.headings!=expected_headings or parser.all_ids!=anchors or Counter(parser.links)!=expected_links or len(anchors)!=len(set(anchors)):
        raise Refusal("compiler_navigation")
    return True

def compile_checked(fn,req,side):
    try:
        if len(json.dumps(req,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii"))>MAX_MANUAL:
            raise Refusal("manual_limit",side)
        out=fn(req)
        verify_navigation(out)
        return out
    except Refusal:
        raise
    except (ValueError,TypeError,OverflowError,RecursionError):
        raise Refusal("invalid_request",side) from None

def section_changes(a,b):
    before={r["id"]:r for r in a["outline"]}
    after={r["id"]:r for r in b["outline"]}
    common=sorted(before.keys()&after.keys())
    preserved=[before[i]["anchor"] for i in common if before[i]["anchor"]==after[i]["anchor"]]
    return {"added_ids":sorted(after.keys()-before.keys()),"removed_ids":sorted(before.keys()-after.keys()),
            "renamed_ids":[i for i in common if before[i]["title"]!=after[i]["title"]],
            "reparented_ids":[i for i in common if before[i]["parent"]!=after[i]["parent"]],
            "level_changed_ids":[i for i in common if before[i]["level"]!=after[i]["level"]],
            "preserved_anchors":sorted(preserved),
            "anchor_changes":[{"id":i,"before":before[i]["anchor"],"after":after[i]["anchor"]} for i in common if before[i]["anchor"]!=after[i]["anchor"]],
            "parent_changes":[{"id":i,"before":before[i]["parent"],"after":after[i]["parent"]} for i in common if before[i]["parent"]!=after[i]["parent"]]}

def groups(out):
    g=defaultdict(list)
    for r in out["reference_audit"]:
        g[(r["source"],r["target"])].append(r)
    return g

def reference_changes(a,b):
    before,after=groups(a),groups(b)
    totals=dict.fromkeys(CATEGORIES,0)
    rows=[]
    for source,target in sorted(before.keys()|after.keys()):
        old,new=before[(source,target)],after[(source,target)]
        olds=old[0]["status"] if old else None
        news=new[0]["status"] if new else None
        if any(r["status"]!=olds for r in old) or any(r["status"]!=news for r in new):
            raise Refusal("compiler_navigation")
        matched=min(len(old),len(new))
        changes=dict.fromkeys(CATEGORIES,0)
        if matched:
            if olds=="resolved" and news=="broken":
                changes["newly_broken"]=matched
            elif olds=="broken" and news=="resolved":
                changes["newly_resolved"]=matched
            elif olds=="broken":
                changes["known_broken"]=matched
            else:
                changes["unchanged_resolved"]=matched
        if len(old)>matched:
            changes["removed_"+olds]=len(old)-matched
        if len(new)>matched:
            changes["added_"+news]=len(new)-matched
        for k,v in changes.items():
            totals[k]+=v
        rows.append({"source":source,"target":target,"before_status":olds,"after_status":news,
                     "before_block_indexes":[r["block_index"] for r in old],
                     "after_block_indexes":[r["block_index"] for r in new],"counts":changes})
    return totals,rows

def compare(req):
    if not isinstance(req,dict) or set(req)!={"before","after"}:
        raise Refusal("invalid_request")
    fn=load_compiler()
    before=compile_checked(fn,req["before"],"before")
    after=compile_checked(fn,req["after"],"after")
    counts,rows=reference_changes(before,after)
    return {"sections":section_changes(before,after),"reference_counts":counts,"reference_groups":rows,
            "compiler_counts":{"before":before["counts"],"after":after["counts"]},
            "compiler_navigation_verified":{"before":True,"after":True},"compiler_sha256":PIN,
            "scope":"explicit section ID and source-target reference multiplicity only; no semantic text, inferred identity, external link, or user document assertion"}

def unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:
            raise Refusal("invalid_request")
        obj[k]=v
    return obj

def constant(_):
    raise Refusal("invalid_request")

def main():
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    try:
        if len(raw)>MAX_BYTES:
            raise Refusal("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=constant)
        result=compare(req);status=0
    except Refusal as exc:
        result={"error":exc.code}
        if exc.side is not None:
            result["side"]=exc.side
        status=2
    except (ValueError,TypeError,UnicodeError,RecursionError):
        result={"error":"invalid_request"};status=2
    print(json.dumps(result,ensure_ascii=True,sort_keys=True,allow_nan=False,separators=(",",":")))
    return status

if __name__=="__main__":sys.exit(main())
