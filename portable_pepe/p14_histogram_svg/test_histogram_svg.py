import json,pathlib,subprocess,sys,tempfile,xml.etree.ElementTree as ET
p=pathlib.Path(__file__).with_name("histogram_svg.py")
def call(a):return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
ns={"s":"http://www.w3.org/2000/svg"};n=0
for bins in range(1,25):
    values=list(range(-1,3*bins+2));a={"title":"Original <counts> & labels","minimum":0,"maximum":3*bins,"bins":bins,"values":values}
    r=call(a);assert r.returncode==0
    v=json.loads(r.stdout);assert [x["count"] for x in v["bins"]]==[3]*(bins-1)+[4] and v["below"]==1 and v["above"]==1 and sum(x["count"] for x in v["bins"])+2==v["total"]
    with tempfile.TemporaryDirectory() as d:
        f=pathlib.Path(d)/"chart.svg";f.write_text(v["svg"]);svg=ET.parse(f).getroot()
        assert svg.find("s:title",ns).text==a["title"] and len([r for r in svg.findall("s:rect",ns) if "data-bin" in r.attrib])==bins
        assert not any(x.tag.endswith("script") or "href" in x.attrib for x in svg.iter())
    n+=1
base={"title":"A","minimum":0,"maximum":6,"bins":3,"values":[]}
bad=[{**base,"bins":4},{**base,"bins":0},{**base,"title":"a\x00b"},{**base,"minimum":True},{**base,"values":[1.0]},{**base,"values":[False]},{**base,"values":[0]*4097}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refusals":len(bad)}))
