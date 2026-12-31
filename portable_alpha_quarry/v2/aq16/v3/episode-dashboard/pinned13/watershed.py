"""Synthetic two-station watershed casebook and exact common-support linear integration."""
import sys,json,html
from fractions import Fraction as F
import discharge_volume as source
FT3_TO_M3=F(381,1250)**3
def need(ok,code):source.require(ok,code)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def q(x):return source.q(x)
def prepare(c,a,b,gap):
    need(isinstance(c,dict) and isinstance(c.get("features"),list),"collection_shape")
    history={}
    for f in c["features"]:
        need(isinstance(f,dict) and isinstance(f.get("properties"),dict),"feature_shape")
        p=f["properties"]
        need(all(isinstance(p.get(k),str) and p[k].startswith("SYNTH-") for k in ("time_series_id","monitoring_location_id")),"synthetic_identity_required")
        t=source.timestamp(p.get("time"));need(a<=t<=b,"sample_outside_window")
        history.setdefault(t,[]).append(p)
    original={"model":"linear_between_adjacent_accepted_samples","max_gap_seconds":gap,"collection":c}
    receipt=source.calculate(original,canon(original))
    p=c["features"][0]["properties"];factor=FT3_TO_M3 if receipt["rate_unit"]=="ft3/s" else F(1)
    seg=[]
    for s in receipt["intervals"]:
        if s["status"]!="included":continue
        aa,bb=source.timestamp(s["start_utc"]),source.timestamp(s["end_utc"])
        # Upstream has already accepted only unique approved, unqualified nonnegative endpoints.
        need(len(history[aa])==len(history[bb])==1,"upstream_endpoint_mismatch")
        v0,v1=F(history[aa][0]["value"])*factor,F(history[bb][0]["value"])*factor
        seconds=source.sec(bb-aa)
        need((v0+v1)*seconds/2==F(s["volume_exact"])*factor,"upstream_volume_mismatch")
        seg.append((aa,bb,v0,v1))
    return {"station":p["monitoring_location_id"],"series":p["time_series_id"],"rate_unit_original":receipt["rate_unit"],"volume_conversion_to_m3_exact":q(factor),"source_receipt":receipt},seg
def integral(s,a,b):
    x,y,v0,v1=s;need(x<=a<b<=y,"subinterval_outside_segment")
    span=source.sec(y-x);va=v0+(v1-v0)*source.sec(a-x)/span;vb=v0+(v1-v0)*source.sec(b-x)/span
    return (va+vb)*source.sec(b-a)/2
def report(c,l,r,start,end):
    def esc(s):return html.escape(str(s),quote=True)
    items=[("Window UTC",start+" to "+end),("Left station",l["station"]),("Right station",r["station"]),("Common modeled seconds",c["common_seconds_exact"]),("Left-only modeled seconds",c["left_only_seconds_exact"]),("Right-only modeled seconds",c["right_only_seconds_exact"]),("Neither modeled seconds",c["neither_seconds_exact"]),("Left common volume (m³)",c["left_common_volume_m3_exact"]),("Right common volume (m³)",c["right_common_volume_m3_exact"]),("Left minus right (m³)",c["difference_m3_exact"])]
    rows=[(k,"Undefined: no common support" if v is None else str(v)) for k,v in items]
    note="Fabricated educational observations; explicitly modeled linear segments only. Missing support is omitted, never extrapolated or filled. Difference is descriptive, not water balance or attribution."
    text="Synthetic watershed casebook\n"+note+"\n"+"\n".join(k+": "+v for k,v in rows)+"\n"
    markup='<!doctype html><html lang="en"><meta charset="utf-8"><title>Synthetic watershed casebook</title><h1>Synthetic watershed casebook</h1><p>'+esc(note)+'</p><table><caption>Matched modeled support and volumes</caption><thead><tr><th scope="col">Measure</th><th scope="col">Value</th></tr></thead><tbody>'+''.join('<tr><th scope="row">'+esc(k)+'</th><td>'+esc(v)+'</td></tr>' for k,v in rows)+'</tbody></table></html>'
    return text,markup
