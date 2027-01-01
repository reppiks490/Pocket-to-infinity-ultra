"""Shared-axis mathematical label preimage display, not a physical measurement."""
import html,json,sys
from fractions import Fraction as F
from label_csv import export,read_rows
def e(v):return html.escape(str(v),quote=True)
def floor(v):return v.numerator//v.denominator
def render(obj):
 rows=read_rows(export(obj));s={r['id']:r['detail'] for r in rows if r['kind']=='summary'};rs=[r for r in rows if r['kind']=='record']
 observed=[r for r in rs if r['state']=='observed'];lo=min((F(r['lower']) for r in observed),default=F(0));hi=max((F(r['upper']) for r in observed),default=F(1));span=hi-lo or F(1)
 h=140+36*(len(rs)+1);parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="810" height="{h}" viewBox="0 0 810 {h}" role="img" aria-labelledby="title desc"><title id="title">Rounded-label mathematical compatibility</title><desc id="desc">Abstract exact rational bounds use one normalized scale, endpoints quantized down to pixels. Open/hollow circle excludes; closed circle includes; diamond is a mathematical singleton; subpixel intervals are labeled and not points. Empty or unknown has no range. See exact ledger and titles. No actual original is inferred.</desc><rect width="810" height="{h}" fill="#ffffff"/><g font-family="system-ui,sans-serif" font-size="14" fill="#17263a"><text x="12" y="22" font-weight="bold">Rounded-label mathematical compatibility</text><text x="12" y="45">Common normalized scale • open = excluded; filled = included</text><text x="12" y="66">Diamond: mathematical singleton; exact bounds in titles and ledger</text>',f'<text x="12" y="88">Observed {s["observed"]}/{s["declared"]}; observed set {e(s["observed_status"])}; complete status {e(s["complete_status"])}</text>']
 def px(v):return 178+floor((F(v)-lo)*390/span)
 def draw(label,y,status,a,b,lc,hc,title,color):
  parts.append(f'<g data-status="{e(status)}"><title>{e(title)}</title><text x="12" y="{y+5}">{e(label)}</text><rect x="165" y="{y-11}" width="416" height="22" fill="#f2f6fa" stroke="#506275"/>')
  if status not in ('interval','point'):
   parts.append(f'<text x="595" y="{y+5}">{e(status)}</text>')
  else:
   x,z=px(a),px(b)
   if status=='point':
    parts.append(f'<path d="M{x} {y-6} L{x+6} {y} L{x} {y+6} L{x-6} {y} Z" fill="{color}"/><text x="595" y="{y+5}">singleton</text>')
   elif x==z:
    parts.append(f'<rect x="{x-2}" y="{y-5}" width="4" height="10" fill="{color}"/><text x="595" y="{y+5}">subpixel interval</text>')
   else:
    parts.append(f'<path d="M{x} {y} H{z}" stroke="{color}" stroke-width="2"/>')
    for v,closed in ((x,lc),(z,hc)):
     parts.append(f'<circle cx="{v}" cy="{y}" r="4" fill="{color if closed else "#ffffff"}" stroke="{color}" stroke-width="2"/>')
  parts.append('</g>')
 for i,r in enumerate(rs):
  status='interval' if r['state']=='observed' else r['state']
  draw('Report '+str(i+1),120+36*i,status,r['lower'],r['upper'],r['lower_closed'],r['upper_closed'],f'{r["id"]}: {r["state"]}; {r["display"]}; lower {r["lower"]} closed {r["lower_closed"]}; upper {r["upper"]} closed {r["upper_closed"]}', '#146044')
 draw('Observed set',120+36*len(rs),s['observed_status'],s['observed_lower'],s['observed_upper'],s['observed_lower_closed'],s['observed_upper_closed'],f'Observed {s["observed_status"]}; complete {s["complete_status"]}; limiting lower {s["observed_lower"]}, upper {s["observed_upper"]}; mathematical set only','#164c99')
 return ''.join(parts)+'</g></svg>\n'
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  sys.stdout.write(render(json.loads(b)))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
