import sys,pathlib,subprocess,json,base64
p=pathlib.Path(__file__).resolve().parent
root=p.parent
proc=subprocess.Popen([sys.executable,"-S",str(p/'native_local_mcp.py')],cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
i=0
def req(m,a):
 global i
 i+=1;proc.stdin.write(json.dumps({'jsonrpc':'2.0','id':i,'method':m,'params':a})+'\n');proc.stdin.flush();r=json.loads(proc.stdout.readline());assert r['id']==i;return r
def call(n,a):return req('tools/call',{'name':n,'arguments':a})
def value(r):return json.loads(r['result']['content'][0]['text'])
try:
 assert len(req('tools/list',{})['result']['tools'])==15
 m=value(call('pocket_native_skill',{'host':'superpowers','operation':'list'}))
 assert len(m['entries'])==15 and m['license_receipt']['license']=='MIT'
 s=value(call('pocket_native_skill',{'host':'superpowers','name':'verification-before-completion'}))
 assert s['source_sha256']==next(x['source_sha256'] for x in m['entries'] if x['requested']=='verification-before-completion')
 assert 'error' in call('pocket_native_skill',{'host':'other','operation':'list'})
 src=root.parent/'reviewed-candidates'/'media-w6'
 for kind in ('bmp','flac'):
  b=(src/f'fixture.{kind}').read_bytes();v=value(call('pocket_native_media',{'kind':kind,'data_base64':base64.b64encode(b).decode()}));assert v['metadata']['streams'][0]['codec_name']==kind
 assert 'error' in call('pocket_native_media',{'kind':'bmp','data_base64':'anVuaw=='})
 samples=json.load(open(root/'galaxy/examples.json'))
 for name in ('text.line_diff','text.word_frequency','doc.markdown_checklist','text.line_extract','doc.markdown_fence_inventory','design.heatmap','design.stacked_progress'):
  r=value(call('pocket_execute',{'route':name,'mode':'execute','arguments':samples[name]}));assert r['status']=='EXECUTED',r
 assert req('ping',{})['result']=={}
 print('15 methods, 2 native media calls, pinned skill list and retrieval, 7 new integrated local route calls, 2 refusals, ping')
finally:proc.stdin.close();proc.wait(timeout=10);proc.stdout.close()