def calculate(req):
    need(isinstance(req,dict) and set(req)=={"start","end","max_gap_seconds","left","right"},"input_shape")
    a,b=source.timestamp(req["start"]),source.timestamp(req["end"]);need(a<b and source.sec(b-a)<=31*86400,"window_invalid")
    gap=req["max_gap_seconds"];need(type(gap)==int and 1<=gap<=86400,"gap_limit")
    l,ls=prepare(req["left"],a,b,gap);r,rs=prepare(req["right"],a,b,gap)
    need(l["station"]!=r["station"] and l["series"]!=r["series"],"distinct_station_series_required")
    points=sorted({a,b}|{v for s in ls+rs for v in s[:2]})
    i=j=0;dur=[F(0)]*4;vol=[F(0)]*2;whole=[F(0)]*2;intervals=[]
    for x,y in zip(points,points[1:]):
        while i<len(ls) and ls[i][1]<=x:i+=1
        while j<len(rs) and rs[j][1]<=x:j+=1
        lv=i<len(ls) and ls[i][0]<=x<ls[i][1];rv=j<len(rs) and rs[j][0]<=x<rs[j][1]
        k=0 if lv and rv else 1 if lv else 2 if rv else 3
        dur[k]+=source.sec(y-x)
        lvol=integral(ls[i],x,y) if lv else None;rvol=integral(rs[j],x,y) if rv else None
        if lv:whole[0]+=lvol
        if rv:whole[1]+=rvol
        if k==0:vol[0]+=lvol;vol[1]+=rvol
        intervals.append({"start":source.at(x),"end":source.at(y),"support":("common","left_only","right_only","neither")[k],"left_volume_m3_exact":q(lvol) if lv else None,"right_volume_m3_exact":q(rvol) if rv else None})
    c={"window_seconds_exact":q(source.sec(b-a)),"common_seconds_exact":q(dur[0]),"left_only_seconds_exact":q(dur[1]),"right_only_seconds_exact":q(dur[2]),"neither_seconds_exact":q(dur[3]),"left_common_volume_m3_exact":q(vol[0]) if dur[0] else None,"right_common_volume_m3_exact":q(vol[1]) if dur[0] else None,"difference_m3_exact":q(vol[0]-vol[1]) if dur[0] else None}
    checks={"window_partition":sum(dur)==source.sec(b-a),"left_support_conserved":dur[0]+dur[1]==F(l["source_receipt"]["included_seconds_exact"]),"right_support_conserved":dur[0]+dur[2]==F(r["source_receipt"]["included_seconds_exact"])}
    for s,v in ((l,whole[0]),(r,whole[1])):
        src=s["source_receipt"]["included_volume_exact"]
        checks[s["station"]+"_volume_conserved"]=v==(F(src)*F(s["volume_conversion_to_m3_exact"]) if src is not None else 0)
    need(all(checks.values()),"conservation_failure")
    text,markup=report(c,l,r,source.at(a),source.at(b))
    return {"schema":"aq13.watershed-casebook.v1","model":"linear_between_adjacent_accepted_samples","window":{"start":source.at(a),"end":source.at(b)},"max_gap_seconds":gap,"left":l,"right":r,"comparison":c,"intervals":intervals,"checks":checks,"report_text":text,"report_html":markup,
            "scope":"Fabricated educational data; integration of explicit modeled linear segments over matched support only. Not constant-support AQ04 input, not measured total, no extrapolation, no water balance, no causal inference or operational use."}
def main():
    try:
        raw=sys.stdin.buffer.read(524289);need(len(raw)<=524288,"input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=source.unique,parse_constant=source.bad)
        print(json.dumps(calculate(req),sort_keys=True,allow_nan=False,separators=(",",":")));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError) as e:print(json.dumps({"error":str(e)},separators=(",",":")));return 2
if __name__=="__main__":sys.exit(main())
