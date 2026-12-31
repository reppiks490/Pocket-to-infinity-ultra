"""Fixed offline recomputed contract and separate coverage/compatibility dossier."""
from __future__ import annotations
import builtins
import hashlib
import html
import json
from pathlib import Path
import sys
from types import ModuleType
import unicodedata

SOURCE_PINS=(
 ("portable_lattice/l01/schema_drift.py",6188,"ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9"),
 ("portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
 ("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
 ("portable_lattice/l03/grid_coverage.py",5739,"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"),
 ("portable_lattice/l09/interval_ledger.py",6380,"8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"),
 ("portable_lattice/l18/reconcile.py",5846,"d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8"),
 ("portable_lattice/l18/intervals/bounds_audit.py",6536,"2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8"),
 ("portable_lattice/l18/frontier/frontier.py",5828,"12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0"),
 ("portable_lattice/l19/exception-dossier/dossier.py",15187,"ba537136e99b0beee5035774de6e7c5597d1b9bf15e56ad9ba0869674923d688"),
 ("portable_lattice/l13/contract-check/contract_check.py",10471,"a5f3ddb6e48e304dd810768224b2ae63f2fd4e50c59919be000bc12481683398"))
ROOT=Path(__file__).resolve().parents[3]

def _hash(b):return hashlib.sha256(b).hexdigest()

def _activate():
    # Preflight the entire literal closure before any dependency activation.
    checked={}
    try:
        for relative,size,pin in SOURCE_PINS:
            path=ROOT/relative
            with path.open("rb") as source:data=source.read(size+1)
            if len(data)!=size or _hash(data)!=pin:raise ImportError("pinned_dependency_mismatch")
            checked[relative]=(path,data)
    except OSError:
        raise ImportError("pinned_dependency_mismatch") from None
    # All known source is exact. A's fixed literal import edges map only to
    # in-memory reviewed modules. No global import hook or path resolution
    # for these edges. L13's own fixed gate independently rechecks and
    # compiles its three exact standalone source dependencies before activation.
    names=(
        ("grid","portable_lattice/l03/grid_coverage.py"),
        ("interval","portable_lattice/l09/interval_ledger.py"),
        ("reconcile","portable_lattice/l18/reconcile.py"),
        ("bounds","portable_lattice/l18/intervals/bounds_audit.py"),
        ("frontier","portable_lattice/l18/frontier/frontier.py"),
        ("dossier","portable_lattice/l19/exception-dossier/dossier.py"),
        ("contract","portable_lattice/l13/contract-check/contract_check.py"))
    modules={name:ModuleType("_lattice_l19_contract_dossier_"+name) for name,_ in names}
    l18=ModuleType("_lattice_l19_fixed_l18");l18.reconcile=modules["reconcile"]
    intervals=ModuleType("_lattice_l19_fixed_l18_intervals");intervals.bounds_audit=modules["bounds"]
    fixed={"portable_lattice.l03.grid_coverage":modules["grid"],
           "portable_lattice.l09.interval_ledger":modules["interval"],
           "portable_lattice.l18":l18,"portable_lattice.l18.intervals":intervals,
           "portable_lattice.l18.frontier.frontier":modules["frontier"]}
    def reviewed_import(name,globals=None,locals=None,fromlist=(),level=0):
        if level==0 and name in fixed and fromlist:return fixed[name]
        if name=="portable_lattice" or name.startswith("portable_lattice.") or level:
            raise ImportError("unreviewed_local_import")
        return builtins.__import__(name,globals,locals,fromlist,level)
    # Compile exactly the same checked bytes. No second source read/cache.
    compiled=[(name,checked[relative][0],compile(checked[relative][1],str(checked[relative][0]),"exec",dont_inherit=True))
              for name,relative in names]
    old_path=list(sys.path)
    try:
        for name,path,code in compiled:
            mod=modules[name];mod.__file__=str(path)
            mod.__dict__["__builtins__"]={**vars(builtins),"__import__":reviewed_import}
            exec(code,mod.__dict__)
    finally:
        # The fixed frontier source inserts its own root; restore it.
        sys.path[:]=old_path
    return modules["contract"],modules["dossier"]

try:
    _CONTRACT,_DOSSIER=_activate()
except (ImportError,OSError,SyntaxError):
    if __name__=="__main__":
        print('{"error":"pinned_dependency_mismatch"}',file=sys.stderr)
        raise SystemExit(2)
    raise

MAX_INPUT_BYTES=6*1024*1024
MAX_OUTPUT_BYTES=4*1024*1024
DIMENSIONS={"contract":"accepted_jsonl_records","dossier":"separate_coverage_and_compatibility"}
ROLES=("contract","grid","interval","frontier")
LIMITATION=("Supplied synthetic contract and three separately verified coverage/compatibility dimensions only. "
            "Accepted row validity, quarantined physical lines, UTC point counts, caller duration units and closed "
            "measurement bounds are distinct. No blended score, source truth, authenticity, external completeness or deployment.")

class Refused(ValueError):pass

def require(ok):
    if not ok:raise Refused("invalid_contract_dossier")

def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def sha(v):return _hash(canon(v))
def _hex(v):return type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v)
def _keys(v,keys):require(type(v) is dict and set(v)==set(keys))

def _label(v):
    require(type(v) is str and bool(v.strip()) and len(v)<=128 and len(v.encode("utf-8","strict"))<=128)
    require(not any(unicodedata.category(c) in {"Cc","Cf","Cs","Zl","Zp"} for c in v))
    return v

def _display(v):
    if v is None:return "Unavailable"
    if type(v) is bool:return "Yes" if v else "No"
    if type(v) in (dict,list):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"))
    return str(v)

def _table(caption,headers,rows):
    return {"caption":caption,"headers":headers,"rows":[[_display(c) for c in row] for row in rows]}

def _verify_wrapper(section,role,canonical,produce):
    _keys(section,{"source_id","dimension","request","source_binding_sha256","request_sha256","receipt_sha256"})
    _label(section["source_id"]);require(section["dimension"]==DIMENSIONS[role])
    require(type(section["request"]) is dict)
    binding={k:section[k] for k in ("source_id","dimension","request")}
    require(all(_hex(section[k]) for k in ("source_binding_sha256","request_sha256","receipt_sha256")))
    require(sha(binding)==section["source_binding_sha256"])
    require(_hash(canonical(section["request"]))==section["request_sha256"])
    result=produce(section["request"])
    require(_hash(canonical(result))==section["receipt_sha256"])
    meta={k:section[k] for k in ("source_id","dimension","source_binding_sha256","request_sha256","receipt_sha256")}
    return meta,result

def _contract_section(meta,r):
    require(r["schema"]=="pocket.lattice.l13.evidence_contract.v1" and r["producer_count_agreement"] is True)
    c=r["counts"]
    require(c["accepted_rows"]+c["rejected_lines"]==c["lines"])
    require(c["valid_accepted_rows"]+c["invalid_accepted_rows"]==c["accepted_rows"])
    require(sum(r["quarantine_reasons"].values())==c["rejected_lines"])
    require(sum(sum(x["violations"].values()) for x in r["violation_table"])==c["violations"])
    require(r["accepted_rows_conform"]==(None if not c["accepted_rows"] else not c["invalid_accepted_rows"]))
    require(r["supplied_source_conforms"]==(False if c["rejected_lines"] or c["invalid_accepted_rows"] else True if c["accepted_rows"] else None))
    require(_hash(r["violation_table_html"].encode("utf-8"))==r["violation_table_html_sha256"])
    status=("no_supplied_lines" if not c["lines"] else "quarantined_only_no_accepted_rows" if not c["accepted_rows"]
            else "partial_quarantine" if c["rejected_lines"] else "accepted_contract_violations" if c["invalid_accepted_rows"]
            else "accepted_rows_conform")
    summary={"counts":c,"accepted_rows_conform":r["accepted_rows_conform"],
             "supplied_source_conforms":r["supplied_source_conforms"],
             "accepted_valid_fraction":{"numerator":c["valid_accepted_rows"],"denominator":c["accepted_rows"]} if c["accepted_rows"] else None,
             "quarantine_reasons":r["quarantine_reasons"],
             "violation_witnesses_omitted":r["violation_witnesses_omitted"],
             "quarantine_witnesses_omitted":r["quarantine_witnesses_omitted"]}
    metrics=_table("Contract evidence (records and physical lines, not clock or duration)",
                   ["Metric","Value","Meaning"],[
        ("Supplied physical lines",c["lines"],"Exact supplied JSONL line denominator"),
        ("Accepted rows",c["accepted_rows"],"Parsed scalar row denominator"),
        ("Valid accepted rows",c["valid_accepted_rows"],"Conforming declared contract"),
        ("Invalid accepted rows",c["invalid_accepted_rows"],"At least one contract violation"),
        ("Quarantined physical lines",c["rejected_lines"],"Not included in accepted-row denominator"),
        ("Total violations",c["violations"],"Field violation occurrences, not distinct rows"),
        ("Accepted valid fraction",summary["accepted_valid_fraction"],"Unavailable when no accepted rows"),
        ("Accepted rows conform",r["accepted_rows_conform"],"Unavailable when no accepted rows"),
        ("Supplied source conforms",r["supplied_source_conforms"],"False with quarantine or invalid accepted rows; unavailable on empty source"),
        ("Quarantine witness omissions",r["quarantine_witnesses_omitted"],"Original upstream witness cap, all counts retained"),
        ("Violation witness omissions",r["violation_witnesses_omitted"],"Original upstream witness cap, all counts retained")])
    fields=_table("Contract field contributions (literal JSON-quoted labels)",
                  ["Field","Declared","Present","Absent","Null","Opportunities","Conforming","Missing required",
                   "Null disallowed","Type disallowed","Unknown field","Total violations"],
                  [(json.dumps(x["field"],ensure_ascii=True),x["declared"],x["present"],x["absent"],x["null"],
                    x["opportunities"],x["conforming_opportunities"],*(x["violations"][k] for k in ("missing_required","null_disallowed","type_disallowed","unknown_field")),sum(x["violations"].values()))
                   for x in r["violation_table"]])
    quarantine=_table("Quarantine reason totals (physical lines)",["Reason","Lines"],sorted(r["quarantine_reasons"].items()))
    return {**meta,"title":"Supplied scalar record contract evidence","status":status,"summary":summary,
            "tables":[metrics,fields,quarantine]}

def _render(machine):
    esc=lambda x:html.escape(x,quote=True)
    out=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
         '<title>Contract and exception dossier</title><style>body{font:1rem/1.5 system-ui,sans-serif;color:#172033;background:#fff;margin:1rem}main{max-width:80rem;margin:auto}section{overflow-x:auto;margin:2rem 0}table{border-collapse:collapse;width:100%;margin:1rem 0}caption{text-align:left;font-weight:bold}th,td{border:1px solid #657084;padding:.45rem;text-align:left;overflow-wrap:anywhere}thead{background:#e7eef8}th[scope=row]{background:#f4f6fa}</style></head><body><main><h1>Contract and exception dossier</h1>',
         "<p>"+esc(LIMITATION)+"</p>"]
    text=["Contract and exception dossier",LIMITATION]
    for upstream_role in ("contract","dossier"):
        u=machine["upstream"][upstream_role]
        line="Verified "+upstream_role+" source: "+u["source_id"]+" | Dimension: "+u["dimension"]
        hashes="Binding SHA-256: "+u["source_binding_sha256"]+" | Request SHA-256: "+u["request_sha256"]+" | Receipt SHA-256: "+u["receipt_sha256"]
        out.extend(["<p>"+esc(line)+"</p>","<p>"+esc(hashes)+"</p>"])
        text.extend([line,hashes])
    for role in ROLES:
        s=machine["sections"][role]
        line="Source: "+s["source_id"]+" | Dimension: "+s["dimension"]+" | Status: "+s["status"].replace("_"," ")
        hashes="Binding SHA-256: "+s["source_binding_sha256"]+" | Request SHA-256: "+_display(s["request_sha256"])+" | Receipt SHA-256: "+_display(s["receipt_sha256"])
        out.extend(["<section><h2>"+esc(s["title"])+"</h2>","<p>"+esc(line)+"</p>","<p>"+esc(hashes)+"</p>"])
        text.extend(["",s["title"],line,hashes])
        for t in s["tables"]:
            out.append("<table><caption>"+esc(t["caption"])+"</caption><thead><tr>")
            out.extend('<th scope="col">'+esc(x)+"</th>" for x in t["headers"])
            out.append("</tr></thead><tbody>")
            text.extend([t["caption"],"\t".join(t["headers"])])
            for row in t["rows"]:
                out.append('<tr><th scope="row">'+esc(row[0])+"</th>")
                out.extend("<td>"+esc(x)+"</td>" for x in row[1:])
                out.append("</tr>");text.append("\t".join(row))
            out.append("</tbody></table>")
        out.append("</section>")
    out.append("</main></body></html>")
    return "".join(out),"\n".join(text)+"\n"

