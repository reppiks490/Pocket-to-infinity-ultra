"""Accessible, empirical calibration plots of pinned AQ07 paired receipts."""
import sys,json,re
from fractions import Fraction as F
from html import escape
from decimal import Decimal,localcontext
MAX=524288
DEP={"head":"e5311b644ec430720103e65eaeaf7ee0f9062f86","sha256":"f45bc4a3cccbf4b2404878cdfa5f1ec0d93e02b54f96c5dad9bddfa2f9779890"}
NOTE="Empirical sample only. Dashed diagonal is perfect calibration reference, not observed data. Points are bin means and event rates; empty bins undefined, no marker. No confidence intervals, ranking or population inference. Positions rounded to 0.001 SVG units; exact values in table."
def need(ok,msg):
    if not ok:raise ValueError(msg)
def keys(v,fields):
    need(type(v)is dict and set(v)==set(fields.split()),"schema")
def frac(v,lo=None,hi=None):
    need(type(v)is str and len(v)<=256 and re.fullmatch(r"-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?",v),"fraction")
    f=F(v);need(str(f)==v,"canonical_fraction")
    need((lo is None or f>=lo) and (hi is None or f<=hi),"fraction_range");return f
def integer(v,lo,hi):
    need(type(v)is int and lo<=v<=hi,"integer");return v
DEC="reliability resolution uncertainty group_mean_brier raw_brier residual within_variance_minus_twice_covariance identity_exact"
ATTR="raw_candidate_minus_baseline reliability_change negative_resolution_change uncertainty_change residual_change identity_exact"
BIN="index lower upper upper_inclusive count mean_probability event_rate reliability resolution within_probability_variance within_probability_event_covariance weighted_residual weighted_raw_brier"
def decomposition(d):
    keys(d,DEC);need(d["identity_exact"] is True,"identity_flag")
    z={k:frac(v,0,1) if k not in ("residual","within_variance_minus_twice_covariance") else frac(v,-1,1) for k,v in d.items() if k!="identity_exact"}
    need(z["group_mean_brier"]==z["reliability"]-z["resolution"]+z["uncertainty"] and z["raw_brier"]==z["group_mean_brier"]+z["residual"] and z["residual"]==z["within_variance_minus_twice_covariance"],"decomposition_identity")
    return z
def side(d,n,event):
    keys(d,"count event_rate bins empty_bin_count grouped_decomposition exact_probability_decomposition distinct_probabilities repeated_probability_groups scope")
    need(d["scope"]=="empirical_sample_only" and integer(d["count"],1,10000)==n and frac(d["event_rate"],0,1)==event,"side_context")
    integer(d["distinct_probabilities"],1,n);integer(d["repeated_probability_groups"],0,d["distinct_probabilities"])
    g=decomposition(d["grouped_decomposition"]);t=decomposition(d["exact_probability_decomposition"])
    need(g["raw_brier"]==t["raw_brier"] and t["residual"]==0 and g["uncertainty"]==t["uncertainty"]==event*(1-event),"side_identity")
    bins=d["bins"];need(type(bins)is list and 1<=len(bins)<=50,"bin_count")
    out=[];last=F(0);total=0;events=F(0);zeros=0
    for i,b in enumerate(bins):
        keys(b,BIN);need(integer(b["index"],0,49)==i,"bin_index")
        l,u=frac(b["lower"],0,1),frac(b["upper"],0,1)
        need(l==last and l<u and b["upper_inclusive"] is (i==len(bins)-1),"bin_bounds");last=u
        k=integer(b["count"],0,n);total+=k
        detail=BIN.split()[5:]
        if not k:
            zeros+=1;need(all(b[f] is None for f in detail),"empty_bin")
        else:
            p,y=frac(b["mean_probability"],0,1),frac(b["event_rate"],0,1)
            need(l<=p and (p<u or b["upper_inclusive"] and p==u) and (y*k).denominator==1,"bin_mean_or_event")
            events+=y*k
            for f in detail[2:]:frac(b[f],-1 if f in ("weighted_residual","within_probability_event_covariance") else 0,1)
            need(frac(b["reliability"])==F(k,n)*(p-y)**2 and frac(b["resolution"])==F(k,n)*(y-event)**2,"bin_reliability_resolution")
        out.append({k:b[k] for k in BIN.split()[:7]}|{"state":"defined" if k else "undefined"})
    need(last==1 and total==n and events==event*n and integer(d["empty_bin_count"],0,50)==zeros,"bin_total_or_omitted")
    return out,g,t
