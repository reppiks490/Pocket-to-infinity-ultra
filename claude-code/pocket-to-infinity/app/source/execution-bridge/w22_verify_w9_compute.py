import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==805
cases=[];S='doc.markdown_section_extract';H='doc.markdown_heading_audit';C='text.line_context'
def check(route,a,want=None,status='EXECUTED'):
 r=e.run(route,a,'execute')
 assert r['status']==status,r
 if want is not None:
  for k,v in want.items():assert r['result'][k]==v,(k,r)
 if status=='REFUSED':assert r['attempted'] is False
 cases.append({'route':route,'arguments':a,'status':status,'result':r.get('result')})
d='# A\r\nBody\r\n## Child\r\n~~~\r\n# fake\r\n~~~\r\n# End'
check(S,{'text':d,'heading_line':1},{'end_line':6,'text':'# A\nBody\n## Child\n~~~\n# fake\n~~~'})
check(S,{'text':d,'heading_line':3},{'end_line':6})
check(S,{'text':'# A\ntext\n# B\n', 'heading_line':3},{'end_line':4,'text':'# B\n'})
check(S,{'text':'## X ###\nbody','heading_line':1.0},{'heading':{'line':1,'level':2,'title':'X'}})
for l in [0,2,5,99,True,1.5]:check(S,{'text':d,'heading_line':l},status='REFUSED')
check(H,{'text':'## A\n#### C\n##\n~~~\n##### fake\n~~~'},{'headings':3,'issue_count':3})
check(H,{'text':'# A\n## B\n### C'},{'issue_count':0})
check(H,{'text':'~~~\n# fake'},{'headings':0,'issue_count':0})
check(H,{'text':'# A\u2028B'},{'headings':1})
check(H,{'text':('# A\n'*501)},status='REFUSED')
check(H,{'text':'# A','extra':1},status='REFUSED')
check(C,{'text':'a\nmatch\nb\nmatch\nc\ne\nf','needle':'match','radius':1,'limit':10},{'match_lines':[2,4],'windows':[{'start_line':1,'end_line':5,'text':'a\nmatch\nb\nmatch\nc'}]})
check(C,{'text':'a\na\na','needle':'a','radius':0,'limit':1},{'total_matches':3,'truncated':True,'match_lines':[1]})
check(C,{'text':'x\nX','needle':'X','radius':0.0,'limit':1.0},{'match_lines':[2]})
check(C,{'text':'abc','needle':'z','radius':5,'limit':50},{'windows':[],'total_matches':0})
for k,v in [('needle',''),('needle','\n'),('radius',6),('radius',True),('limit',0),('limit',51)]:
 a={'text':'abc','needle':'a','radius':1,'limit':5};a[k]=v;check(C,a,status='REFUSED')
pathlib.Path('COMPUTE_W9_PY.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False))
print(len(cases),'actual portable route calls;',sum(x['status']=='EXECUTED' for x in cases),'executed')
