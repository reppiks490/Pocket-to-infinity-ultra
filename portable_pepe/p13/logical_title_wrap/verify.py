import json,hashlib,random
from html.parser import HTMLParser
from logical_pages_html import render
class Reader(HTMLParser):
    def __init__(self):super().__init__();self.lines=[];self.active=None
    def handle_starttag(self,tag,attrs):
        assert tag not in ("script","iframe","img","link","object","embed")
        assert not any(k.startswith("on") or k in ("src","href") for k,v in attrs)
        a=dict(attrs)
        if a.get("class")=="line":self.active=[int(a["data-page"]),int(a["data-line"]),tag,""]
    def handle_data(self,s):
        if self.active:self.active[3]+=s
    def handle_endtag(self,tag):
        if self.active and self.active[2]==tag:self.lines.append(self.active);self.active=None
rng=random.Random(11);pos=neg=0
for _ in range(120):
    pages=[[f"Heading {i}"]+[rng.choice(["  ","<script>literal</script>","é😀 & \"quote\"",""]) for j in range(rng.randint(1,8))] for i in range(1,rng.randint(2,6))]
    receipt={"pages":pages,"heading_locations":[{"heading":p[0],"page":i,"line":1} for i,p in enumerate(pages,1)],"text":"\f".join("\n".join(p) for p in pages),"scope":"prewrapped logical lines; not physical print measurement"}
    r=render({"title":"Original <title>","receipt":receipt});reader=Reader();reader.feed(r["html"])
    assert reader.lines==[[i,j,"h2" if j==1 else "p",x] for i,p in enumerate(pages,1) for j,x in enumerate(p,1)]
    assert r["html_sha256"]==hashlib.sha256(r["html"].encode()).hexdigest()
    pos+=1
for patch in [{"text":"wrong"},{"heading_locations":[]},{"heading_locations":[{"heading":"wrong","page":1,"line":1}]},{"heading_locations":[{"heading":pages[0][0],"page":True,"line":1}]},{"scope":"physical print verified"},{"pages":[[]]}]:
    try:render({"title":"T","receipt":dict(receipt,**patch)})
    except ValueError:neg+=1
    else:raise AssertionError
print(json.dumps({"positive":pos,"refusals":neg,"seed":11}))