def project(r):
    keys(r,"count event_rate candidate_raw_brier baseline_raw_brier candidate_minus_baseline direct_loss_delta_sum brier_skill_vs_baseline skill_undefined_reason paired_loss_counts grouped_change_attribution exact_probability_change_attribution candidate baseline dependency scope")
    need(r["dependency"]==DEP and r["scope"]=="paired_empirical_sample_only","receipt_context")
    n=integer(r["count"],1,10000);event=frac(r["event_rate"],0,1)
    c,cg,ct=side(r["candidate"],n,event);b,bg,bt=side(r["baseline"],n,event)
    need([(i["lower"],i["upper"]) for i in c]==[(i["lower"],i["upper"]) for i in b],"different_edges")
    a,z=frac(r["candidate_raw_brier"],0,1),frac(r["baseline_raw_brier"],0,1)
    need(a==cg["raw_brier"] and z==bg["raw_brier"] and frac(r["candidate_minus_baseline"],-1,1)==a-z and frac(r["direct_loss_delta_sum"],-n,n)==n*(a-z),"score_identity")
    if z:need(frac(r["brier_skill_vs_baseline"])==1-a/z and r["skill_undefined_reason"] is None,"skill_identity")
    else:need(r["brier_skill_vs_baseline"] is None and r["skill_undefined_reason"]=="zero_baseline_brier","skill_identity")
    counts=r["paired_loss_counts"];keys(counts,"candidate_lower_loss equal_loss candidate_higher_loss")
    need(sum(integer(v,0,n) for v in counts.values())==n,"paired_count")
    for key,x,y in (("grouped_change_attribution",cg,bg),("exact_probability_change_attribution",ct,bt)):
        d=r[key];keys(d,ATTR);need(d["identity_exact"] is True,"identity_flag")
        for k,v in (("raw_candidate_minus_baseline",a-z),("reliability_change",x["reliability"]-y["reliability"]),("negative_resolution_change",y["resolution"]-x["resolution"]),("uncertainty_change",x["uncertainty"]-y["uncertainty"]),("residual_change",x["residual"]-y["residual"])):
            need(frac(d[k])==v,"attribution_identity")
    return {"scope":"paired_empirical_sample_only","count":n,"event_rate":r["event_rate"],"candidate":c,"baseline":b,"note":NOTE}
def coord(v):
    with localcontext() as c:
        c.prec=300
        return format(Decimal(v.numerator)/Decimal(v.denominator),".3f")
