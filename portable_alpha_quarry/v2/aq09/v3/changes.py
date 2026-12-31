"""AQ09 V3-A two-edition generated-template change-impact receipt; no formula evaluation."""
import sys,json,base64,hashlib,xml.etree.ElementTree as ET
from collections import defaultdict,deque
import adapter_pinned as ad
import audit_pinned as au
import reconcile_pinned as re
MAX_INPUT=800000
class Refusal(ValueError):pass
def need(ok,reason):
    if not ok:raise Refusal(reason)
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"duplicate_json_key");d[k]=v
    return d
def side(name,obj):
    need(type(obj) is dict and set(obj)=={"assumptions","workbook_base64"},name+"_schema")
    enc=obj["workbook_base64"]
    need(type(enc) is str and len(enc)<=4*((ad.MAX_ZIP+2)//3),name+"_base64_limit")
    try:b=base64.b64decode(enc,validate=True)
    except ValueError:raise Refusal(name+"_base64_invalid")
    try:r,rc=re.reconcile(obj)
    except re.Refusal as exc:raise Refusal(name+"_reconcile:"+str(exc))
    need(rc==0,name+"_mismatch:"+str(r.get("kind","unknown")))
    try:
        cellmap=ad.adapter(b)
        audit=au.audit(cellmap)
    except (ValueError,UnicodeError,ET.ParseError,RuntimeError,OverflowError,RecursionError,NotImplementedError) as exc:
        raise Refusal(name+"_adapter:"+str(exc) if isinstance(exc,ad.Invalid) else name+"_adapter_invalid")
    need(audit["verdict"]=="clear" and not audit["issues"] and not audit["cycles"],name+"_audit_incomplete")
    f={s.lower()+"!"+c:entry["formula"] for s,cells in cellmap["sheets"].items() for c,entry in cells.items() if "formula" in entry}
    graph={k:set(v) for k,v in audit["dependencies"].items()}
    need(set(f)==set(graph),name+"_audit_formula_mismatch")
    # Inert cached integers from strictly structurally reconciled, already validated ZIP only.
    raw=ad.unpack(b)
    root=ET.fromstring(raw["xl/worksheets/sheet2.xml"])
    values={}
    for row in root[0]:
        for c in row:
            ref="scenarios!"+c.attrib["r"]
            if ref in f:values[ref]=int(c[-1].text)
    need(set(values)==set(f),name+"_cache_coverage")
    q=obj["assumptions"]
    lit={"assumptions!D2":q["fixed_cost_cents"],"assumptions!E2":q["title"]}
    for col,key in zip("ABC",("quantities","unit_cost_cents","batches")):
        lit.update({"assumptions!"+col+str(i):v for i,v in enumerate(q[key],2)})
    # Confirm raw values against the independently rebuilt expected structural tuples used by reconcile.
    exp,_=re.expected(q);sheet=exp["xl/worksheets/sheet2.xml"];expected={}
    for row in sheet[3][0][3]:
        for c in row[3]:
            ref="scenarios!"+dict(c[1])["r"]
            if ref in f:expected[ref]=int(c[3][-1][2])
    need(expected==values,name+"_cache_expectation_failure")
    return lit,f,graph,values,{"workbook_sha256":hashlib.sha256(b).hexdigest(),"formulas":len(f),
        "explicit_cells":audit["cells"],"edges":audit["edges"],"scenario_count":r["scenario_count"],
        "source_and_caches_reconciled":True,"cache_values_checked":len(values),
        "axis_lengths":[len(q[k]) for k in ("quantities","unit_cost_cents","batches")]}
def diff(a,b):
    return [{"cell":k,"before":a.get(k),"after":b.get(k)} for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
def impact(lit,g,changed,topology):
    reverse=defaultdict(set)
    for f,refs in g.items():
        for ref in refs:reverse[ref].add(f)
    def walk(roots):
        q=deque(roots);seen=set()
        while q:
            for f in reverse[q.popleft()]:
                if f not in seen:seen.add(f);q.append(f)
        return seen
    roots=changed&lit.keys()
    direct=set()
    for k in roots:direct.update(reverse[k])
    downstream=walk(roots)
    tr=topology&g.keys()
    top=tr|walk(tr)
    return {"direct_from_assumptions":sorted(direct),"transitive_from_assumptions":sorted(downstream-direct),
            "topology_affected_including_roots":sorted(top),"affected":sorted(downstream|top)}
def compare(req):
    need(type(req) is dict and set(req)=={"schema","before","after"} and req["schema"]=="aq09-template-edition-change-v1","request_schema")
    l,f,g,v,meta=side("before",req["before"]);L,F,G,V,META=side("after",req["after"])
    de=diff(l,L);fe=diff(f,F);ch={x["cell"] for x in de};top={x["cell"] for x in fe}
    a=impact(l,g,ch,top);b=impact(L,G,ch,top)
    edges={(k,r) for k,refs in g.items() for r in refs};E={(k,r) for k,refs in G.items() for r in refs}
    affected=set(a["affected"])|set(b["affected"]);common=v.keys()&V.keys()
    caches=[{"cell":k,"before":v[k],"after":V[k]} for k in sorted(common) if v[k]!=V[k]]
    need(all(x["cell"] in affected for x in caches),"unexpected_cache_change_outside_impact")
    return {"schema":"aq09-template-edition-result-v1","scope":"synthetic_generated_template_static_only",
        "coordinate_identity_only":True,"grid_shape_changed":meta["axis_lengths"]!=META["axis_lengths"],
        "before":meta,"after":META,"assumption_edits":de,"formula_edits":fe,
        "edges_added":sorted(E-edges),"edges_removed":sorted(edges-E),"before_impact":a,"after_impact":b,
        "common_cache_changes":caches,"cache_changes_within_impact":True,
        "impacted_common_cache_unchanged":sorted(k for k in common&affected if v[k]==V[k]),
        "untouched_common_formulas":sorted(k for k in common-affected if f[k]==F[k]),
        "recalculation_executed":False}
def main():
    def emit(x,rc): print(json.dumps(x,sort_keys=True,separators=(",",":")));return rc
    data=sys.stdin.buffer.read(MAX_INPUT+1)
    if len(data)>MAX_INPUT:return emit({"error":"input_limit"},2)
    try:
        q=json.loads(data.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(Refusal("nonfinite")))
        return emit(compare(q),0)
    except Refusal as exc:return emit({"error":str(exc)},2)
    except (ValueError,OverflowError,UnicodeError,RecursionError,RuntimeError,ET.ParseError,TypeError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
