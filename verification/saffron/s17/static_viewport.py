import base64,hashlib,json,re,platform
from document_ops import OPERATIONS
from fractions import Fraction as F
def artifact(title,headers,rows):
    a=OPERATIONS['doc.web_table']({'title':title,'headers':headers,'rows':rows})
    raw=base64.b64decode(a['file']['base64']);assert hashlib.sha256(raw).hexdigest()==a['sha256'];return raw.decode(),a['sha256']
small=artifact('Mobile table',['Item','Count'],[['Café',4],['LongLabel'*6,2]])
wide=artifact('Wide table',[f'Col{i+1}' for i in range(24)],[[f'Text{i+1}' for i in range(24)]])
css=re.search(r'<style>(.*?)</style>',wide[0],re.S).group(1)
assert 'font:16px/1.5 system-ui' in css and 'td,th{padding:.6em' in css and 'main{overflow-wrap:anywhere}' in css
assert 'table{width:100%;border-collapse:collapse}' in css
rows=[]
for name,(html,digest),cols in [('small',small,2),('wide',wide,24)]:
    for width in (320,375,768):
        # Horizontal cell padding alone: assumption computed inherited font size is 16px or 32px.
        for font in (16,32):
            pad=F(6,5)*font*cols
            rows.append(dict(caseId=f'S17-{name}-{width}-{font}',viewport=width,assumedFontPx=font,columns=cols,artifactSha=digest,paddingLowerBoundPx=float(pad),boundExceedsViewport=pad>width,renderStatus='NOT_RUN',scope='source-derived cell padding lower bound, not measured scroll width'))
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',targetCommit='34fd8bfae81ca0920e88520ea5771e2483c74c80',targetBlob='74b01e5ee8423569306ef7664be66ecccd016dad',python=platform.python_version(),scope='actual generated source + static lower-bound calculations, rendered behavior not run',renderBlocker='installed chromium wrapper references missing /usr/lib/chromium/chromium; Playwright Chromium/Firefox/WebKit executables absent; no installs',cases=rows,sourceChecks=['viewport meta present','cell padding .6em per side','table width 100%','overflow-wrap:anywhere on main'],limitations='Fonts/layout/user-agent details need rendered checks; no screen-reader focus or touch target claim. S14 contain ratios separate; S16 background unspecified. A 24-column table with 16px font has 460.8px horizontal padding lower bound, so source-derived overflow risk at 320 and 375px.'),indent=2))