def svg(d):
    a=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 810" role="img" aria-labelledby="title desc"><title id="title">Paired empirical calibration plots</title><desc id="desc">'+escape(NOTE)+'</desc><rect width="420" height="810" fill="white"/>']
    for s,off in (("candidate",0),("baseline",400)):
        marker="circle" if s=="candidate" else "square"
        a.append(f'<g font-family="sans-serif" font-size="12" fill="#172337"><text x="62" y="{25+off}" font-size="17" font-weight="bold">{s.title()} ({marker})</text>')
        for j in range(5):
            x=62+75*j;y=350+off-75*j;label=str(j/4)
            a.append(f'<line x1="{x}" y1="{50+off}" x2="{x}" y2="{350+off}" stroke="#d7dde5"/><line x1="62" y1="{y}" x2="362" y2="{y}" stroke="#d7dde5"/><text x="{x}" y="{369+off}" text-anchor="middle">{label}</text><text x="54" y="{y+4}" text-anchor="end">{label}</text>')
        a.append(f'<line data-reference="perfect" x1="62" y1="{350+off}" x2="362" y2="{50+off}" stroke="#555" stroke-width="2" stroke-dasharray="6 4"/><text x="212" y="{390+off}" text-anchor="middle">Mean predicted probability</text><text transform="translate(14 {200+off}) rotate(-90)" text-anchor="middle">Observed event rate</text>')
        for b in d[s]:
            if not b["count"]:continue
            x=coord(62+300*F(b["mean_probability"]));y=coord(350+off-300*F(b["event_rate"]))
            title=f'Bin {b["index"]+1}: count {b["count"]}, mean {b["mean_probability"]}, event rate {b["event_rate"]}'
            common=f'data-side="{s}" data-bin="{b["index"]}" data-x="{x}" data-y="{y}" fill="#164e78" stroke="#101820" stroke-width="1"'
            if s=="candidate":a.append(f'<circle {common} cx="{x}" cy="{y}" r="4"><title>{escape(title)}</title></circle>')
            else:a.append(f'<rect {common} x="{coord(F(x)-4)}" y="{coord(F(y)-4)}" width="8" height="8"><title>{escape(title)}</title></rect>')
        a.append('</g>')
    return "".join(a)+"</svg>"
def bounds(b):return "["+b["lower"]+", "+b["upper"]+("]" if b["upper_inclusive"] else ")")
def row(b):return [str(b["index"]+1),bounds(b),str(b["count"]),b["mean_probability"] or "undefined",b["event_rate"] or "undefined"]
def html(d):
    parts=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Empirical calibration</title><style>body{font:16px system-ui;color:#172337;background:white;max-width:48rem;margin:1rem auto;padding:0 1rem}svg{width:100%;max-width:26rem;height:auto}table{border-collapse:collapse;width:100%;overflow-wrap:anywhere}th,td{border:1px solid #8b96a6;padding:.45rem;text-align:left}caption{text-align:left;font-weight:bold;margin:.5rem 0}</style><main><h1>Paired empirical calibration</h1><p>'+escape(NOTE)+'</p><p>Shared sample count '+str(d["count"])+'; event rate '+escape(d["event_rate"])+'</p>'+svg(d)]
    for s in ("candidate","baseline"):
        parts.append(f'<table><caption>{s.title()}: exact bin values</caption><thead><tr>'+''.join('<th scope="col">'+k+'</th>' for k in ("Bin","Interval","Count","Mean probability","Event rate"))+'</tr></thead><tbody>')
        for b in d[s]:
            a,*rest=row(b);parts.append('<tr><th scope="row">'+escape(a)+'</th>'+''.join('<td>'+escape(v)+'</td>' for v in rest)+'</tr>')
        parts.append('</tbody></table>')
    return ''.join(parts)+'</main></html>'
def plain(d):
    rows=["Paired empirical calibration",NOTE,f'Shared sample count {d["count"]}; event rate {d["event_rate"]}']
    for s in ("candidate","baseline"):
        rows.extend([s.title(),"Bin | Interval | Count | Mean probability | Event rate"])
        rows.extend(" | ".join(row(b)) for b in d[s])
    return "\n".join(rows)
def unique(p):
    d={}
    for k,v in p:need(k not in d,"duplicate_json_key");d[k]=v
    return d
def main():
    try:
        need(len(sys.argv)==2 and sys.argv[1] in ("json","svg","html","text"),"format")
        raw=sys.stdin.buffer.read(MAX+1);need(len(raw)<=MAX,"input_limit")
        d=project(json.loads(raw.decode(),object_pairs_hook=unique,parse_constant=lambda _:need(False,"nonfinite")))
        fmt=sys.argv[1];print({"json":lambda:json.dumps(d,sort_keys=True,separators=(",",":")),"svg":lambda:svg(d),"html":lambda:html(d),"text":lambda:plain(d)}[fmt]())
        return 0
    except (ValueError,TypeError,KeyError,RecursionError,UnicodeError,OverflowError) as e:
        print(json.dumps({"error":"invalid_receipt"}));return 2
if __name__=="__main__":sys.exit(main())
