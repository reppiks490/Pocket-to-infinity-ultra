import json,platform,base64,re
from document_ops import OPERATIONS
def luminance(hexcolor):
    x=[int(hexcolor[i:i+2],16)/255 for i in (1,3,5)]
    linear=[v/12.92 if v<=0.04045 else ((v+.055)/1.055)**2.4 for v in x]
    return sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))
def contrast(a,b):
    l1,l2=sorted([luminance(a),luminance(b)])
    return (l2+.05)/(l1+.05)
cases=[]
for i,(fg,bg,expected) in enumerate([('#000000','#ffffff',True),('#ffffff','#ffffff',False),('#777777','#ffffff',False),('#767676','#ffffff',True),('#1f3449','#ffffff',True),('#146b62','#ffffff',True),('#1f3449','#f2f6f8',True),('#146b62','#f2f6f8',True)]):
    ratio=contrast(fg,bg);actual=ratio>=4.5
    cases.append(dict(caseId=f'S16-{i}',foreground=fg,background=bg,ratio=ratio,expectedNormalTextAA=expected,actualNormalTextAA=actual,result='PASS' if expected==actual else 'FAIL'))
out=OPERATIONS['doc.web_table']({'title':'S16 contrast fixture','headers':['Label'],'rows':[['One'],['Two']]})
raw=base64.b64decode(out['file']['base64'],validate=True).decode('utf-8')
css=re.search(r'<style>(.*?)</style>',raw,re.S).group(1)
body=re.search(r'body\{([^}]*)\}',css).group(1)
observed={'explicitBodyText':bool(re.search(r'color:#1f3449',body)),'explicitBodyBackground':bool(re.search(r'(?:^|;)\s*background(?:-color)?\s*:',body)),'alternatingRowBackground':'#f2f6f8' in css,'overflowWrap':'overflow-wrap:anywhere' in css,'reducedMotionRule':'prefers-reduced-motion' in css,'hasAnimationDeclaration':bool(re.search(r'(?:animation|transition)\s*:',css))}
assert observed['explicitBodyText'] and observed['alternatingRowBackground']
# Contrast threshold is unrounded; a 1-decimal display would erase the #777 failure.
assert not contrast('#777777','#ffffff')>=4.5 and round(contrast('#777777','#ffffff'),1)==4.5
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',targetCommit='34fd8bfae81ca0920e88520ea5771e2483c74c80',targetBlob='74b01e5ee8423569306ef7664be66ecccd016dad',python=platform.python_version(),criterion='WCAG 2.2 SC 1.4.3 normal text AA 4.5:1, unrounded',reference='https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html',cases=cases,passCount=sum(x['result']=='PASS' for x in cases),failCount=sum(x['result']=='FAIL' for x in cases),sourceObservations=observed,limitations='White background is hypothetical; body background unspecified. Static generated CSS only; no rendered contrast, zoom, focus, accessible names or accessibility conformance claimed.',roundingCountercontrol=True),indent=2))
if any(x['result']=='FAIL' for x in cases):raise SystemExit(1)
