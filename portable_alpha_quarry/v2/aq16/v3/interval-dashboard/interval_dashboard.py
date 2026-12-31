"""AQ16 V3-B fixed retrospective holdout and scientific interval static dashboard."""
import sys,json,re,hashlib,math
from fractions import Fraction as F
from html import escape
import dashboard_pinned as base
MAX=2*1024*1024
class Refusal(ValueError):pass
def need(ok,msg):
    if not ok:raise Refusal(msg)
def keys(v,k):need(type(v) is dict and set(v)==set(k.split()),"schema")
def frac(v,slash=False,lo=None,hi=None):return base.frac(v,slash,lo,hi)
def integer(v,lo,hi):return base.integer(v,lo,hi)
def label(v,n=100):return base.label(v,n)
def sha(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def digest(v):need(type(v) is str and re.fullmatch("[0-9a-f]{64}",v) is not None,"digest");return v
def pair(o):
    keys(o,"low high")
    p=tuple(F(2) if o[k] is None else frac(o[k],lo=0,hi=1) for k in ("low","high"));need(p[0]<=p[1],"policy_order");return p
MET="abstain_event0 abstain_event1 count coverage covered covered_error fn fp mean_loss tn total_loss tp"
def metrics(m,w):
    keys(m,MET);n=integer(m["count"],1,10000)
    tn,fp,fn,tp,a,b=[integer(m[k],0,n) for k in ("tn","fp","fn","tp","abstain_event0","abstain_event1")]
    cov=integer(m["covered"],0,n);need(cov==tn+fp+fn+tp and n==cov+a+b,"cohort_count")
    c=frac(m["coverage"],lo=0,hi=1);need(c==F(cov,n),"coverage")
    err=None if m["covered_error"] is None else frac(m["covered_error"],lo=0,hi=1)
    need(err==(F(fp+fn,cov) if cov else None),"covered_error")
    loss=frac(m["total_loss"],lo=0,hi=10**13);mean=frac(m["mean_loss"],lo=0,hi=10**9)
    need(loss==fp*w["false_positive"]+fn*w["false_negative"]+(a+b)*w["abstain"] and mean==loss/n,"loss_identity")
    return c,err,mean,loss,n,tp+fn+b
def heldout(r):
    keys(r,"holdout_meets_selection_coverage holdout_metrics holdout_minus_selection holdout_policy_evaluations holdout_sha256 limitations policy_lock policy_lock_sha256 schema scope selected_policy_index selection_candidates selection_metrics selection_sha256 selection_tied_minimum_indices unique_disjoint_ids")
    need(r["schema"]=="aq07-heldout-policy-result-v1" and r["scope"]=="synthetic_two_explicit_retrospective_cohorts_only" and r["unique_disjoint_ids"] is True and integer(r["holdout_policy_evaluations"],1,1)==1,"heldout_contract")
    need(r["limitations"]=="ID disjointness is syntactic, not proof of statistical independence, chronology, prospective precommitment, representativeness or future outcomes. No holdout reoptimization, training or inference.","heldout_scope")
    s=digest(r["selection_sha256"]);digest(r["holdout_sha256"])
    lock=r["policy_lock"]
    keys(lock,"candidate_set_sha256 high loss low rule selection_min_coverage selection_rule selection_sha256")
    need(digest(r["policy_lock_sha256"])==sha(lock) and lock["selection_sha256"]==s,"lock_hash")
    need(lock["rule"]=="p<low:0; p>=high:1; otherwise abstain; null is above the entire [0,1] domain" and lock["selection_rule"]=="min_selection_total_loss_subject_to_min_coverage_then_lex_numeric_cuts_null_last","policy_rule")
    keys(lock["loss"],"abstain false_negative false_positive");w={k:frac(v,lo=0,hi=10**9) for k,v in lock["loss"].items()};mincov=frac(lock["selection_min_coverage"],lo=0,hi=1)
    cand=r["selection_candidates"];need(type(cand) is list and 1<=len(cand)<=128,"candidate_count")
    ps=[];ms=[];best=None;ties=[]
    for i,v in enumerate(cand):
        keys(v,"coverage_feasible metrics policy");ps.append(pair(v["policy"]));m=metrics(v["metrics"],w);ms.append(m)
        need(v["coverage_feasible"] is (m[0]>=mincov),"candidate_feasible")
        if m[0]>=mincov:
            if best is None or m[3]<best:best=m[3];ties=[i]
            elif m[3]==best:ties.append(i)
    need(ps==sorted(set(ps)) and digest(lock["candidate_set_sha256"])==sha([x["policy"] for x in cand]),"candidate_order_or_hash")
    need(len({(m[4],m[5]) for m in ms})==1 and len(ties)>0,"selection_context")
    idx=integer(r["selected_policy_index"],0,len(cand)-1);need(type(r["selection_tied_minimum_indices"]) is list and all(type(x) is int for x in r["selection_tied_minimum_indices"]) and r["selection_tied_minimum_indices"]==ties and idx==ties[0],"selection_tie")
    need(cand[idx]["policy"]=={"low":lock["low"],"high":lock["high"]} and r["selection_metrics"]==cand[idx]["metrics"],"selection_lock")
    a=ms[idx];b=metrics(r["holdout_metrics"],w);need(r["holdout_meets_selection_coverage"] is (b[0]>=mincov),"holdout_coverage")
    d=r["holdout_minus_selection"];keys(d,"coverage covered_error mean_loss")
    for k,i in (("coverage",0),("covered_error",1),("mean_loss",2)):
        need(d[k]==(str(b[i]-a[i]) if a[i] is not None and b[i] is not None else None),"cohort_delta")
    return a,b
def rng(v):
    keys(v,"minimum maximum");a,b=[frac(v[k],True) for k in ("minimum","maximum")];need(a<=b,"range_order");return a,b
def square_root(f):
    n=math.isqrt(f.numerator);d=math.isqrt(f.denominator);need(n*n==f.numerator and d*d==f.denominator,"non_square_uncertainty");return F(n,d)
def bounds(r):
    keys(r,"checks correlation_defined covariance_range_exact difference_exact endpoint_receipts endpoints k_exact possible_relations rho_interval_exact robust_relation schema scope slack_range_exact threshold_crossing_rho_exact threshold_equality_everywhere unit variance_range_exact zero_variance_everywhere zero_variance_possible")
    need(r["schema"]=="aq08.correlation-bounds-contrast.v1","bounds_schema")
    need(r["scope"]=="Declared closed correlation interval only, fixed exact coherent-SI contrast. Affine endpoint certificate covers feasible mathematical interior without sampling; pinned AQ08 endpoint decimal bridge limits enforced, not an assertion that every interior rational is accepted by its prior decimal parser. Deterministic k threshold only; no estimated correlation, confidence, coverage or decision recommendation.","bounds_scope")
    u=r["unit"];d=frac(r["difference_exact"],True);k=frac(r["k_exact"],True,lo=0);defined=r["correlation_defined"];need(type(defined) is bool,"correlation_flag")
    ri=r["rho_interval_exact"]
    if defined:
        keys(ri,"lower upper");rr=[frac(ri[x],True,lo=-1,hi=1) for x in ("lower","upper")];need(rr[0]<=rr[1],"rho_order")
    else:
        need(ri is None,"undefined_correlation");rr=[F(0),F(0)]
    er=r["endpoint_receipts"];e=r["endpoints"];need(type(er) is list and len(er)==2 and type(e) is list and len(e)==2,"endpoints")
    for x in er:base.contrast(x)
    context=lambda x:[x[k] for k in ("unit","measurement_names","left_value_exact","right_value_exact","difference_exact","k_exact","diagonal_contributions")]
    need(context(er[0])==context(er[1]) and er[0]["unit"]==u and frac(er[0]["difference_exact"],True)==d and frac(er[0]["k_exact"],True)==k,"endpoint_context")
    da,db=[frac(x["variance_exact"],True,lo=0) for x in er[0]["diagonal_contributions"]];prod=square_root(da*db)
    need(defined is (prod!=0),"correlation_defined")
    vv=[da+db-2*prod*x for x in rr];ss=[d*d-k*k*x for x in vv];cv=[prod*x for x in rr]
    for i,w in enumerate(e):
        keys(w,"bound covariance_exact covariance_rank receipt_sha256 relation rho_exact slack_exact variance_exact")
        need(w["bound"]==("lower" if i==0 else "upper") and digest(w["receipt_sha256"])==sha(er[i]),"endpoint_hash")
        need((frac(w["rho_exact"],True)==rr[i] if defined else w["rho_exact"] is None),"endpoint_rho")
        need(frac(w["variance_exact"],True)==vv[i]==frac(er[i]["variance_exact"],True) and frac(w["covariance_exact"],True)==cv[i]==frac(er[i]["covariance_receipt"]["covariance_exact"][0][1],True),"endpoint_range_identity")
        need(frac(w["slack_exact"],True)==ss[i] and w["relation"]==er[i]["margin_vs_threshold"]==("above" if ss[i]>0 else "below" if ss[i]<0 else "equal") and integer(w["covariance_rank"],0,2)==er[i]["covariance_rank"],"endpoint_slack")
    need(rng(r["variance_range_exact"])==(vv[1],vv[0]) and rng(r["covariance_range_exact"])==tuple(cv) and rng(r["slack_range_exact"])==tuple(ss),"range_identity")
    possible=[]
    if ss[0]<0:possible.append("below")
    if ss[0]<=0<=ss[1]:possible.append("equal")
    if ss[1]>0:possible.append("above")
    need(r["possible_relations"]==possible and r["robust_relation"]==(possible[0] if len(possible)==1 else "mixed"),"possible_relations")
    slope=2*k*k*prod;cross=rr[0]-ss[0]/slope if slope and ss[0]<=0<=ss[1] else None
    need((r["threshold_crossing_rho_exact"] is None if cross is None else frac(r["threshold_crossing_rho_exact"],True)==cross and rr[0]<=cross<=rr[1]),"crossing")
    need(r["threshold_equality_everywhere"] is (ss[0]==ss[1]==0) and r["zero_variance_possible"] is (vv[1]==0) and r["zero_variance_everywhere"] is (vv[0]==0),"zero_or_equal_flags")
    ck=r["checks"];keys(ck,"endpoint_covariance_exact endpoint_receipts_checks_true endpoint_relation_exact endpoint_variance_exact");need(all(v is True for v in ck.values()),"checks")
    return vv[1],vv[0],k*k*vv[1],k*k*vv[0],d*d
def round3(x):return base.rounded(x)
def heldout_svg(a,b):
    hi=max(a[2],b[2]) or F(1)
    s=base.opening("hold","Selection and unchanged holdout","Coverage and mean weighted loss use independent scales; exact values in table.",520,275)
    s+='<text x="170" y="20">Coverage (unitless; 0–1)</text><path d="M170 26 V115 H470" fill="none" stroke="black"/><text x="170" y="135">0</text><text x="462" y="135">1</text><text x="170" y="157">Mean weighted loss (loss units per observation)</text><path d="M170 164 V250 H470" fill="none" stroke="black"/><text x="170" y="269">0</text><text x="436" y="269">max*</text>'
    for i,(name,m) in enumerate(zip(("Selection","Holdout"),(a,b))):
        for j,(kind,v,scale,y) in enumerate((("coverage",m[0],F(1),40+32*i),("mean-loss",m[2],hi,178+32*i))):
            s+=f'<text x="8" y="{y+16}">{name}</text><rect data-kind="{kind}" data-index="{i}" x="170" y="{y}" width="{round3(300*v/scale)}" height="21" fill="{["#333","white"][i]}" stroke="black"><title>{name}: {escape(str(v))}</title></rect>'
    return s+"</svg>",str(hi)
def interval_svg(r,v):
    a,b,ta,tb,m=v;hi=max(b,tb,m) or F(1);u=r["unit"]+"²";x=lambda n:round3(170+300*n/hi)
    s=base.opening("bounds","Variance and squared threshold intervals",f"Common {u} axis, deterministic margin marker; no confidence interval.",520,177)
    s+=f'<text x="170" y="20">Squared measurement unit ({escape(u)})</text><path d="M170 30 V145 H470" fill="none" stroke="black"/><text x="170" y="165">0</text><text x="436" y="165">max*</text>'
    for i,(name,l,h) in enumerate((("Variance",a,b),("Threshold squared",ta,tb))):
        y=56+i*56;s+=f'<text x="8" y="{y+5}">{name}</text><line data-kind="interval" data-index="{i}" x1="{x(l)}" x2="{x(h)}" y1="{y}" y2="{y}" stroke="black" stroke-width="4"><title>{escape(str(l))} to {escape(str(h))} {escape(u)}</title></line>'
        for z in (l,h):s+=f'<circle cx="{x(z)}" cy="{y}" r="4" stroke="black" fill="white"/>'
    s+=f'<line data-kind="margin" x1="{x(m)}" x2="{x(m)}" y1="94" y2="126" stroke="black" stroke-dasharray="3 2" stroke-width="2"><title>Fixed margin squared {escape(str(m))} {escape(u)}</title></line>'
    return s+"</svg>",str(hi)
def show(v):return v if v is not None else "Undefined"
def dashboard(q):
    keys(q,"schema title heldout bounds");need(q["schema"]=="aq16-interval-dashboard-v1","request_schema")
    name=label(q["title"]);html=[];txt=[name,"Distinct empirical and deterministic squared scales. No confidence, ranking or future recommendation."];svg={}
    for kind in ("heldout","bounds"):
        p=q[kind];need(type(p) is dict and p.get("status") in ("available","missing","refused"),"status")
        status=p["status"];lbl=label(p.get("label"));html.append("<section><h2>"+escape(lbl)+"</h2>");txt.append(lbl)
        if status!="available":
            keys(p,"status label reason");reason=label(p["reason"],200)
            html.append(f'<p class="status {status}">{status.capitalize()}: {escape(reason)}</p></section>');txt.append(status.capitalize()+": "+reason);svg[kind+"_svg"]=None;continue
        keys(p,"status label receipt");r=p["receipt"];html.append('<p>Available — fixed receipt arithmetic checked.</p>');txt.append("Available")
        if kind=="heldout":
            a,b=heldout(r);s,hi=heldout_svg(a,b);svg[kind+"_svg"]=s
            l=r["policy_lock"];desc=f"One unchanged locked policy, low {show(l['low']) if l['low'] is not None else 'Above [0,1]'}, high {show(l['high']) if l['high'] is not None else 'Above [0,1]'}, lock SHA-256 {r['policy_lock_sha256']}; selection minimum coverage {l['selection_min_coverage']}; weights FP {l['loss']['false_positive']}, FN {l['loss']['false_negative']}, abstain {l['loss']['abstain']}. Selection and holdout are explicitly labeled retrospective cohorts; ID disjointness is not statistical independence. Separate scales; *mean-loss maximum {hi}."
            A,B=r["selection_metrics"],r["holdout_metrics"];D=r["holdout_minus_selection"]
            rows=[("heldout-"+i,[n,show(A[k]),show(B[k]),show(D[k]),u]) for i,n,k,u in (("coverage","Coverage","coverage","unitless"),("error","Covered error","covered_error","unitless"),("mean-loss","Mean weighted loss","mean_loss","loss units per observation"))]
            rows.extend(("heldout-"+k,[k,str(A[k]),str(B[k]),"Not compared as a rate","count"]) for k in ("count","tn","fp","fn","tp","abstain_event0","abstain_event1","covered"))
            headers=["Measure","Selection","Holdout","Holdout minus selection","Unit"];html.append("<p>"+escape(desc)+"</p>"+s+base.table("Exact retrospective cohort measures",headers,rows));txt.extend([desc," | ".join(headers)]+[" | ".join(c) for _,c in rows])
        else:
            v=bounds(r);s,hi=interval_svg(r,v);svg[kind+"_svg"]=s;u=r["unit"]+"²";a,b,ta,tb,m=v
            desc=f"Possible exact relations: {', '.join(r['possible_relations'])}; robust relation {r['robust_relation']}. Declared deterministic correlation interval, not an estimated confidence interval. *Squared-axis maximum {hi} {u}; dashed marker is fixed squared margin."
            fmt=lambda x:f"{x.numerator}/{x.denominator}"
            rows=[("bounds-variance",["Variance",r["variance_range_exact"]["minimum"],r["variance_range_exact"]["maximum"],u]),("bounds-threshold",["Threshold squared",fmt(ta),fmt(tb),u]),("bounds-slack",["Squared margin minus threshold",r["slack_range_exact"]["minimum"],r["slack_range_exact"]["maximum"],u])]
            other=[("bounds-margin",["Fixed margin squared",fmt(m),u]),("bounds-crossing",["Threshold crossing rho",r["threshold_crossing_rho_exact"] if r["threshold_crossing_rho_exact"] is not None else ("Equality everywhere" if r["threshold_equality_everywhere"] else "No isolated crossing"),"unitless"]),
                ("bounds-rho",["Declared rho range",f"{r['rho_interval_exact']['lower']} to {r['rho_interval_exact']['upper']}" if r["correlation_defined"] else "Undefined (zero uncertainty)","unitless"]),("bounds-relations",["Possible relations",", ".join(r["possible_relations"]),"category"])]
            html.append("<p>"+escape(desc)+"</p>"+s+base.table("Exact interval values",["Quantity","Minimum","Maximum","Unit"],rows)+base.table("Exact crossing and relation values",["Quantity","Value","Unit"],other));txt.extend([desc]+[" | ".join(c) for _,c in rows]+[" | ".join(c) for _,c in other])
        html.append("</section>")
    css="html{font:18px/1.5 system-ui,sans-serif;color:#111;background:white}body{margin:1rem;max-width:85rem}section{border:1px solid #555;padding:1rem;margin:1rem 0;overflow-x:auto}table{border-collapse:collapse;width:100%;margin:1rem 0}td,th{padding:.35rem;border:1px solid #777;text-align:left}caption{text-align:left;font-weight:bold}svg{max-width:100%;height:auto}.status{font-weight:bold}.missing{border:2px dashed #555;padding:.5rem}.refused{border:3px double #111;padding:.5rem}@media print{html{font:11pt/1.3 serif}section{border:0;overflow:visible}thead{display:table-header-group}tr,svg{break-inside:avoid}}"
    h='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+escape(name)+'</title><style>'+css+'</style></head><body><main><h1>'+escape(name)+'</h1><p>Distinct empirical and deterministic squared scales. No confidence, ranking or future recommendation.</p>'+''.join(html)+'</main></body></html>'
    return {"schema":"aq16-interval-dashboard-result-v1","html":h,"text":"\n".join(txt)+"\n",**svg}
def main():
    def emit(o,rc):print(json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False));return rc
    b=sys.stdin.buffer.read(MAX+1)
    if len(b)>MAX:return emit({"error":"input_limit"},2)
    try:
        q=json.loads(b.decode("utf8"),object_pairs_hook=base.unique,parse_constant=lambda _: (_ for _ in ()).throw(Refusal("nonfinite")))
        return emit(dashboard(q),0)
    except (Refusal,base.Refusal) as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,UnicodeError,RecursionError):return emit({"error":"invalid_receipt"},2)
if __name__=="__main__":sys.exit(main())
