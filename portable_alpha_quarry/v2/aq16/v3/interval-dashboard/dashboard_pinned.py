"""Fixed portable static AQ07 selective/AQ08 contrast dashboard; no active content."""
import sys,json,re
from fractions import Fraction as F
from decimal import Decimal,InvalidOperation
from html import escape
MAX=2*1024*1024
class Refusal(ValueError):pass
def need(ok,msg):
    if not ok:raise Refusal(msg)
def keys(v,k):need(type(v) is dict and set(v)==set(k.split()),"schema")
def integer(v,lo,hi):need(type(v) is int and lo<=v<=hi,"integer");return v
def frac(v,slash=False,lo=None,hi=None):
    need(type(v) is str and len(v)<=256 and re.fullmatch(r"-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?",v),"fraction")
    f=F(v);want=f"{f.numerator}/{f.denominator}" if slash else str(f)
    need(want==v and (lo is None or f>=lo) and (hi is None or f<=hi),"fraction_range_or_canonical")
    return f
def label(v,n=100):
    need(type(v) is str and 1<=len(v)<=n and all(c.isprintable() and not 0xD800<=ord(c)<=0xDFFF and ord(c) not in (0xFFFE,0xFFFF) for c in v),"label")
    return v
def unique(items):
    d={}
    for k,v in items:need(k not in d,"duplicate_json_key");d[k]=v
    return d
