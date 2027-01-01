"""Calculate solid sRGB contrast and generate original editable SVG. No supplied markup."""
import math,re,base64
def color(c):
 if type(c)is not str or not re.fullmatch('#[0-9a-fA-F]{6}',c):raise ValueError('hex color required')
 return c.lower()
def lum(c):
 vals=[int(c[i:i+2],16)/255 for i in (1,3,5)]
 return sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for k,v in zip((.2126,.7152,.0722),vals))
def ratio(a,b):
 x,y=sorted([lum(a),lum(b)]);return (y+.05)/(x+.05)
def sheet(a):
 if type(a)is not dict or set(a)!={'foregrounds','backgrounds'}:raise ValueError('fields')
 fs=a['foregrounds'];bs=a['backgrounds']
 if type(fs)is not list or type(bs)is not list or not 1<=len(fs)<=6 or not 1<=len(bs)<=6:raise ValueError('bounds')
 fs=[color(x) for x in fs];bs=[color(x) for x in bs]
 if len(set(fs))!=len(fs) or len(set(bs))!=len(bs):raise ValueError('duplicates')
 w=740;h=100+82*len(bs);cw=640//len(fs);out=[]
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><title>Text contrast matrix</title><rect width="{w}" height="{h}" fill="#111827"/><text x="20" y="30" fill="#ffffff" font-size="22">Text contrast matrix</text>'
 for i,f in enumerate(fs):
  svg+=f'<text x="{100+i*cw}" y="55" fill="#dbe7f5" font-size="12">{f}</text>'
 for j,b in enumerate(bs):
  y=70+j*82;svg+=f'<text x="20" y="{y+28}" fill="#ffffff" font-size="11">{b}</text>'
  for i,f in enumerate(fs):
   x=100+i*cw;r=ratio(f,b);p=r>=4.5;label='AA' if p else 'FAIL';q=math.floor(r*1000+.5)/1000
   out.append({'foreground':f,'background':b,'ratio':q,'normal_aa':p,'large_aa':r>=3,'normal_aaa':r>=7})
   # Sample text intentionally shows the measured contrast. Separate white status ensures readability.
   svg+=f'<rect x="{x}" y="{y}" width="{cw-5}" height="46" fill="{b}"/><text x="{x+8}" y="{y+29}" fill="{f}" font-size="17">Aa</text><text x="{x+3}" y="{y+65}" fill="#ffffff" font-size="12">{q:.3f}:1 {label}</text>'
 raw=(svg+'</svg>').encode()
 return {'pairs':out,'width':w,'height':h,'svg_base64':base64.b64encode(raw).decode(),'scope':'SOLID_TEXT_COLOR_CONTRAST_NOT_OVERALL_WCAG_CONFORMANCE'}
