"""Independent static matrix tile bounds/status controls."""
import hashlib,json,csv,io
from pathlib import Path
from fractions import Fraction as F
from xml.etree import ElementTree as ET
PINS={'matrix_report.py':'070b7dd2b6aec318173313c4f1082e556d45d43e82578fa3f24ec16dda4b7c47','matrix_csv.py':'92ec2104d6be75e41ee5ecc49ff5fa8bb6cd607f3811c3277a7bc5a391539207'}
def check(raw,n,m,codes):
 root=ET.fromstring(raw);w,h=map(int,root.attrib['viewBox'].split()[2:]);assert w==640 and h==48+42*n
 gs=[g for g in root if 'data-cell'in g.attrib];assert len(gs)==n*m
 for k,g in enumerate(gs):
  i,j=divmod(k,m);code=codes[k];assert g.attrib=={'data-cell':f'{i},{j}','data-code':code};r,t=g[1],g[2];x,y,ww,hh=[int(r.attrib[z])for z in ('x','y','width','height')]
  assert (x,y,ww,hh)==(16+76*j,32+42*i,68,34) and x+ww<=w and y+hh<=h
  assert t.text==f'{i+1},{j+1} {code}' and g[0].text.startswith(f'Row {i+1}, col {j+1}:')
 return len(gs)
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from matrix_report import preview
 from matrix_csv import export
 def svg(d):return preview(list(csv.reader(io.StringIO(export(d),newline=''))))
 total=0
 for n in range(1,9):
  for m in range(1,9):
   d={'columns':m,'rows':[{str(j):'0'for j in range(m)}for i in range(n)],'row_targets':['0']*n,'column_targets':['0']*m}
   total+=check(svg(d),n,m,['=']*(n*m))
   d['rows'][0].pop('0');total+=check(svg(d),n,m,['?']+['R']*(n*m-1))
 d={'columns':2,'rows':[{'0':'1/2','1':'1/2'},{'0':'1/2','1':'0'}],'row_targets':['1','1'],'column_targets':['1','1']};raw=svg(d);total+=check(raw,2,2,['-','+','+','='])
 bad={'columns':2,'rows':[{'0':'1/2','1':'0'},{'0':'0','1':'1/2'}],'row_targets':['1','0'],'column_targets':['0','1']};total+=check(svg(bad),2,2,['R']*4)
 try:check(raw.replace('width="68"','width="80"',1),2,2,['-','+','+','='])
 except AssertionError:pass
 else:raise AssertionError('altered width not detected')
 print(json.dumps(dict(cases=130,tiles=total,altered_detected=True,scope='static SVG XML geometry and labels only; no rendered/physical claim'),sort_keys=True,indent=2))
if __name__=='__main__':main()
