"""Static discrete window coverage grid: no numeric magnitude or time axis."""
import html,json,sys
from diff_csv import export,read_rows
def e(v):return html.escape(str(v),quote=True)
def render(obj):
 rows=read_rows(export(obj));levels=[r for r in rows if r['kind']=='level'];cells=[r for r in rows if r['kind']=='cell']
 n=levels[0]['declared'];h=140+26*len(levels);w=max(680,184+13*n)
 parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc"><title id="title">Forward difference coverage grid</title><desc id="desc">Columns are source window start indices, rows are difference orders. Solid green square with dot means known and same display; outlined blue diamond means known with different rounding paths; X means unavailable. Blank area outside declared window count is not a cell. No magnitude or physical time axis.</desc><rect width="{w}" height="{h}" fill="#ffffff"/><g font-family="system-ui,sans-serif" font-size="13" fill="#17263a"><text x="12" y="22" font-weight="bold">Forward difference coverage — abstract indices</text><text x="12" y="44">Dot: known/same display; diamond: known/different; X: unavailable</text><text x="12" y="66">Rows: order; columns: start index; blank beyond declared windows is not data.</text><text x="12" y="92">Order / known</text>']
 for i in range(0,n,8):parts.append(f'<text x="{170+13*i}" y="92">{i}</text>')
 for lv in levels:
  j=lv['order'];y=108+26*j
  parts.append(f'<text x="12" y="{y+10}">{j}: {lv["known"]}/{lv["declared"]}</text>')
  for c in (r for r in cells if r['order']==j):
   x=170+13*c['start'];state='unavailable' if c['exact'] is None else 'changed' if c['different_display'] else 'same'
   title=e(f'Order {j}; {c["start"]}..{c["end"]}; {c["start_id"]}–{c["end_id"]}; {state}; exact {c["exact"]}; early {c["rounded_inputs_first"]}; late {c["rounded_exact"]}')
   parts.append(f'<g data-state="{state}"><title>{title}</title><rect x="{x}" y="{y}" width="11" height="11" fill="#f2f6fa" stroke="#506275"/>')
   if state=='unavailable':parts.append(f'<path d="M{x+2} {y+2} L{x+9} {y+9} M{x+9} {y+2} L{x+2} {y+9}" stroke="#8b2938" stroke-width="2"/>')
   elif state=='changed':parts.append(f'<path d="M{x+5.5} {y+1} L{x+10} {y+5.5} L{x+5.5} {y+10} L{x+1} {y+5.5} Z" fill="none" stroke="#164c99" stroke-width="2"/>')
   else:parts.append(f'<circle cx="{x+5.5}" cy="{y+5.5}" r="3.4" fill="#146044"/>')
   parts.append('</g>')
 return ''.join(parts)+'</g></svg>\n'
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  sys.stdout.write(render(json.loads(b)))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
