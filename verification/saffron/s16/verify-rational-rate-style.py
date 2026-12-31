"""Original static style specimen for exact #440 report, no browser claim."""
from pathlib import Path
import json,hashlib,sys,re
from decimal import Decimal as D,localcontext
from html.parser import HTMLParser
raw=Path(sys.argv[1]).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(raw)=="7c88fed8ddaa7c6d7e9888ab3e6aac77f1faca470989a60cdb0247dd6ea156be"
src=raw.decode("utf8")
css=""" 
:root{color-scheme:light dark;--bg:#F0F4F8;--card:#FFFFFF;--text:#17253A;--accent:#1B4F72;--rule:#45647A}
*{box-sizing:border-box}
body{margin:0;padding:clamp(0.75rem,3vw,2rem);background:var(--bg);color:var(--text);font-family:system-ui,sans-serif;font-size:1rem;line-height:1.6}
main{margin:0 auto;max-width:54rem;width:100%;min-width:0;padding:clamp(0.75rem,3vw,2rem);background:var(--card);border:1px solid var(--rule);border-radius:0.8rem}
h1,h2{color:var(--accent);line-height:1.25;margin-block:1rem 0.5rem;overflow-wrap:anywhere;white-space:pre-wrap}
h1{font-size:clamp(1.4rem,4vw,2rem)}
h2{font-size:1.19rem;border-bottom:1px solid var(--rule);padding-block-end:0.2rem}
p{margin:0.35rem 0;overflow-wrap:anywhere}
section{min-width:0;max-width:100%}
.line{margin:0.35rem 0}
@media(prefers-color-scheme:dark){:root{--bg:#101827;--card:#17263B;--text:#E8F0FA;--accent:#8DD8FF;--rule:#91ACC6}}
@media print{:root{--bg:#FFFFFF;--card:#FFFFFF;--text:#111111;--accent:#111111;--rule:#555555}body{padding:0}main{padding:0;border:0}}
"""
assert src.count("</style>")==1
out=src.replace("</style>",css+"</style>")
class Lines(HTMLParser):
    def __init__(self):super().__init__();self.content=[];self.line=None
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if "data-line" in a:self.line=[t,a["data-line"],""]
    def handle_data(self,s):
        if self.line is not None:self.line[2]+=s
    def handle_endtag(self,t):
        if self.line and t==self.line[0]:self.content.append(self.line);self.line=None
def lines(x):
    p=Lines();p.feed(x);return p.content
assert lines(src)==lines(out) and len(lines(out))==13
def lum(x):
    c=[D(int(x[i:i+2],16))/255 for i in (1,3,5)]
    g=[v/D("12.92") if v<=D("0.04045") else ((v+D(".055"))/D("1.055"))**D("2.4") for v in c]
    return sum(v*w for v,w in zip(g,map(D,(".2126",".7152",".0722"))))
pairs=[]
with localcontext() as ctx:
    ctx.prec=50
    for name,card,bg,txt,acc,rule in [("light","#FFFFFF","#F0F4F8","#17253A","#1B4F72","#45647A"),("dark","#17263B","#101827","#E8F0FA","#8DD8FF","#91ACC6"),("print","#FFFFFF","#FFFFFF","#111111","#111111","#555555")]:
        for role,f,b,minimum in [("body text",txt,bg,D("4.5")),("report text",txt,card,D("4.5")),("heading",acc,card,D("4.5")),("rule",rule,card,D("3"))]:
            lo,hi=sorted((lum(f),lum(b)))
            ratio=(hi+D(".05"))/(lo+D(".05"))
            assert ratio>=minimum
            pairs.append({"mode":name,"role":role,"fg":f,"bg":b,"ratio":str(ratio.quantize(D(".000001"))),"minimum":str(minimum)})
assert (lum("#17253A")+D(".05"))/(lum("#17253A")+D(".05"))==1
Path("rational-rate-styled.html").write_bytes(out.encode())
print(json.dumps({"schema":"saffron-rational-rate-static-style-v1","original_ref":"5857ad6cbd064ababb1d71886358c461d2c25ddd","original_sha256":sha(raw),"styled_sha256":sha(out.encode()),"css_sha256":sha(css.encode()),"lines_preserved":13,"wrong_same_color_ratio":"1","pairs":pairs,"grade":"source-only style and actual isolated Decimal arithmetic; no rendered accessibility, viewport or physical print verification","not_run":[320,375,768]},indent=2,sort_keys=True))
