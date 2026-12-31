import base64,hashlib,json,platform
from document_ops import OPERATIONS
from playwright.sync_api import sync_playwright
def artifact(title,headers,rows):
    a=OPERATIONS['doc.web_table']({'title':title,'headers':headers,'rows':rows})
    raw=base64.b64decode(a['file']['base64']);assert hashlib.sha256(raw).hexdigest()==a['sha256'];return raw.decode(),a['sha256']
small=artifact('Mobile table',['Item','Count'],[['Café',4],['LongLabel'*6,2]])
wide=artifact('Wide table',[f'Col{i+1}' for i in range(24)],[[f'Text{i+1}' for i in range(24)]])
cases=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
    version=browser.version
    for name,(doc,digest) in [('small',small),('wide',wide)]:
        for width in [320,375,768]:
            context=browser.new_context(viewport={'width':width,'height':800},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce')
            context.route('**/*',lambda route:route.abort())
            page=context.new_page()
            page.set_content(doc,wait_until='domcontentloaded')
            def measure():
                return page.evaluate("""() => ({innerWidth:innerWidth,scrollWidth:document.documentElement.scrollWidth,bodyFont:getComputedStyle(document.body).fontSize,tableWidth:document.querySelector('table').getBoundingClientRect().width,viewport:document.querySelector('meta[name=viewport]').content,interactive:document.querySelectorAll('button,a[href],input,select,textarea,[tabindex]').length,reducedMotion:matchMedia('(prefers-reduced-motion:reduce)').matches})""")
            actual=measure()
            page.evaluate("document.body.style.fontSize='32px'") # deliberately enlarged text; not browser zoom.
            enlarged=measure()
            cases.append(dict(caseId=f'S17-{name}-{width}',artifactSha=digest,viewportWidth=width,normal=actual,enlargedText=enlarged,normalOverflow=actual['scrollWidth']>actual['innerWidth'],enlargedOverflow=enlarged['scrollWidth']>enlarged['innerWidth'],result='MEASURED',focusAndTouch='not applicable to static table; no interactive elements' if actual['interactive']==0 else 'not tested'))
            context.close()
    browser.close()
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',targetCommit='34fd8bfae81ca0920e88520ea5771e2483c74c80',targetBlob='74b01e5ee8423569306ef7664be66ecccd016dad',scope='generated local HTML Chromium rendering, offline/no deployment',python=platform.python_version(),browser=version,cases=cases,normalOverflowCount=sum(x['normalOverflow'] for x in cases),enlargedOverflowCount=sum(x['enlargedOverflow'] for x in cases),limitations='Six cases only; text enlargement by test CSS is not browser zoom. No full accessibility, app or iOS-device claim.'),indent=2))
