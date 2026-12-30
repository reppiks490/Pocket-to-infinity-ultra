"""Native local editable chart workbook and Word table report. Structured in-memory inputs only."""
import io,math,base64,hashlib
def text(v,cap):
 if not isinstance(v,str) or not 1<=len(v)<=cap or any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in v):raise ValueError('literal text')
 return v
def keys(a,expected):
 if not isinstance(a,dict) or set(a)!=set(expected):raise ValueError('fields')
def artifact(raw,mime,engine,summary):
 if not 0<len(raw)<=250000:raise ValueError('artifact size')
 return {'engine':engine,'mime':mime,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'data_base64':base64.b64encode(raw).decode('ascii'),**summary}
def workbook_chart(a):
 keys(a,['title','categories','series']);title=text(a['title'],60);cats=a['categories'];series=a['series']
 if not isinstance(cats,list) or not 2<=len(cats)<=30 or not isinstance(series,list) or not 1<=len(series)<=4:raise ValueError('shape')
 cats=[text(c,40) for c in cats]
 from openpyxl import Workbook
 from openpyxl.chart import BarChart,Reference
 from openpyxl.styles import Font,PatternFill
 import openpyxl
 names=[];vals=[]
 for s in series:
  keys(s,['name','values']);n=text(s['name'],30);v=s['values']
  if n in names or not isinstance(v,list) or len(v)!=len(cats) or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1000000000 for x in v):raise ValueError('series')
  names.append(n);vals.append(v)
 w=Workbook();ws=w.active;ws.title='Data'
 def literal(row,col,value):
  c=ws.cell(row,col,value);c.data_type='s';return c
 for j,n in enumerate(['Category',*names],1):
  c=literal(1,j,n);c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='234363')
 for i,c in enumerate(cats,2):
  literal(i,1,c)
  for j,v in enumerate(vals,2):ws.cell(i,j,v[i-2])
 ws.freeze_panes='B2';ws.column_dimensions['A'].width=26
 chart=BarChart();chart.type='col';chart.title=title;chart.y_axis.title='Value';chart.x_axis.title='Category'
 chart.add_data(Reference(ws,min_col=2,max_col=1+len(names),min_row=1,max_row=1+len(cats)),titles_from_data=True)
 chart.set_categories(Reference(ws,min_col=1,min_row=2,max_row=1+len(cats)));chart.width=18;chart.height=10;ws.add_chart(chart,'G2')
 out=io.BytesIO();w.save(out);w.close()
 return artifact(out.getvalue(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','openpyxl '+openpyxl.__version__,{'title':title,'categories':len(cats),'series':len(names),'scope':'EDITABLE_DATA_AND_NATIVE_CHART_NO_FORMULAS_OR_EXTERNAL_LINKS'})
def docx_table(a):
 keys(a,['title','headers','rows']);title=text(a['title'],80);h=a['headers'];rows=a['rows']
 if not isinstance(h,list) or not 1<=len(h)<=8 or not isinstance(rows,list) or not 1<=len(rows)<=60:raise ValueError('shape')
 h=[text(v,40) for v in h]
 if len(set(h))!=len(h):raise ValueError('duplicate headers')
 for r in rows:
  if not isinstance(r,list) or len(r)!=len(h):raise ValueError('ragged')
  for v in r:text(v,120)
 from docx import Document
 from docx.shared import RGBColor
 from docx.oxml import OxmlElement
 from docx.oxml.ns import qn
 import docx
 d=Document();d.add_heading(title,0);tab=d.add_table(rows=1,cols=len(h));tab.style='Table Grid'
 trPr=tab.rows[0]._tr.get_or_add_trPr();repeat=OxmlElement('w:tblHeader');trPr.append(repeat)
 for c,v in zip(tab.rows[0].cells,h):
  p=c.paragraphs[0];run=p.add_run(v);run.bold=True;run.font.color.rgb=RGBColor(255,255,255)
  shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'234363');c._tc.get_or_add_tcPr().append(shade)
 for r in rows:
  for c,v in zip(tab.add_row().cells,r):c.text=v
 out=io.BytesIO();d.save(out)
 return artifact(out.getvalue(),'application/vnd.openxmlformats-officedocument.wordprocessingml.document','python-docx '+docx.__version__,{'title':title,'row_count':len(rows),'column_count':len(h),'scope':'EDITABLE_LITERAL_WORD_TABLE_REPEAT_HEADER_NO_EXTERNAL_LINKS'})