def report(request):
    _keys(request,DIMENSIONS);require(len(canon(request))<=MAX_INPUT_BYTES)
    cm,c=_verify_wrapper(request["contract"],"contract",_CONTRACT.canon,_CONTRACT.audit)
    am,a=_verify_wrapper(request["dossier"],"dossier",_DOSSIER.canon,_DOSSIER.report)
    require(cm["source_id"]!=am["source_id"])
    original=a["machine"]
    require(cm["source_id"] not in {original[k]["source_id"] for k in ("grid","interval","frontier")})
    require(original["schema"]=="pocket.lattice.l19.exception_dossier.v1")
    require(not original["combined_score_available"] and not original["source_truth_verified"])
    require(sha(original)==a["machine_sha256"])
    require(_hash(a["html"].encode("utf-8"))==a["html_sha256"] and _hash(a["text"].encode("utf-8"))==a["text_sha256"])
    require(original["canonical_request_sha256"]==am["request_sha256"])
    contract_section=_contract_section(cm,c)
    machine={"schema":"pocket.lattice.l19.contract_dossier.v1","scope":LIMITATION,
             "canonical_request_sha256":sha(request),"combined_score_available":False,
             "source_truth_verified":False,"source_completeness_verified":False,
             "upstream":{"contract":{**cm,"field_html_sha256":c["violation_table_html_sha256"],
                                      "producer_receipts":c["producer_receipts"]},
                         "dossier":{**am,"machine_sha256":a["machine_sha256"],"html_sha256":a["html_sha256"],"text_sha256":a["text_sha256"]}},
             "sections":{"contract":contract_section,**{k:original[k] for k in ("grid","interval","frontier")}}}
    page,text=_render(machine)
    result={"machine":machine,"machine_sha256":sha(machine),"html":page,"text":text,
            "html_sha256":_hash(page.encode("utf-8")),"text_sha256":_hash(text.encode("utf-8"))}
    require(len(canon(result))+1<=MAX_OUTPUT_BYTES)
    return result

def _pairs(pairs):
    out={}
    for k,v in pairs:require(k not in out);out[k]=v
    return out

def _integer(token):
    require(len(token)<=17 and token!="-0")
    return int(token)
def _forbidden(_):raise Refused("invalid_contract_dossier")

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1);require(len(raw)<=MAX_INPUT_BYTES)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_pairs,parse_int=_integer,parse_float=_forbidden,parse_constant=_forbidden)
        output=canon(report(req))+b"\n"
        require(len(output)<=MAX_OUTPUT_BYTES)
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
        print('{"error":"invalid_contract_dossier"}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output);return 0

if __name__=="__main__":raise SystemExit(main())
