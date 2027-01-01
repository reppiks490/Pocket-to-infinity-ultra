"""Source-specific WCAG-style relative luminance checks, not rendering certification."""
from pathlib import Path
import hashlib,json,math
def lum(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return math.fsum(w*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for w,v in zip((.2126,.7152,.0722),c))
def ratio(a,b):
    x,y=sorted((lum(a),lum(b)))
    return (y+.05)/(x+.05)
def main():
    files={"example.html":"da8a86f85e0e69fa347142d7ff8575501551c0e875d3d9ab3efabaf1308b7077","example.svg":"5691540f2c3f7426b4166e6b0ce2de5f9292d302dc0f82800389d1c539dc0de3"}
    for f,h in files.items():
        assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
    h=Path("example.html").read_text();s=Path("example.svg").read_text()
    for x in ["tabindex=\"0\"","focus-visible","overflow:auto","overflow-wrap:anywhere","min(12rem,100%)","initial-scale=1"]:
        assert x in h
    for x in ['role="img"','aria-labelledby','<desc','<circle ','data-status="point"','fill="#ffffff" stroke="#146044"','subpixel intervals are labeled and not points','complete status unknown']:
        assert x in s
    tests=[("html body","17263a","ffffff",4.5),("html card/table text","17263a","f2f6fa",4.5),("html warning","8b2938","ffffff",4.5),("html border white","506275","ffffff",3),("html border card","506275","f2f6fa",3),("html focus","164c99","ffffff",3),("svg text","17263a","ffffff",4.5),("svg closed marker","146044","f2f6fa",3),("svg open marker outline white","146044","ffffff",3),("svg singleton diamond","164c99","f2f6fa",3),("svg singleton open border","164c99","ffffff",3),("svg panel border","506275","ffffff",3),("svg panel border versus fill","506275","f2f6fa",3)]

    cases=[]
    for name,a,b,lim in tests:
        assert ('#'+a in h or '#'+a in s) and ('#'+b in h or '#'+b in s or b=="ffffff")
        r=ratio(a,b);assert r>=lim
        cases.append(dict(case=name,foreground=a,background=b,minimum=lim,ratio=round(r,6),passed=True))
    negatives=[("pale-on-track","d7e0e8","f2f6fa",3),("muted-text","9aabbc","ffffff",4.5)]
    for name,a,b,lim in negatives:
        r=ratio(a,b);assert r<lim
        cases.append(dict(case=name,foreground=a,background=b,minimum=lim,ratio=round(r,6),expected_refusal=True))
    assert ratio("000000","ffffff")==21
    return dict(source_sha256=files,cases=cases,passing_pairs=len(tests),negative_controls=len(negatives),checks="Static source color tokens, focus and overflow declaration and open/closed marker distinction and nonpoint/subpixel warning. Browser, screen reader, keyboard behavior, actual reflow, Office, native: NOT_RUN.")
if __name__=="__main__": print(json.dumps(main(),indent=2,sort_keys=True))