POL="abstain_event0 abstain_event1 coverage covered covered_error fn fp mean_loss negative_cut positive_cut tn total_loss tp"
def selective(r):
    keys(r,"count cut_rule cuts event_count frontier_policy_indices loss policies policy_count raw_brier schema scope")
    need(r["schema"]=="aq07-selective-result-v1" and r["scope"]=="synthetic_retrospective_empirical_sample_only" and
        r["cut_rule"]=="p<cuts[negative_cut]:0; p>=cuts[positive_cut]:1; otherwise abstain; null is above all observed probabilities","decision_contract")
    n=integer(r["count"],1,10000);event=integer(r["event_count"],0,n);frac(r["raw_brier"],lo=0,hi=1)
    cuts=r["cuts"];need(type(cuts) is list and 2<=len(cuts)<=65 and cuts[-1] is None,"cuts")
    c=[frac(x,lo=0,hi=1) for x in cuts[:-1]];need(c==sorted(set(c)) and len(c)<=n,"cuts")
    keys(r["loss"],"abstain false_negative false_positive")
    abw,fnw,fpw=[frac(r["loss"][k],lo=0,hi=10**9) for k in ("abstain","false_negative","false_positive")]
    m=len(cuts);p=r["policies"];need(type(p) is list and len(p)==m*(m+1)//2 and integer(r["policy_count"],1,2145)==len(p),"policy_count")
    best={};losses=[];z=0
    for i in range(m):
        for j in range(i,m):
            q=p[z];z+=1;keys(q,POL)
            need(integer(q["negative_cut"],0,m-1)==i and integer(q["positive_cut"],0,m-1)==j,"policy_order")
            tn,fp,fn,tp,a,b=[integer(q[k],0,n) for k in ("tn","fp","fn","tp","abstain_event0","abstain_event1")]
            cov=integer(q["covered"],0,n)
            need(cov==tn+fp+fn+tp and cov+a+b==n and fn+tp+b==event and tn+fp+a==n-event,"count_identity")
            need(frac(q["coverage"],lo=0,hi=1)==F(cov,n),"coverage_identity")
            need(q["covered_error"] is None if not cov else frac(q["covered_error"],lo=0,hi=1)==F(fp+fn,cov),"covered_error_identity")
            total=frac(q["total_loss"],lo=0,hi=10**13)
            need(total==fp*fpw+fn*fnw+(a+b)*abw and frac(q["mean_loss"],lo=0,hi=10**9)==total/n,"loss_identity")
            losses.append(total)
            if cov not in best or total<best[cov]:best[cov]=total
    lowest=None;nds={}
    for x in sorted(best,reverse=True):
        if lowest is None or best[x]<lowest:lowest=best[x];nds[x]=lowest
    expect=[i for i,q in enumerate(p) if q["covered"] in nds and losses[i]==nds[q["covered"]]]
    f=r["frontier_policy_indices"];need(type(f) is list and all(type(i) is int for i in f) and f==expect,"frontier_identity")
    return p,expect,losses
UNITS=("m","kg","s","A","K","mol","cd")
def contrast(r):
    keys(r,"checks covariance_rank covariance_receipt diagonal_contributions difference_exact difference_order difference_sign k_exact left_value_exact margin_squared_exact margin_vs_threshold matrix_receipt measurement_names output_dimension pair_contributions right_value_exact schema scope standard_uncertainty_decimal_34sig threshold_squared_exact unit variance_dimension variance_exact zero_variance")
    need(r["schema"]=="aq08.two-measurement-contrast.v1" and r["difference_order"]=="left_minus_right","contrast_schema")
    need(r["scope"]=="Exact descriptive linear contrast, explicit coherent SI measurements and caller-declared uncertainty/correlation; deterministic k threshold only, no probability, confidence level, coverage, calibration, source truth, or decision recommendation.","contrast_scope")
    u=r["unit"];need(u in UNITS+("1",),"unit")
    d=[int(u==x) for x in UNITS];vd=[2*x for x in d]
    need(r["output_dimension"]==d and r["variance_dimension"]==vd and all(type(x) is int for x in r["output_dimension"]+r["variance_dimension"]),"dimension")
    names=r["measurement_names"];need(type(names) is list and len(names)==2,"names");names=[label(x) for x in names];need(names[0]!=names[1],"names")
    a,b,delta,k,var,ma,th=[frac(r[x],True) for x in ("left_value_exact","right_value_exact","difference_exact","k_exact","variance_exact","margin_squared_exact","threshold_squared_exact")]
    need(delta==a-b and k>=0 and var>=0 and ma==delta*delta and th==k*k*var,"contrast_identity")
    need(r["difference_sign"]==("positive" if delta>0 else "negative" if delta<0 else "zero") and r["margin_vs_threshold"]==("above" if ma>th else "below" if ma<th else "equal") and r["zero_variance"] is (var==0),"contrast_relation")
    dc,pc=r["diagonal_contributions"],r["pair_contributions"]
    need(type(dc) is list and len(dc)==2 and type(pc) is list and len(pc)==1,"contribution_shape")
    for x in dc:keys(x,"input variance_exact")
    keys(pc[0],"inputs variance_exact")
    need([x["input"] for x in dc]==names and pc[0]["inputs"]==names,"contribution_names")
    da,db=[frac(x["variance_exact"],True,lo=0) for x in dc];pair=frac(pc[0]["variance_exact"],True)
    need(da+db+pair==var,"contribution_sum")
    cr,mr=r["covariance_receipt"],r["matrix_receipt"]
    need(type(cr) is dict and type(mr) is dict and cr.get("schema")=="aq08.covariance-input.v1" and cr.get("input_names")==names and mr.get("input_names")==names,"nested_receipt_identity")
    ce=cr.get("covariance_exact");me=mr.get("covariance_exact")
    need(type(ce) is list and len(ce)==2 and all(type(row) is list and len(row)==2 for row in ce),"covariance_shape")
    ca=[[frac(x,True) for x in row] for row in ce];need(ca[0][0]==da and ca[1][1]==db and ca[0][1]==ca[1][0] and -2*ca[0][1]==pair,"covariance_identity")
    cross=ca[0][1];det=da*db-cross*cross
    rank=2 if det>0 else 1 if da or db else 0
    need(det>=0 and integer(r["covariance_rank"],0,2)==rank and cr.get("covariance_rank")==rank and mr.get("input_covariance_rank")==rank,"rank_identity")
    need(mr.get("output_names")==["left_value","right_value","contrast"] and mr.get("output_dimensions")==[d,d,d],"matrix_schema")
    need(type(me) is list and len(me)==3 and all(type(row) is list and len(row)==3 for row in me),"matrix_shape")
    mm=[[frac(x,True) for x in row] for row in me];need(mm==[[da,cross,da-cross],[cross,db,cross-db],[da-cross,cross-db,var]],"matrix_identity")
    ck=r["checks"];keys(ck,"direct_variance_agrees rank_agrees scalar_multi_variance_agree signed_contributions_conserved")
    need(all(v is True for v in ck.values()),"checks")
    s=r["standard_uncertainty_decimal_34sig"];need(type(s) is str and len(s)<=128 and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?",s),"uncertainty_display")
    v=Decimal(s);need(v.is_finite() and v>=0 and (v==0)==(var==0),"uncertainty_display")
    return ma,th
def rounded(x):
    i=round(x*1000);return f"{i//1000}.{i%1000:03d}"
def opening(id,title,description,width,height):
    return f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{id}-title {id}-desc" viewBox="0 0 {width} {height}"><title id="{id}-title">{escape(title)}</title><desc id="{id}-desc">{escape(description)}</desc>'
def decision_plot(p,front,losses):
    ymax=max(losses) or F(1)
    s=opening("decision","Coverage and weighted loss","Frontier only, all policies in exact table. X empirical coverage unitless; Y weighted loss units. Positions rounded.",520,285)
    s+='<path d="M60 40 V230 H460" fill="none" stroke="black"/><text x="60" y="250">0</text><text x="450" y="250">1</text><text x="200" y="275">Empirical coverage (unitless)</text><text x="60" y="24">Total weighted loss</text><text x="12" y="44">max*</text>'
    for i in front:
        q=p[i];x=rounded(60+frac(q["coverage"])*400);y=rounded(230-losses[i]*190/ymax)
        s+=f'<circle data-kind="frontier" data-index="{i}" cx="{x}" cy="{y}" r="4" fill="white" stroke="black"><title>Policy {i}, coverage {escape(q["coverage"])}, loss {escape(q["total_loss"])}</title></circle>'
    s+='</svg>'
    return s,str(ymax)
def contrast_plot(r,ma,th):
    high=max(ma,th) or F(1);u=r["unit"]+"²"
    s=opening("contrast","Squared margin and threshold",f"Bar lengths compare same squared measurement unit {u}; deterministic comparison, not confidence.",520,175)
    s+=f'<text x="185" y="20">Squared values ({escape(u)})</text><path d="M180 30 V140 H480" fill="none" stroke="black"/><text x="180" y="160">0</text><text x="440" y="160">max*</text>'
    for i,(v,n) in enumerate(zip((ma,th),("Margin squared","Threshold squared"))):
        y=46+48*i;s+=f'<text x="12" y="{y+14}">{n}</text><rect data-kind="squared" data-index="{i}" x="180" y="{y}" width="{rounded(300*v/high)}" height="22" fill="{["#333","white"][i]}" stroke="black"><title>{n}: {escape(str(v))} {escape(u)}</title></rect>'
    return s+"</svg>",str(high)
def row(k,cells):
    return f'<tr data-key="{escape(k)}">'+''.join(f'<td>{escape(str(c))}</td>' for c in cells)+"</tr>"
def table(caption,headers,rows):
    return '<table><caption>'+escape(caption)+'</caption><thead><tr>'+''.join(f'<th scope="col">{escape(h)}</th>' for h in headers)+'</tr></thead><tbody>'+''.join(row(k,c) for k,c in rows)+'</tbody></table>'
def dashboard(q):
    keys(q,"schema title decision contrast");need(q["schema"]=="aq16-comparative-dashboard-v1","request_schema")
    title=label(q["title"]);html=[];txt=[title,"Separate empirical and measurement axes; no cross-unit ranking or confidence inference."];svgs={}
    for kind in ("decision","contrast"):
        o=q[kind];need(type(o) is dict and o.get("status") in ("available","missing","refused"),"panel_status")
        status=o["status"];name=label(o.get("label"));html.append("<section><h2>"+escape(name)+"</h2>");txt.append(name)
        if status!="available":
            keys(o,"label status reason");reason=label(o["reason"],200);word=status.capitalize()
            html.append(f'<p class="status {status}">{word}: {escape(reason)}</p></section>');txt.append(f"{word}: {reason}");svgs[kind+"_svg"]=None;continue
        keys(o,"label status receipt");r=o["receipt"];html.append('<p class="status">Available — validated fixed receipt fields.</p>');txt.append("Available")
        if kind=="decision":
            p,front,losses=selective(r);s,high=decision_plot(p,front,losses);svgs["decision_svg"]=s
            desc=f"Empirical coverage vs total weighted loss (caller-declared loss units; no future decision recommendation). *Axis maximum = {high}; frontier markers only. All {len(p)} policies listed; {r['count']} observations, {r['event_count']} events. Declared loss weights: FP {r['loss']['false_positive']}, FN {r['loss']['false_negative']}, abstain {r['loss']['abstain']}. Reported raw Brier {r['raw_brier']}."
            headers=["Policy","Negative cut index","Positive cut index","Covered","Coverage","Covered error","Total loss","Mean loss","Membership"]
            rows=[("p"+str(i),[str(i),str(x["negative_cut"]),str(x["positive_cut"]),str(x["covered"]),x["coverage"],x["covered_error"] if x["covered_error"] is not None else "Undefined (no covered observations)",x["total_loss"],x["mean_loss"],"Frontier" if i in front else "Other"]) for i,x in enumerate(p)]
            cutrows=[("cut"+str(i),[str(i),v if v is not None else "Above all observed values (not a number)"]) for i,v in enumerate(r["cuts"])]
            html.append("<p>"+escape(desc)+"</p>"+s+table("Exact policy table",headers,rows)+table("Observed empirical cuts",["Index","Cut"],cutrows))
            txt.extend([desc," | ".join(headers)]+[" | ".join(c) for _,c in rows]+["Cuts:"]+[" | ".join(c) for _,c in cutrows])
        else:
            ma,th=contrast(r);s,high=contrast_plot(r,ma,th);svgs["contrast_svg"]=s
            u=r["unit"];sq=u+"²"
            desc=f"Deterministic squared margin is {r['margin_vs_threshold']} threshold; axis maximum = {high} {sq}. No probability or confidence claim."
            rows=[("contrast-left",["Left "+r["measurement_names"][0],r["left_value_exact"],u]),("contrast-right",["Right "+r["measurement_names"][1],r["right_value_exact"],u]),
                ("contrast-difference",["Left minus right",r["difference_exact"],u]),("contrast-k",["Declared k",r["k_exact"],"1"]),
                ("contrast-variance",["Variance",r["variance_exact"],sq]),("contrast-uncertainty",["Reported approximate standard uncertainty",r["standard_uncertainty_decimal_34sig"],u]),
                ("contrast-margin",["Margin squared",r["margin_squared_exact"],sq]),("contrast-threshold",["Threshold squared",r["threshold_squared_exact"],sq])]
            rows += [("contrast-diag"+str(i),["Variance contribution "+x["input"],x["variance_exact"],sq]) for i,x in enumerate(r["diagonal_contributions"])]
            rows += [("contrast-pair",["Covariance contribution",r["pair_contributions"][0]["variance_exact"],sq])]
            html.append("<p>"+escape(desc)+"</p>"+s+table("Exact values except labelled approximation",["Quantity","Value","Unit"],rows))
            txt.extend([desc]+[" | ".join(c) for _,c in rows])
        html.append("</section>")
    css="html{font:18px/1.5 system-ui,sans-serif;color:#111;background:#fff}body{margin:1rem;max-width:85rem}section{border:1px solid #555;padding:1rem;margin:1rem 0;overflow-x:auto}table{border-collapse:collapse;width:100%;margin:1rem 0}td,th{padding:.35rem;border:1px solid #777;text-align:left}caption{font-weight:bold;text-align:left}svg{max-width:100%;height:auto}.status{font-weight:bold}.missing{border:2px dashed #555;padding:.5rem}.refused{border:3px double #111;padding:.5rem}@media print{html{font:11pt/1.3 serif}section{border:0;overflow:visible}thead{display:table-header-group}tr,svg{break-inside:avoid}svg{max-height:4in}}"
    h='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+escape(title)+'</title><style>'+css+'</style></head><body><main><h1>'+escape(title)+'</h1><p>Separate empirical and measurement axes; no cross-unit ranking or confidence inference.</p>'+''.join(html)+'</main></body></html>'
    return {"schema":"aq16-comparative-dashboard-result-v1","html":h,"text":"\n".join(txt)+"\n",**svgs}
def main():
    def emit(o,rc):print(json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False));return rc
    data=sys.stdin.buffer.read(MAX+1)
    if len(data)>MAX:return emit({"error":"input_limit"},2)
    try:
        q=json.loads(data.decode("utf8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite")))
        return emit(dashboard(q),0)
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,UnicodeError,RecursionError):return emit({"error":"invalid_receipt"},2)
if __name__=="__main__":sys.exit(main())
