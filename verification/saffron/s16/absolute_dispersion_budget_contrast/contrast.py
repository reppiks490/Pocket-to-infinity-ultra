"""Fixed static style evidence; does not certify actual accessibility."""
import json,hashlib,re
from pathlib import Path
from xml.etree import ElementTree as E
def lum(c):
    v=[int(c[i:i+2],16)/255 for i in (1,3,5)]
    return sum(w*(x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),v))
def ratio(a,b):
    x,y=sorted([lum(a),lum(b)])
    return (y+.05)/(x+.05)
def check():
    h=Path('expected.html').read_bytes();s=Path('expected.svg').read_bytes()
    assert hashlib.sha256(h).hexdigest()=='6182ab5cbd925b805024cb8e0b13f072489d206263ec435ef01ed5c676978c50'
    assert hashlib.sha256(s).hexdigest()=='6b02175b4e5a2e979a263def7cb9e2f81257962522d89679d726df9787884e1f'
    text=h.decode();root=E.fromstring(s)
    assert 'background:#F8FAFC;color:#172033' in text and 'background:#FFFFFF;color:#172033' in text
    assert 'background:#115E59;color:#FFFFFF' in text and 'color:#115E59;font-weight:bold' in text
    assert 'overflow-wrap:anywhere' in text and 'width=device-width' in text and 'overflow-x:auto' in text and 'outline:3px solid #115E59' in text and text.count('tabindex="0"')==2
    n={'s':'http://www.w3.org/2000/svg'}
    assert root.find('s:rect',n).get('fill')=='#F8FAFC'
    assert root.find('s:g',n).get('fill')=='#172033'
    for group in root.findall('.//s:g/s:g',n):
        rectangles=group.findall('s:rect',n)
        assert rectangles[0].get('fill')=='#FFFFFF' and rectangles[0].get('stroke')=='#475569'
        if len(rectangles)==2:assert rectangles[1].get('fill')==('#334155' if group.get('data-label').endswith(' original') else '#115E59')
    pairs=[('body/SVG labels','#172033','#F8FAFC',4.5),('table','#172033','#FFFFFF',4.5),('heading','#115E59','#F8FAFC',4.5),('header','#FFFFFF','#115E59',4.5),('candidate bar fill','#115E59','#FFFFFF',3),('original bar fill','#334155','#FFFFFF',3),('focus outline','#115E59','#F8FAFC',3),('outline vs white','#475569','#FFFFFF',3),('outline vs canvas','#475569','#F8FAFC',3)]
    records=[dict(label=k,foreground=a,background=b,ratio=round(ratio(a,b),6),threshold=t,passed=ratio(a,b)>=t) for k,a,b,t in pairs]
    assert all(x['passed'] for x in records)
    assert abs(ratio('#000000','#FFFFFF')-21)<1e-12 and ratio('#EEEEEE','#FFFFFF')<4.5 and ratio('#FFFFFF','#FFFFFF')==1
    return dict(records=records,controls=3,scope='Static specified sRGB pairs only, not measured reflow, accessible font size, user agent, SVG rendering or physical accessibility.')
if __name__=='__main__':print(json.dumps(check(),indent=2,sort_keys=True))
