import pathlib,subprocess,sys,json,base64,hashlib,io,zipfile
from jsonschema import Draft202012Validator
from openpyxl import load_workbook
from docx import Document
from docx.oxml.ns import qn
root=pathlib.Path(__file__).resolve().parent;p=subprocess.Popen([sys.executable,str(root/'native_local_mcp.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);i=0
def rpc(m,a):
 global i;i+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':i,'method':m,'params':a})+'\n');p.stdin.flush();r=json.loads(p.stdout.readline());assert r['id']==i;return r
def call(n,a):return rpc('tools/call',{'name':n,'arguments':a})
def result(n,a):
 r=call(n,a);assert 'result' in r,r;x=json.loads(r['result']['content'][0]['text']);b=base64.b64decode(x['data_base64']);assert x['sha256']==hashlib.sha256(b).hexdigest() and x['bytes']==len(b)
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  assert z.testzip() is None and not any('externalLink' in n or 'vbaProject' in n for n in z.namelist())
  assert all(b'TargetMode="External"' not in z.read(n) for n in z.namelist() if n.endswith('.rels'))
 return x,b
try:
 assert 'result' in rpc('initialize',{'protocolVersion':'2025-11-25'});ts=rpc('tools/list',{})['result']['tools'];assert len(ts)==23 and len({x['name'] for x in ts})==23
 for t in ts:Draft202012Validator.check_schema(t['inputSchema'])
 W='pocket_native_workbook_chart';D='pocket_native_docx_table';a={'title':'Quarterly output','categories':['North','=literal','South'],'series':[{'name':'Count','values':[10,-3,0]},{'name':'Other','values':[4,2,9]}]}
 x,b=result(W,a);w=load_workbook(io.BytesIO(b));ws=w['Data'];assert ws['A3'].value=='=literal' and ws['A3'].data_type=='s' and ws['B3'].value==-3 and len(ws._charts)==1 and len(ws._charts[0].series)==2 and ws.freeze_panes=='B2';assert all(c.data_type!='f' for row in ws for c in row);w.close()
 single={'title':'One series','categories':['A','B'],'series':[{'name':'Net','values':[0.5,1000000000]}]}
 y,b2=result(W,single);w=load_workbook(io.BytesIO(b2));assert w.active['B2'].value==0.5 and len(w.active._charts[0].series)==1;w.close()
 d={'title':'Résumé of output','headers':['Group','Value'],'rows':[['North','10'],['日本語','=literal']]};z,b3=result(D,d);doc=Document(io.BytesIO(b3));assert doc.paragraphs[0].text==d['title'] and len(doc.tables)==1;tab=doc.tables[0];assert [[c.text for c in r.cells] for r in tab.rows]==[d['headers'],*d['rows']];assert tab.rows[0]._tr.xpath('./w:trPr/w:tblHeader') and tab.rows[0].cells[0]._tc.xpath('./w:tcPr/w:shd')
 d2={'title':'One column','headers':['Status'],'rows':[['Ready']]};q,b4=result(D,d2);assert Document(io.BytesIO(b4)).tables[0].cell(1,0).text=='Ready'
 bad=[(W,{**a,'categories':['A']}),(W,{**a,'series':[{'name':'bad','values':[1,2]}]}),(W,{**a,'series':[{'name':'bad','values':[True,2,3]}]}),(W,{**a,'series':[{'name':'bad','values':[1e12,2,3]}]}),(W,{**a,'series':[a['series'][0]]*2}),(W,{**a,'title':'X\x00Y'}),(W,{**a,'file':'bad.xlsx'}),(D,{**d,'rows':[['only one']]}),(D,{**d,'headers':['Same','Same']}),(D,{**d,'rows':[['A','B']]*61}),(D,{**d,'rows':[['A','B\x01']]}),(D,{**d,'url':'https://example.com'})]
 for n,k in bad:assert 'error' in call(n,k),(n,k)
 v=json.loads(call('pocket_execute',{'route':'math.summary','arguments':{'values':[1,3,5]},'mode':'execute'})['result']['content'][0]['text']);assert v['result']['mean']==3
 paths=['native_chart_w34.xlsx','native_single_chart_w34.xlsx','native_table_w34.docx','native_single_table_w34.docx']
 for name,blob in zip(paths,[b,b2,b3,b4]):pathlib.Path(name).write_bytes(blob)
 pathlib.Path('NATIVE_TABLE_CHART_W34.json').write_text(json.dumps({'count':len(ts),'actual_artifacts':[{k:v for k,v in a.items() if k!='data_base64'} for a in (x,y,z,q)],'refused':len(bad),'independent_reopen':'openpyxl + python-docx','scope':'local generated artifacts only'},indent=2));print('23 MCP methods; four editable native files independently reopened; 12 invalid requests refused, baseline math intact')
finally:p.stdin.close();p.wait(timeout=15);p.stdout.close()
