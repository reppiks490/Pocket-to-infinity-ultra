import json,pathlib
from pocket_executor import Executor
e=Executor(); assert len(e.routes)==805,len(e.routes)
cases=[]
def ck(route,a,want=None,status='EXECUTED'):
 r=e.run(route,a,'execute');assert r['status']==status,r
 if want is not None:
  for k,v in want.items(): assert r['result'][k]==v,(k,r)
 if status=='REFUSED':assert r['attempted']==False
 cases.append({'route':route,'arguments':a,'status':status,'result':r.get('result')})
W='text.whitespace_audit'; L='doc.markdown_list_inventory'
ck(W,{'text':'a  \r\n\tfoo\nlast  \r','limit':2},{'line_endings':{'crlf':1,'cr':1,'lf':1},'mixed_line_endings':True,'total_lines':4,'issue_count':3,'issues':[{'line':1,'trailing_ascii_whitespace':2,'tabs':0},{'line':2,'trailing_ascii_whitespace':0,'tabs':1}],'truncated':True})
ck(W,{'text':'😀\u00a0\u2028','limit':1},{'issue_count':0,'mixed_line_endings':False})
ck(W,{'text':'a \u2028','limit':1},{'issue_count':0})
ck(W,{'text':'\t\t\r\n','limit':100},{'issue_count':1,'issues':[{'line':1,'trailing_ascii_whitespace':2,'tabs':2}]})
ck(W,{'text':'','limit':1},{'total_lines':1,'issue_count':0})
ck(L,{'text':'- First\n  2. Second\n~~~\n- hidden\n~~~\n  * Third\n    - outside\n> - quote','limit':2},{'count':3,'items':[{'line':1,'indent':0,'marker':'-','kind':'unordered','text':'First'},{'line':2,'indent':2,'marker':'2.','kind':'ordered','text':'Second'}],'truncated':True})
ck(L,{'text':'000000001) yes\r2) no?\r\n- \t\n+ 😀\n```\n- hidden','limit':5},{'count':3,'items':[{'line':1,'indent':0,'marker':'000000001)','kind':'ordered','text':'yes'},{'line':2,'indent':0,'marker':'2)','kind':'ordered','text':'no?'},{'line':4,'indent':0,'marker':'+','kind':'unordered','text':'😀'}]})
ck(L,{'text':'### heading\nnot a list\n1234567890. too long','limit':1},{'count':0})
for route in (W,L):
 for args in ({'text':'a','limit':0},{'text':'a','limit':True},{'text':'a','limit':101},{'text':'a','limit':1,'extra':'a'},{'text':'a\0','limit':1},{'text':'😀'*8001,'limit':1}):ck(route,args,status='REFUSED')
pathlib.Path('COMPUTE_W13_PY.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False));print(len(cases),'actual Python calls;',sum(c['status']=='EXECUTED' for c in cases),'executed')
