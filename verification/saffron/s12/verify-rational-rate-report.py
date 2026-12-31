"""Actual normalized rate → rational influence → worksheet and static report."""
import sys,subprocess,json,hashlib,csv,io,html
from pathlib import Path
from fractions import Fraction as F
root=Path(sys.argv[1]).resolve()
pins={"rate_duration.py":"eef3555cf7ad64fd7d5f4162f465be483c88e2d748926ea0cd6c7741cdd7e610","rational_influence.py":"d9cdc2b3f654e09e6abd1753f39cc8898a66e3b377b796a09e5c5930121e1178","saffron_weighted_influence.py":"b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4","outline.py":"c3e79c24d642956f7d3ad611b6d1ac25e53b7e18485433782bce4de0bc22a106","logical_pages_html.py":"5bf12f3c0ff6eca02aad3f09e11aa35593d34463a37b3ea93095c97994d491f6"}
def sha(x):return hashlib.sha256(x).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
sys.path.insert(0,str(root))
from logical_pages_html import render
def raw(a):return json.dumps(a,ensure_ascii=True,separators=(",",":")).encode()
def run(n,x,ok=True):
    p=subprocess.run([sys.executable,str(root/n)],input=x,capture_output=True)
    assert p.returncode==(0 if ok else 2),(n,p.stderr,p.stdout)
    return json.loads(p.stdout)
segments=[{"rate":"1","rate_unit":"km/h","duration":"1","duration_unit":"s"},{"rate":"50","rate_unit":"cm/s","duration":"2","duration_unit":"s"},{"rate":"-1","rate_unit":"km/h","duration":"0.5","duration_unit":"s"}]
inp=raw({"segments":segments});q=run("rate_duration.py",inp)
assert q["input_sha256"]==sha(inp)
ref=[(F(5,18),F(1)),(F(1,2),F(2)),(F(-5,18),F(1,2))]
assert [(F(x["rate_per_second"]),F(x["seconds"])) for x in q["segments"]]==ref
obs={"observations":[{"id":str(i+1),"value":x["rate_per_second"],"weight":x["seconds"]} for i,x in enumerate(q["segments"])]}
b=raw(obs);a=run("rational_influence.py",b)
old=run("saffron_weighted_influence.py",b,False);assert old["error"]=="expected bounded decimal string"
total=sum(v*t for v,t in ref);duration=sum(t for v,t in ref);mean=total/duration
assert F(a["weighted_mean"])==mean==F(41,126)
assert F(a["total_weight"])==duration==F(7,2)
assert F(q["total_quantity"])==total==F(41,36)
assert a["effective_sample_size"]=="7/3" and a["input_sha256"]==sha(b)
trans=raw({"observations":[{"id":str(i+1),"value":str(int(v*18)),"weight":str(int(t*2))} for i,(v,t) in enumerate(ref)]})
assert (a["value_scale"],a["weight_scale"])==("18","2") and a["core_input_sha256"]==sha(trans)
for i,item in enumerate(a["observations"]):
    rest=ref[:i]+ref[i+1:];loo=sum(v*t for v,t in rest)/sum(t for v,t in rest)
    assert F(item["leave_one_out_mean"])==loo and F(item["delta"])==loo-mean
wrong=sum(v for v,t in ref)/3
assert wrong!=mean
w=io.StringIO(newline="");writer=csv.writer(w,lineterminator="\r\n");writer.writerow(["segment","rate_m_per_s","seconds","net_m","leave_one_out_m_per_s"])
for i,(v,t) in enumerate(ref):writer.writerow([i+1,str(v),str(t),str(v*t),a["observations"][i]["leave_one_out_mean"]])
worksheet=w.getvalue().encode()
lines=["# Exact rational rate influence report","Synthetic worksheet SHA-256: "+sha(worksheet),"## Results",
       "Net quantity: "+str(total)+" m; duration: "+str(duration)+" s.","Duration-weighted rate: "+str(mean)+" m/s.","Effective sample size: "+a["effective_sample_size"]+".",
       "## Segments"]+[f"Segment {i+1}: rate {v} m/s; duration {t} s; net {v*t} m; leave-one-out {a['observations'][i]['leave_one_out_mean']} m/s." for i,(v,t) in enumerate(ref)]+[
       "## Limitations","Unweighted mean "+str(wrong)+" is the intentionally wrong comparator.","Synthetic descriptive calculation only, no live data or predictive claim."]
md=("\n".join(lines)+"\n").encode();o=run("outline.py",md)
assert o["findings"]==[] and o["input_sha256"]==sha(md)
assert [x["title"] for x in o["headings"]]==["Exact rational rate influence report","Results","Segments","Limitations"]
markers=[{"heading":x["title"],"page":1,"line":x["line"]} for x in o["headings"]]
for h in o["headings"]:lines[h["line"]-1]=h["title"]
res=render({"title":"Exact rational rate influence report","receipt":{"pages":[lines],"heading_locations":markers,"text":"\n".join(lines),"scope":"prewrapped logical lines; not physical print measurement"}})
assert all(html.escape(x) in res["html"] for x in lines)
assert res["html_sha256"]==sha(res["html"].encode())
Path("rational-rate-worksheet.csv").write_bytes(worksheet)
Path("rational-rate-report.md").write_bytes(md)
Path("rational-rate-report.html").write_text(res["html"])
print(json.dumps({"schema":"saffron-rational-rate-report-v1","pins":pins,"source_refs":{"rate_duration.py":"68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9","rational_influence.py":"c3b97901130e251f37e6b145f0eac080a11393c5","saffron_weighted_influence.py":"c3b97901130e251f37e6b145f0eac080a11393c5","outline.py":"2ca447cf1a9bf06544a0b03018090cf5fbdce9e9","logical_pages_html.py":"0083b4cca63f9d3ab7203d0d5df0a99d74d98f8f"},"rate_input_sha256":sha(inp),"adapter_input_sha256":sha(b),"transformed_sha256":sha(trans),"mean":str(mean),"total":str(total),"duration":str(duration),"ess":a["effective_sample_size"],"wrong_unweighted":str(wrong),"old_decimal_refusal":old["error"],"worksheet_sha256":sha(worksheet),"report_md_sha256":sha(md),"report_html_sha256":res["html_sha256"],"logical_lines":res["line_count"],"heading_locations":markers,"grade":"actual isolated source and static render; no installed host or measured viewport/print"},indent=2,sort_keys=True))
