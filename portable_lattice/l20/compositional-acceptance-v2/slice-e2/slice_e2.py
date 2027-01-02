"""Explicit compatible synthetic survey/panel common hypothetical completion support."""
import hashlib,itertools,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
MAX_INPUT=2*1024*1024
MAX_OUTPUT=4*1024*1024
MAX_ROSTER=64
MAX_U=8
PINS=(
    ("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"),
    ("portable_lattice/l10/bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
    ("portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
    ("portable_lattice/l10/joint-feasibility/joint_feasibility.py",10217,"e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05"),
    ("portable_lattice/l10/multi-metric-joint/multi_metric.py",11602,"4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b"),
    ("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
    ("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
    ("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
    ("portable_lattice/l12/cross-horizon-joint/cross_horizon.py",9990,"b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc"),
)
SURVEY="portable_lattice/l10/multi-metric-joint/multi_metric.py"
PANEL="portable_lattice/l12/cross-horizon-joint/cross_horizon.py"
METRICS={
    "eligible_complete":(False,{"complete"}),
    "invited_eligible_complete":(True,{"complete"}),
    "eligible_nonexcluded_recorded_response":(False,{"complete","partial"}),
    "invited_eligible_nonexcluded_recorded_response":(True,{"complete","partial"}),
}
MODE="eligible_recorded_response_as_panel_observed"
class Refused(ValueError):pass
class PinError(ValueError):pass
def need(x):
    if not x:raise Refused("INVALID_COMMON_SUPPORT")
def compat(x):
    if not x:raise Refused("COMPATIBILITY_GATE")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out);out[k]=v
    return out
def number(_):raise Refused("INVALID_COMMON_SUPPORT")
def pinned():
    files=[]
    for rel,size,d in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
        files.append((rel,b))
    return files
def call(root,entry,request,expected):
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(request),capture_output=True,
                     cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=60)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1 and sha(p.stdout)==expected)
    r=json.loads(p.stdout);need(p.stdout==canon(r)+b"\n" and r["request_sha256"]==sha(canon(request)));return r
def actual(q):
    files=pinned()
    with tempfile.TemporaryDirectory(prefix="l20-common-") as tmp:
        root=Path(tmp)
        for rel,b in files:
            path=root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
        s=call(root,SURVEY,q["survey_request"],q["survey_stdout_sha256"])
        p=call(root,PANEL,q["panel_request"],q["panel_stdout_sha256"])
    need(s["schema"]=="pocket.lattice.l10.multi_metric_joint.v1" and p["schema"]=="pocket.lattice.l12.cross_horizon_joint.v1")
    return s,p
def is_recorded(r):return r["invited"] and r["response_status"] in {"complete","partial"}
def mapping(s,p):
    sq=s["coupled_request"];pq=p["coupled_request"];panel=pq["panel"]
    ids=sorted(sq["roster_ids"]);waves=[w["wave_id"] for w in sq["waves"]]
    compat(len(ids)<=MAX_ROSTER and len(waves)==2 and ids==sorted(panel["baseline_roster"]) and panel["later_waves"]==waves==panel["selected_waves"])
    rows=[{r["id"]:r for r in w["records"]} for w in sq["waves"]]
    compat(all(set(w)==set(ids) for w in rows))
    expected={}
    unknown=[set(),set()]
    for j,w in enumerate(rows):
        for i,r in w.items():
            if r["eligibility"]=="unknown":unknown[j].add(i)
            else:
                e=r["eligibility"]=="eligible"
                expected[i,waves[j]]=(e,bool(e and is_recorded(r)))
    given={(r["id"],r["wave"]):(r["eligible"],r["observed"]) for r in panel["records"]}
    compat(expected==given and len(given)==len(panel["records"]) and sum(map(len,unknown))<=MAX_U)
    # Require equality declaration exactly one pair for each explicitly shared
    # survey ID across the two U waves; no inferred or redundant extra group.
    shared=set(sq["shared_unknown_ids"]);compat(shared<=unknown[0] and shared<=unknown[1])
    group_ids=set()
    for g in pq["equality_groups"]:
        cells=g["cells"];compat(len(cells)==2 and cells[0]["id"]==cells[1]["id"] and {c["wave"] for c in cells}==set(waves))
        i=cells[0]["id"];compat(i in shared and i not in group_ids);group_ids.add(i)
    compat(group_ids==shared)
    return ids,waves,rows,unknown,shared
def cmp(x,op,y):return {"<":x<y,"<=":x<=y,"==":x==y,">=":x>=y,">":x>y}[op]
def survey_vector(s,rows,eligible):
    counts=[];flags=[];individual=[]
    for m in s["metrics"]:
        invited_only,statuses=METRICS[m["metric"]]
        vals=[]
        for i,w in enumerate(rows):
            selected=[r for id,r in w.items() if eligible[i,id] and (not invited_only or r["invited"])]
            vals.extend([sum(r["invited"] and r["response_status"] in statuses for r in selected),len(selected)])
        counts.append(vals);n,d,nn,dd=vals
        if not d or not dd:flags.append(None);individual.append([None]*len(m["constraints"]));continue
        x,y=Fraction(n,d),Fraction(nn,dd);a={"before_rate":x,"after_rate":y,"change":y-x}
        tests=[cmp(a[t["target"]],t["op"],Fraction(t["value"])) for t in m["constraints"]]
        flags.append(all(tests));individual.append(tests)
    return counts,flags,individual
def panel_vector(p,ids,waves,states):
    pairs=[];flags=[];values=[]
    for t in p["targets"]:
        h=waves.index(t["wave"]);o=e=0
        for i in ids:
            v=[states[i,w] for w in waves[:h+1]]
            if t["mode"]=="repeat":a,b=v[-1]=="O",v[-1]!="I"
            elif t["mode"]=="by_horizon":a,b="O" in v,any(x!="I" for x in v)
            else:a,b=all(x=="O" for x in v),all(x!="I" for x in v)
            o+=a;e+=b
        pairs.append(list((o,e)))
        val=Fraction(o) if t["measure"]=="observed_count" else Fraction(e) if t["measure"]=="eligible_count" else Fraction(o,e) if e else None
        values.append(None if val is None else str(val))
        flags.append(None if val is None else cmp(val,t["op"],Fraction(t["value"])))
    return pairs,flags,values
def common(sq,pq,s,p):
    ids,waves,rows,unknown,shared=mapping(sq,pq)
    vars=[((0,i),(1,i)) for i in sorted(shared)]
    vars.extend(((j,i),) for j in range(2) for i in sorted(unknown[j]-shared))
    survey_rows={tuple(tuple(x) for x in r["metric_wave_counts"]):r for r in s["joint_vectors"]}
    panel_rows={tuple(tuple(x) for x in r["observed_eligible_pairs"]):r for r in p["joint_vectors"]}
    sc,pc=Counter(),Counter();joint=Counter();descriptors={}
    for bits in itertools.product((False,True),repeat=len(vars)):
        eligible={(j,i):r["eligibility"]=="eligible" for j,w in enumerate(rows) for i,r in w.items()}
        for v,bit in zip(vars,bits):
            for coord in v:eligible[coord]=bit
        states={(i,waves[j]):"O" if eligible[j,i] and is_recorded(r) else "M" if eligible[j,i] else "I" for j,w in enumerate(rows) for i,r in w.items()}
        for i in shared:need((states[i,waves[0]]!="I")== (states[i,waves[1]]!="I"))
        sv,sf,si=survey_vector(sq,rows,eligible);pv,pf,pvalues=panel_vector(pq,ids,waves,states)
        sk=tuple(tuple(x) for x in sv);pk=tuple(tuple(x) for x in pv);key=sk,pk
        sd=all(x is not None for x in sf);pd=all(x is not None for x in pf)
        sat_s=all(sf) if sd else None;sat_p=all(pf) if pd else None
        sr=survey_rows.get(sk);pr=panel_rows.get(pk);need(sr is not None and pr is not None)
        # Independent threshold decisions checked against each actual consumer
        # vector, not only summary/feasible flags.
        need(sr["metric_constraint_results"]==si and sr["metric_conjunction_satisfied"]==sf and sr["conjunction_satisfied"]==sat_s)
        need(pr["constraint_results"]==pf and pr["target_values"]==pvalues and pr["conjunction_satisfied"]==sat_p)
        sc[sk]+=1;pc[pk]+=1;joint[key]+=1
        descriptor=(sf,pf,sat_s,sat_p)
        if key in descriptors:need(descriptors[key]==descriptor)
        descriptors[key]=descriptor
    need(sc==Counter({k:v["assignment_count"] for k,v in survey_rows.items()}))
    need(set(pc)<=set(panel_rows) and all(n<=panel_rows[k]["completion_count"] for k,n in pc.items()))
    count=sum(joint.values());need(count==2**len(vars)==s["assignment_count"] and count<=p["coupled_completion_count"])
    rows_out=[];both=survey_own=panel_own=joint_sat=survey_def=panel_def=0;patterns=Counter()
    for (sk,pk),n in sorted(joint.items()):
        sf,pf,ss,ps=descriptors[sk,pk]
        sd=ss is not None;pd=ps is not None;defined=sd and pd
        both+=n if defined else 0;survey_def+=n if sd else 0;panel_def+=n if pd else 0
        survey_own+=n if ss else 0;panel_own+=n if ps else 0;joint_sat+=n if defined and ss and ps else 0
        patterns[sd,pd,ss is True,ps is True]+=n
        rows_out.append(dict(survey_metric_wave_counts=[list(x) for x in sk],panel_observed_eligible_pairs=[list(x) for x in pk],
                            assignment_count=n,survey_metric_conjunction_satisfied=sf,panel_target_constraint_results=pf,
                            survey_conjunction_satisfied=ss,panel_conjunction_satisfied=ps,
                            common_conjunction_satisfied=bool(ss and ps) if defined else None))
    need(survey_def==s["all_metrics_defined_assignment_count"] and survey_own==s["joint_satisfying_assignment_count"]
         and 0<=joint_sat<=both<=count and sum(patterns.values())==count)
    return dict(common_assignment_count=count,panel_standalone_completions_outside_compatible_subset=p["coupled_completion_count"]-count,
                identical_roster_count=len(ids),shared_unknown_id_count=len(shared),selected_unknown_cell_count=sum(map(len,unknown)),
                survey_defined_common_count=survey_def,panel_defined_common_count=panel_def,both_defined_count=both,undefined_count=count-both,
                survey_satisfying_common_count=survey_own,panel_satisfying_common_count=panel_own,joint_satisfying_count=joint_sat,
                both_defined_nonsatisfying_count=both-joint_sat,classification="feasible" if joint_sat else "infeasible" if both else "undefined_only",
                each_standalone_feasible_but_common_joint_infeasible=bool(s["classification"]==p["classification"]=="feasible" and both and not joint_sat),
                compatible_joint_vectors=rows_out,
                common_status_patterns=[dict(survey_defined=k[0],panel_defined=k[1],survey_satisfying=k[2],panel_satisfying=k[3],assignment_count=n) for k,n in sorted(patterns.items())])
def audit(q):
    need(type(q) is dict and set(q)=={"survey_request","survey_stdout_sha256","panel_request","panel_stdout_sha256","compatibility"} and len(canon(q))<=MAX_INPUT)
    compat(q["compatibility"]=={"mode":MODE})
    for k in ("survey_stdout_sha256","panel_stdout_sha256"):
        need(type(q[k]) is str and re.fullmatch("[0-9a-f]{64}",q[k]) is not None)
    s,p=actual(q);result=common(q["survey_request"],q["panel_request"],s,p)
    result.update(schema="pocket.lattice.l20.survey_panel_common_support.v1",
                  scope="Explicit caller-declared synthetic compatibility mapping and exact hypothetical common binary completion subset, not actual eligibility, retention, causality, probability, population or source completeness.",
                  compatibility_mode=MODE,request_sha256=sha(canon(q)),
                  survey_stdout_sha256=q["survey_stdout_sha256"],panel_stdout_sha256=q["panel_stdout_sha256"],
                  survey_standalone={k:s[k] for k in ("classification","assignment_count","all_metrics_defined_assignment_count","undefined_assignment_count","joint_satisfying_assignment_count")},
                  panel_standalone={k:p[k] for k in ("classification","coupled_completion_count","all_defined_completion_count","undefined_completion_count","joint_satisfying_completion_count")},
                  actual_eligibility_inferred=False,source_completeness_verified=False)
    need(len(canon(result))+1<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=number,parse_float=number,parse_constant=number)
        out=canon(audit(q))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except Refused as e:
        print(canon({"error":str(e)}).decode("ascii"),file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_COMMON_SUPPORT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
