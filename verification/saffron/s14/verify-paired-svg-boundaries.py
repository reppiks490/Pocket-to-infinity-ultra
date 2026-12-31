"""Independent exact paired-marker half-pixel and endpoint acceptance."""
from fractions import Fraction as F
import hashlib,json,pathlib,sys,xml.etree.ElementTree as ET
root=pathlib.Path(sys.argv[1]);pin="63baa0ab0f1db2b554165716d6631f3429c107a6161dfa393ffbe958dbffc78c"
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((root/"paired_comparison_svg.py").read_bytes())==pin
sys.path.insert(0,str(root.resolve()))
from paired_comparison_svg import render
N={"s":"http://www.w3.org/2000/svg"}
def make(pairs):return {"title":"Measurements & comparison","before_label":"Reference","after_label":"Current","rows":[{"label":f"Sample {i} & test","before":u,"after":v} for i,(u,v) in enumerate(pairs)]}
out=[]
for name,pairs,axis in [("half_pixel_ties",[(0,800),(1,799),(3,797),(799,1),(800,0)],(0,800)),
                       ("signed_extremes_max_rows",[(-1000000,1000000),(1000000,-1000000)]+[(i*100000-900000,-i*100000+900000) for i in range(18)],(-1000000,1000000)),
                       ("equal_boundary",[(1000000,1000000)]*20,(999999,1000001))]:
    data=make(pairs);r=render(data);assert r==render(data)
    assert r["axis"]==list(axis) and sha(r["svg"].encode())==r["sha256"]
    xml=ET.fromstring(r["svg"])
    assert xml.get("viewBox")==f"0 0 1000 {138+44*len(pairs)}"
    assert xml.find("s:title",N).text==data["title"]
    groups=xml.findall(".//s:g[@data-row]",N);assert len(groups)==len(pairs)
    for i,((a,b),g,row) in enumerate(zip(pairs,groups,r["rows"])):
        assert row["difference"]==b-a and row["before"]==a and row["after"]==b
        assert g.find("s:text",N).text==data["rows"][i]["label"]
        def half_up(x):
            x=F(220)+F(400*(x-axis[0]),axis[1]-axis[0])
            # Different rational decomposition than source integer expression.
            q,rem=divmod(x.numerator,x.denominator);return q+(2*rem>=x.denominator)
        x1=int(g.find("s:circle",N).get("cx"));x2=int(g.find("s:rect",N).get("x"))+5
        assert (x1,x2)==(half_up(a),half_up(b));assert 220<=x1<=620 and 220<=x2<=620
    out.append({"case":name,"row_count":len(pairs),"exact_markers":len(pairs)*2,"input_sha256":sha(json.dumps(data,sort_keys=True).encode()),"svg_sha256":r["sha256"]})
try:render(make([(1000001,0)]))
except ValueError as exc:bad=str(exc)
else:raise AssertionError("out-of-bound value")
print(json.dumps({"scope":"actual isolated generated SVG XML/geometry, not rendered viewport or native host","source_ref":"ef85632916896c19416248ab346cf3332de68c70","source_sha256":pin,"python":sys.version.split()[0],"cases":out,"expected_refusal":bad},sort_keys=True,indent=2))
