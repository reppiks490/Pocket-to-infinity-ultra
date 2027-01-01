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
    files={"example.html":"890b7cae15263cd315ca9afa09951ed944191c399775e155c0cb7d1777f117a4","example.svg":"9feba97fceaec94a9a4cfb13666dab6dc661337f77b94b8c6566c98d22ee192f"}
    for f,h in files.items():
        assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
    h=Path("example.html").read_text();s=Path("example.svg").read_text()
    for x in ["tabindex=\"0\"","focus-visible","overflow:auto","overflow-wrap:anywhere","min(12rem,100%)","initial-scale=1"]:
        assert x in h
    for x in ['role="img"','aria-labelledby','<desc','<circle ','data-state="changed"','data-state="unavailable"','blank beyond declared windows is not data']:
        assert x in s
    tests=[("html body","17263a","ffffff",4.5),("html card/table text","17263a","f2f6fa",4.5),("html warning","8b2938","ffffff",4.5),("html border white","506275","ffffff",3),("html border card","506275","f2f6fa",3),("html focus","164c99","ffffff",3),("svg text","17263a","ffffff",4.5),("svg known dot","146044","f2f6fa",3),("svg changed diamond","164c99","f2f6fa",3),("svg unavailable X","8b2938","f2f6fa",3),("svg cell boundary","506275","ffffff",3),("svg cell border versus fill","506275","f2f6fa",3)]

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
    return dict(source_sha256=files,cases=cases,passing_pairs=len(tests),negative_controls=len(negatives),checks="Static source color tokens, focus and overflow declaration and distinct SVG shapes and blank-outside-data warning. Browser, screen reader, keyboard behavior, actual reflow, Office, native: NOT_RUN.")
if __name__=="__main__": print(json.dumps(main(),indent=2,sort_keys=True))
