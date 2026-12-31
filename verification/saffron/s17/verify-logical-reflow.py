"""Static reflow risk fixture for merged logical-page HTML (no browser)."""
import hashlib,json,platform
from html.parser import HTMLParser
from pathlib import Path
from logical_pages_html import render
PIN="21f7b5b450ee22be96581dc6aa7cf3e9d50664a1"
class Markup(HTMLParser):
    def __init__(self):
        super().__init__();self.viewport=False;self.in_style=False;self.styles=[];self.current=None;self.lines=[];self.controls=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="meta" and a.get("name")=="viewport":self.viewport=True
        if tag=="style":self.in_style=True
        if tag in ("h2","p") and "data-line" in a:self.current={"tag":tag,"page":a["data-page"],"line":a["data-line"],"text":""}
        if tag in ("button","input","select","textarea","a"):self.controls.append(tag)
    def handle_data(self,data):
        if self.in_style:self.styles.append(data)
        if self.current is not None:self.current["text"]+=data
    def handle_endtag(self,tag):
        if tag=="style":self.in_style=False
        if self.current and self.current["tag"]==tag:self.lines.append(self.current);self.current=None
def req(body):
    pages=[["Heading",body]]
    return dict(title="Static reflow fixture",receipt=dict(pages=pages,heading_locations=[dict(heading="Heading",page=1,line=1)],text="\n".join(pages[0]),scope="prewrapped logical lines; not physical print measurement"))
cases=[]
def check(name,body,expected):
    x=req(body)
    try:
        y=render(x);p=Markup();p.feed(y["html"]);style="".join(p.styles)
        actual=dict(viewport=p.viewport,pre_wrap="white-space:pre-wrap" in style,forced_word_wrap=any(k in style for k in ("overflow-wrap","word-break")),interactive_controls=p.controls,body=p.lines[1]["text"],line_count=y["line_count"])
        assert hashlib.sha256(y["html"].encode()).hexdigest()==y["html_sha256"]
    except ValueError as e:actual=str(e)
    assert actual==expected,(name,actual,expected)
    cases.append(dict(id=name,input=x,expected=expected,actual=actual,status="refused_as_expected" if isinstance(expected,str) else "pass"))
base=dict(viewport=False,pre_wrap=True,forced_word_wrap=False,interactive_controls=[],line_count=2)
short="Short line with break opportunities."
long="W"*240
check("ordinary-line",short,{**base,"body":short})
check("maximum-unbroken-line",long,{**base,"body":long})
check("overlimit-line","W"*241,"invalid line")
# Hypothesis, not actual font metrics: at 8 CSS px average width, 240 chars need 1920 px.
matrix=[dict(viewport_css_px=w,conditional_unbroken_width_css_px=1920,conditional_fit=False,rendered_status="not_run",focus="no_interactive_controls_in_this_fixture",text_scale="not_run") for w in (320,375,768)]
assert all(x["conditional_unbroken_width_css_px"]>x["viewport_css_px"] for x in matrix)
# Counterexample to the inference that source pre-wrap guarantees breaking long words.
assert cases[1]["actual"]["body"]==long and not cases[1]["actual"]["forced_word_wrap"]
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/p13/logical_pages_html/logical_pages_html.py",source_sha256=hashlib.sha256(Path("logical_pages_html.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control=dict(incorrect_assumption="pre-wrap guarantees break inside long unbroken token",detected=True),matrix=matrix,limitations="HTML parser and static CSS source only; conditional illustrative width uses assumed 8px average, not observed glyph dimensions. No actual 320/375/768 rendering, overflow, zoom, keyboard, screen-reader or physical print measurements."),sort_keys=True,indent=2))
