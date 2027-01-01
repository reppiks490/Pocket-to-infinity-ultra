import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==805
cases=[];D='text.line_deduplicate';L='text.line_length_audit';Q='doc.markdown_blockquote_inventory'
def check(route,a,want=None,status='EXECUTED'):
 r=e.run(route,a,'execute');assert r['status']==status,r
 if want is not None:
  for k,v in want.items():assert r['result'][k]==v,(k,r)
 if status=='REFUSED':assert not r['attempted']
 cases.append({'route':route,'arguments':a,'status':status,'result':r.get('result')})
check(D,{'text':'a\r\nb\ra\nA\n'},{'text':'a\nb\nA\n','unique_lines':4,'duplicates':[{'line':3,'first_line':1}]})
check(D,{'text':'\n\n'},{'text':'','unique_lines':1,'duplicates':[{'line':2,'first_line':1},{'line':3,'first_line':1}]})
check(D,{'text':'é\né\né'},{'unique_lines':2,'duplicates':[{'line':3,'first_line':1}]})
check(D,{'text':'a\n'*1001},status='REFUSED');check(D,{'text':'a','extra':True},status='REFUSED')
check(L,{'text':'😀\nabc\n12345','max_length':2,'limit':1},{'longest':5,'violations':[{'line':2,'length':3}],'violation_count':2,'truncated':True})
check(L,{'text':'\r\n','max_length':1,'limit':10},{'total_lines':2,'longest':0,'violation_count':0})
check(L,{'text':'é','max_length':1,'limit':2},{'longest':2,'violation_count':1})
for n in [0,4001,True,1.5]:check(L,{'text':'a','max_length':n,'limit':5},status='REFUSED')
check(L,{'text':'a','max_length':2,'limit':101},status='REFUSED')
check(Q,{'text':'> Quote\r\n> > Nested\nText\n~~~\n> not quote\n~~~\n  > Last'},{'blocks':[{'start_line':1,'end_line':2,'text':'Quote\n> Nested'},{'start_line':7,'end_line':7,'text':'Last'}],'count':2})
check(Q,{'text':'>\n>\tHi\n    > indented'},{'blocks':[{'start_line':1,'end_line':2,'text':'\nHi'}]})
check(Q,{'text':'```\n> ignored'},{'count':0})
check(Q,{'text':'> a\n\n'*201},status='REFUSED');check(Q,{'text':'a\0'},status='REFUSED')
pathlib.Path('COMPUTE_W12_PY.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False));print(len(cases),'actual Python calls;',sum(x['status']=='EXECUTED' for x in cases),'executed')
