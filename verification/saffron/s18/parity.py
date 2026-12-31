import json,hashlib,platform,math
from meridian_sensor_ops import OPERATIONS as mops
from transform_ops import OPERATIONS as tops
def read(path):
    b=open(path,'rb').read()
    return json.loads(b),hashlib.sha256(b).hexdigest()
s01,h01=read('s01.json');s10,h10=read('s10.json')
assert h01=='02b82674da519d1eb42bfeb19fd628c68deb11cb10c1866b7b077a819734688e'
assert h10=='8858799164258bf92e0a5a6b9d3a63efba009ab7a52e7e651fc0514794d8f386'
cases=[]
for c in s01['rows']:
    half=[0.]+[1e6]*511;values=half+half;values[512]=c['p']
    py=mops['sensor.allan']({'values':values,'sampleRate':1})['levels'][-1]['deviation']
    js=c['observed'];expected=c['expected'];tol=1e-10
    cases.append(dict(caseId=c['caseId'],family='Allan deviation',expected=expected,python=py,javascript=js,hostMatch=math.isclose(py,js,rel_tol=1e-12,abs_tol=1e-15),pythonAbsoluteError=abs(py-expected),javascriptAbsoluteError=abs(js-expected),withinExistingAbsoluteTolerance=max(abs(py-expected),abs(js-expected))<=tol,nonzeroRetainedBoth=py!=0 and js!=0))
for c in s10['cases']:
    a=c['args'];cid=c['caseId'];expected=c['expected'];js=c['actual']
    try:
        v=tops[c['route']](a)
        if cid in ('unicode-code-point-ascending','unicode-code-point-descending','normalization-distinct-exact'):py=v['source_indices']
        elif cid in ('bidi-plaintext-preservation','ZWJ-grapheme-not-split'):py=[r[0] for r in v['table']['rows']]
        elif cid=='400-supplementary-codepoints-allowed':py=v['row_count']
        else: py=v
    except ValueError as e:py={'refused':str(e)}
    cases.append(dict(caseId=cid,family='Unicode table',expected=expected,python=py,javascript=js,hostMatch=py==js,expectedMatch=py==expected and js==expected))
assert any(c.get('nonzeroRetainedBoth') is False for c in cases) # host agreement does not establish small-signal fidelity
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',python=platform.python_version(),javascriptFromReceipts='v24.24.0',sourcePins={'meridianPython':'11d38a9568b4a4f63df75a8af23bee67620e5c3e/0884a11f580db1bf8666936c0daf25f01f316389','meridianJavaScript':'984c723f39c75d13384b725b7fa137ade50141d9/369bba14304d8bc855f05873cfcbda8d44cb818f','transformsPython':'69ca61a43e267439fd10e0c803a3908a2ca6eb5f/11c75c0eade0bfd8fb536732b2e9228624a47be2','transformsJavaScript':'c82e38d9b5b976b38fca0665f783cb708780a651/4864fb288f6e99c8bd9609c85c42ba9108af8c00'},receiptSHA256={'s01':h01,'s10':h10},caseCount=len(cases),hostMatches=sum(c['hostMatch'] for c in cases),hostMismatches=sum(not c['hostMatch'] for c in cases),s07='NOT_RUN: reference timezone fixture lacks identified matching target; no browser or native MCP claim',cases=cases),indent=2))
if any(not c['hostMatch'] for c in cases):raise SystemExit(1)
