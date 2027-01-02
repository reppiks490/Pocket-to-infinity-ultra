"""Recomputed separate survey and panel sensitivity, bounded static report."""
import hashlib,html,json,os,re,subprocess,sys,tempfile,unicodedata
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=2*1024*1024
MAX_RESULT=4*1024*1024
PINS=(
    ("portable_lattice/l10/joint-feasibility/joint_feasibility.py",10217,"e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05"),
    ("portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
    ("portable_lattice/l10/bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
    ("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"),
    ("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
    ("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
    ("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
)
ROLES={
    "survey":("survey_joint_threshold_assignments","portable_lattice/l10/joint-feasibility/joint_feasibility.py",1048576),
    "panel":("panel_retention_completion_support","portable_lattice/l12/coupled-retention/coupled_retention.py",4*1048576),
}
MODES=("repeat","by_horizon","continuous")
class Refused(ValueError):pass
class PinMismatch(ValueError):pass
def need(c):
    if not c:raise Refused("INVALID_SENSITIVITY_DOSSIER")
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canonical(x))
def unique(pairs):
    result={}
    for k,v in pairs:
        need(k not in result);result[k]=v
    return result
def number(_):raise Refused("INVALID_SENSITIVITY_DOSSIER")
def label(x):
    need(type(x) is str and bool(x.strip()) and len(x.encode("utf-8","strict"))<=128
         and not any(unicodedata.category(c) in {"Cc","Cf","Cs","Zl","Zp"} for c in x))
    return x
def valid_hash(x):return type(x) is str and re.fullmatch("[0-9a-f]{64}",x) is not None
def binding(role,section):
    need(type(section) is dict and set(section)=={"source_id","dimension","request","source_binding_sha256","request_sha256","receipt_sha256"})
    label(section["source_id"]);need(section["dimension"]==ROLES[role][0] and type(section["request"]) is dict)
    need(all(valid_hash(section[k]) for k in ("source_binding_sha256","request_sha256","receipt_sha256")))
    need(section["source_binding_sha256"]==digest({k:section[k] for k in ("source_id","dimension","request")}))
    need(section["request_sha256"]==digest(section["request"]))
def checked_sources():
    out=[]
    for f,n,d in PINS:
        try:
            with (ROOT/f).open("rb") as stream:b=stream.read(n+1)
        except OSError:raise PinMismatch("DEPENDENCY_MISMATCH") from None
        if len(b)!=n or sha(b)!=d:raise PinMismatch("DEPENDENCY_MISMATCH")
        out.append((f,b))
    return out
def receipts(q):
    source=checked_sources()  # verify all seven before either producer activates
    out={}
    with tempfile.TemporaryDirectory(prefix="l19-sensitivity-") as tmp:
        for f,b in source:
            path=Path(tmp)/f;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
        for role,(_,entry,cap) in ROLES.items():
            p=subprocess.run([sys.executable,"-I","-B",str(Path(tmp)/entry)],input=canonical(q[role]["request"]),
                             capture_output=True,cwd=tmp,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
            need(p.returncode==0 and not p.stderr and len(p.stdout)<=cap+1)
            need(sha(p.stdout)==q[role]["receipt_sha256"])
            out[role]=json.loads(p.stdout)
    return out
def table(caption,headers,rows):
    return dict(caption=caption,headers=headers,rows=[[str(x) for x in row] for row in rows])
def survey_summary(r):
    need(r["schema"]=="pocket.lattice.l10.joint_feasibility.v1" and r["conditional_on_both_positive_denominators"] is True)
    names=("assignment_count","both_defined_assignment_count","undefined_assignment_count","before_undefined_assignment_count","after_undefined_assignment_count","both_undefined_assignment_count","satisfying_assignment_count","defined_nonsatisfying_assignment_count")
    s={k:r[k] for k in names}
    total,defined,undef=s["assignment_count"],s["both_defined_assignment_count"],s["undefined_assignment_count"]
    joint=s["satisfying_assignment_count"]
    need(all(type(v) is int and v>=0 for v in s.values()) and total==defined+undef and defined==joint+s["defined_nonsatisfying_assignment_count"])
    need(undef==s["before_undefined_assignment_count"]+s["after_undefined_assignment_count"]-s["both_undefined_assignment_count"])
    constraints=[{k:c[k] for k in ("target","op","value","satisfying_assignment_count")} for c in r["constraint_results"]]
    need(all(joint<=c["satisfying_assignment_count"]<=defined for c in constraints))
    classification="feasible" if joint else "infeasible" if defined else "undefined_only"
    marginal=bool(defined and not joint and all(c["satisfying_assignment_count"] for c in constraints))
    need(classification==r["classification"] and marginal==r["each_constraint_individually_attainable_jointly_impossible"] and r["reviewed_a_defined_counts_and_delta_extrema_match"] is True)
    s.update(metric=r["metric"],classification=classification,each_constraint_individually_attainable_jointly_impossible=marginal,constraint_results=constraints)
    tables=[table("Survey hypothetical assignment accounting",["Measure","Exact count or status"],
                  [["Metric",s["metric"]],["Classification",classification],["Total assignments",total],["Both denominators defined",defined],["Either denominator undefined",undef],
                   ["Before denominator undefined",s["before_undefined_assignment_count"]],["After denominator undefined",s["after_undefined_assignment_count"]],["Both denominators undefined",s["both_undefined_assignment_count"]],
                   ["Joint satisfying",joint],["Defined nonsatisfying",s["defined_nonsatisfying_assignment_count"]],["Each constraint individually attainable but jointly impossible","Yes" if marginal else "No"],
                   ["Rate scope","Both denominators positive; undefined assignments are not failed thresholds" if defined else "Unavailable: no both-defined assignment"]]),
            table("Individual constraints are not their conjunction",["Target","Operator","Exact threshold","Satisfying defined assignments"],
                  [[c["target"],c["op"],str(Fraction(c["value"]["numerator"],c["value"]["denominator"])),c["satisfying_assignment_count"]] for c in constraints])]
    return s,tables
def bounds_display(x):return "Unavailable" if x is None else " to ".join(map(str,x))
def pairs_display(x):return ", ".join("("+str(a)+", "+str(b)+")" for a,b in x) if x else "None"
def support(pair_set,roster):
    need(pair_set and all(type(a) is int and type(b) is int and 0<=a<=b<=roster for a,b in pair_set))
    counts=[a for a,b in pair_set];eligible=[b for a,b in pair_set];ratios=[Fraction(a,b) for a,b in pair_set if b]
    return dict(roster_count_bounds=[min(counts),max(counts)],eligible_count_bounds=[min(eligible),max(eligible)],
        roster_fraction_bounds=[str(Fraction(min(counts),roster)),str(Fraction(max(counts),roster))] if roster else None,
        eligible_ratio_bounds=[str(min(ratios)),str(max(ratios))] if ratios else None,
        undefined_eligible_ratio_possible=any(b==0 for a,b in pair_set),joint_support_pairs=[list(x) for x in sorted(pair_set)])
def panel_summary(r):
    need(r["schema"]=="pocket.lattice.l12.coupled_retention.v1")
    total,kept,excluded=(r[k] for k in ("independent_completion_count","coupled_completion_count","excluded_completion_count"))
    roster=len(r["baseline_roster"]);need(total==3**r["unknown_cell_count"] and total==kept+excluded and 1<=kept<=total)
    s=dict(baseline_roster_count=roster,unknown_cell_count=r["unknown_cell_count"],independent_completion_count=total,coupled_completion_count=kept,excluded_completion_count=excluded,horizons=[])
    tables=[table("Panel hypothetical completion accounting",["Measure","Exact count"],[["Explicit baseline roster",roster],["Unreported selected cells",r["unknown_cell_count"]],["Independent completions",total],["Equality-coupled completions",kept],["Excluded completions",excluded]])]
    for horizon in r["horizons"]:
        wave=label(horizon["wave"]);out={"wave":wave,"metrics":{}}
        for mode in MODES:
            m=horizon["metrics"][mode]
            I={tuple(x) for x in m["independent"]["joint_support_pairs"]}
            C={tuple(x) for x in m["coupled"]["joint_support_pairs"]};need(C<=I)
            a,b=support(I,roster),support(C,roster)
            need(all(m["independent"][k]==a[k] and m["coupled"][k]==b[k] for k in a))
            diff=[list(x) for x in sorted(I-C)];need(diff==m["excluded_joint_support_pairs"])
            out["metrics"][mode]={"independent":a,"coupled":b,"excluded_joint_support_pairs":diff}
            rows=[[title,bounds_display(a[key]),bounds_display(b[key])] for title,key in [
                ("Observed count bounds","roster_count_bounds"),("Fixed roster fraction bounds","roster_fraction_bounds"),("Eligible count bounds","eligible_count_bounds"),("Eligible-conditioned ratio bounds","eligible_ratio_bounds")]]
            rows+=[["Undefined eligible ratio possible","Yes" if a["undefined_eligible_ratio_possible"] else "No","Yes" if b["undefined_eligible_ratio_possible"] else "No"],
                   ["Joint (observed, eligible) support",pairs_display(a["joint_support_pairs"]),pairs_display(b["joint_support_pairs"])],
                   ["Joint pairs excluded by equality","Not applicable",pairs_display(diff)]]
            tables.append(table(wave+" / "+mode,["Measure","Independent model","Explicit equality model"],rows))
        s["horizons"].append(out)
    return s,tables
def rendered(machine):
    esc=lambda x:html.escape(x,quote=True)
    markup=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Sensitivity dossier</title><style>body{font-family:system-ui,sans-serif;margin:2rem;background:#fff;color:#14213d}table{border-collapse:collapse;width:100%;margin-bottom:1.5rem}th,td{border:1px solid #52637a;padding:.5rem;text-align:left;overflow-wrap:anywhere}caption{font-weight:bold;text-align:left;padding:.5rem}thead{background:#e9f0f7}.table-wrap{overflow-x:auto}.digest{overflow-wrap:anywhere}</style></head><body><main><h1>Sensitivity dossier</h1><p>'+esc(machine["scope"])+'</p>']
    txt=["Sensitivity dossier",machine["scope"]]
    for section in machine["sections"]:
        heading=section["role"].title()+" — "+section["source_id"];markup.append("<section><h2>"+esc(heading)+"</h2>");txt.append(heading)
        for key in ("dimension","source_binding_sha256","request_sha256","receipt_sha256"):
            line=key+": "+section[key];markup.append('<p class="digest">'+esc(line)+'</p>');txt.append(line)
        markup.append("<p>"+esc(section["interpretation"])+"</p>");txt.append(section["interpretation"])
        for t in section["tables"]:
            markup.append('<div class="table-wrap"><table><caption>'+esc(t["caption"])+"</caption><thead><tr>"+''.join('<th scope="col">'+esc(h)+'</th>' for h in t["headers"])+"</tr></thead><tbody>")
            txt.extend([t["caption"],"\t".join(t["headers"])])
            for row in t["rows"]:
                markup.append('<tr><th scope="row">'+esc(row[0])+'</th>'+''.join('<td>'+esc(d)+'</td>' for d in row[1:])+"</tr>")
                txt.append("\t".join(row))
            markup.append("</tbody></table></div>")
        markup.append("</section>")
    return "".join(markup)+"</main></body></html>\n","\n".join(txt)+"\n"
def audit(q):
    need(type(q) is dict and set(q)==set(ROLES) and len(canonical(q))<=MAX_INPUT)
    for role in ROLES:binding(role,q[role])
    need(q["survey"]["source_id"]!=q["panel"]["source_id"])
    actual=receipts(q)
    machine={"schema":"pocket.lattice.l19.sensitivity_dossier.v1","scope":"Two separate supplied-input hypothetical sensitivity models. No combined score, common population, actual eligibility or retention inference, probability, or source-completeness claim.","sections":[]}
    for role,fn,meaning in [("survey",survey_summary,"Counts are hypothetical eligibility assignments; each constraint is restricted to both-defined rates, not a population estimate."),
                            ("panel",panel_summary,"Independent and explicitly equality-coupled selected-cell completions; count/fraction/ratio bounds are hypothetical, not actual retention.")]:
        summary,tables=fn(actual[role]);s=q[role]
        machine["sections"].append(dict(role=role,interpretation=meaning,summary=summary,tables=tables,**{k:s[k] for k in ("source_id","dimension","source_binding_sha256","request_sha256","receipt_sha256")}))
    h,t=rendered(machine);result=dict(machine=machine,html=h,text=t,sha256={"machine":digest(machine),"html":sha(h.encode("utf-8")),"text":sha(t.encode("utf-8"))})
    need(len(canonical(result))+1<=MAX_RESULT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=number,parse_float=number,parse_constant=number)
        out=canonical(audit(q))+b"\n"
    except PinMismatch:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_SENSITIVITY_DOSSIER"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
