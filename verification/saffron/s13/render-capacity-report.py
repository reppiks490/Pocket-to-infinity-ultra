"""Create an inert capacity report specimen from the exact S12 two receipts."""
import hashlib,html,json,pathlib,sys
from html.parser import HTMLParser
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
def sha(b):return hashlib.sha256(b).hexdigest()
def read(name,h):
    b=(root/name).read_bytes();assert sha(b)==h;return json.loads(b)
example=read("example.expected.json","7e6205a395e2641faa6a4d6bb3625f68708ae7277c0574fb31749f18898f4310")
large=read("composition.json","4b22a09b1fc959ef1e83a458cb888072fb5e46b4388f5fcaf50b222baaea2893")["checks"]
items=[("Horizon days",example["horizon_days"],large["horizon"]),("Covered days",example["covered_days"],large["covered_days"]),("Overlap days",example["overlap_days"],large["overlap_days"]),("Assignment-days",example["assignment_days"],large["assignment_days"]),("Peak simultaneous",example["peak_active"],large["peak_active"]),("Average all days",example["average_active_all"],large["average_all"]),("Average covered days",example["average_active_covered"],large["average_covered"])]
def esc(x):return html.escape(str(x),quote=True)
rows="".join(f'<tr><th scope="row">{esc(k)}</th><td>{esc(a)}</td><td>{esc(b)}</td></tr>' for k,a,b in items)
page='''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Coverage capacity worksheet</title>
<style>
:root{color-scheme:light dark;--bg:#f5f7fa;--paper:#fff;--ink:#14253b;--muted:#41566b;--line:#c6d2dc;--accent:#12536a}
@media(prefers-color-scheme:dark){:root{--bg:#101a29;--paper:#172637;--ink:#f1f5f9;--muted:#b8cad8;--line:#42586a;--accent:#9bd9ed}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:1rem/1.55 system-ui,sans-serif}
main{max-width:52rem;margin:auto;padding:1rem}article{background:var(--paper);border:1px solid var(--line);padding:clamp(.75rem,3vw,2rem);border-radius:1rem}
h1,h2,td,th,p,code{overflow-wrap:anywhere}h1{font-size:clamp(1.5rem,4vw,2.4rem);line-height:1.2}h2{font-size:1.25rem;color:var(--accent)}
p{color:var(--muted)}table{width:100%;border-collapse:collapse;table-layout:fixed}caption{text-align:left;font-weight:700;margin-bottom:.5rem}
td,th{text-align:left;border-bottom:1px solid var(--line);padding:.5rem .25rem;vertical-align:top}th:first-child{width:45%}
@media print{:root{--bg:#fff;--paper:#fff;--ink:#000;--muted:#333;--line:#999;--accent:#000}article{border:0;padding:0}}
</style></head><body><main><article><p>POCKET · Saffron · offline synthetic evidence</p><h1>Coverage capacity worksheet</h1><p>Two exact examples. Assignment-days count simultaneous assignments separately; covered days count their union.</p><h2>Daily coverage and activity</h2><table><caption>Source-qualified example comparison</caption><thead><tr><th scope="col">Metric</th><th scope="col">4-day</th><th scope="col">64-span</th></tr></thead><tbody>'''+rows+'''</tbody></table><h2>Evidence and limitations</h2><p>Four-day example is a direct worksheet output. 64-span is an independently checked, fixed producer-to-CSV-to-worksheet replay. Civil-date counts only, not hours, workdays, staffing capacity or source authentication. No rendered viewport, print or installed-host proof.</p><p>Source: Saffron PR #457, exact revision <code>35854ccb91b52f17de057d15e2d43975b4a7aab9</code>.</p></article></main></body></html>
'''
class Reader(HTMLParser):
    def __init__(self):super().__init__();self.cells=[];self.active=False;self.buf=[];self.tags=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append(tag)
        if tag in ("td","th"):self.active=True;self.buf=[]
    def handle_data(self,s):
        if self.active:self.buf.append(s)
    def handle_endtag(self,tag):
        if tag in ("td","th"):self.cells.append("".join(self.buf));self.active=False
p=Reader();p.feed(page)
expected=["Metric","4-day","64-span"]+[str(v) for row in items for v in row]
assert p.cells==expected and "script" not in p.tags and "iframe" not in p.tags
assert str(large["assignment_days"])!=str(large["covered_days"])
out.write_bytes(page.encode("utf8"))
print(json.dumps({"source_ref":"35854ccb91b52f17de057d15e2d43975b4a7aab9","source_sha256":["7e6205a395e2641faa6a4d6bb3625f68708ae7277c0574fb31749f18898f4310","4b22a09b1fc959ef1e83a458cb888072fb5e46b4388f5fcaf50b222baaea2893"],"exact_cell_text":p.cells,"html_sha256":sha(page.encode("utf8")),"no_scripts":True,"grade":"actual static HTML generation and text parsing, rendered viewport/print NOT RUN"},sort_keys=True,indent=2))
