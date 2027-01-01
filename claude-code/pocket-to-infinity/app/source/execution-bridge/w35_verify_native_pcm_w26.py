import base64,io,json,pathlib,struct,subprocess,sys,wave
from jsonschema import Draft202012Validator
root=pathlib.Path(__file__).resolve().parent;p=subprocess.Popen([sys.executable,str(root/'native_local_mcp.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);i=0
def rpc(m,params=None):
 global i;i+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':i,'method':m,'params':params or {}})+'\n');p.stdin.flush();r=json.loads(p.stdout.readline());assert r['id']==i;return r
def run(name,a):
 r=rpc('tools/call',{'name':name,'arguments':a});return None if 'error' in r or r['result'].get('isError') else json.loads(r['result']['content'][0]['text'])
def encode(samples,ch=1,rate=8000):
 b=io.BytesIO()
 with wave.open(b,'wb') as w:w.setnchannels(ch);w.setsampwidth(2);w.setframerate(rate);w.writeframes(struct.pack('<'+'h'*len(samples),*samples))
 return base64.b64encode(b.getvalue()).decode()
A='pocket_native_pcm_audit';C='pocket_native_pcm_compare';a=encode([0,-32768,32767,1]);b=encode([0,-32768,32766,1]);stereo=encode([0,5,10,-5,-10,0],2);changed=encode([0,5,10,-4,-10,0],2)
try:
 assert 'result' in rpc('initialize',{'protocolVersion':'2025-11-25'});tools=rpc('tools/list')['result']['tools'];assert len(tools)==23 and len({x['name'] for x in tools})==23
 for t in tools:Draft202012Validator.check_schema(t['inputSchema'])
 r=run(A,{'wav_base64':a});assert r and 'ffmpeg' in r['engine'];assert r['channel_metrics']==[{'channel':0,'minimum':-32768,'maximum':32767,'sum':0,'sum_squares':2147418114,'zero_samples':1,'full_scale_samples':2}]
 s=run(A,{'wav_base64':stereo});assert s['channel_metrics'][0]['sum_squares']==200 and s['channel_metrics'][1]['sum_squares']==50
 x=run(C,{'left_wav_base64':a,'right_wav_base64':a});assert x['pcm_identical'] and x['file_identical'] and x['different_samples']==0
 y=run(C,{'left_wav_base64':a,'right_wav_base64':b});assert y['different_samples']==1 and y['channel_differences'][0]['max_absolute_error']==1 and not y['pcm_identical']
 z=run(C,{'left_wav_base64':stereo,'right_wav_base64':changed});assert z['channel_differences'][0]['different_samples']==0 and z['channel_differences'][1]['absolute_error_sum']==1
 bad=[(A,{'wav_base64':'bad!'}),(A,{'wav_base64':base64.b64encode(base64.b64decode(a)+b'extra').decode()}),(A,{'wav_base64':base64.b64encode(base64.b64decode(a)[:-1]).decode()}),(A,{'wav_base64':encode([1],rate=12345)}),(A,{'wav_base64':a,'path':'/tmp/x'}),(A,{'wav_base64':'A'*100004}),(C,{'left_wav_base64':a,'right_wav_base64':stereo}),(C,{'left_wav_base64':a,'right_wav_base64':encode([0,1])}),(C,{'left_wav_base64':a,'right_wav_base64':encode([0,1,2,3],rate=16000)})]
 for name,args in bad:assert run(name,args) is None,(name,args)
 assert run('pocket_execute',{'route':'math.summary','arguments':{'values':[1,2,3]},'mode':'execute'})['status']=='EXECUTED'
 pathlib.Path('NATIVE_PCM_W26.json').write_text(json.dumps({'native_tool_count':len(tools),'mono_metrics':r,'stereo_metrics':s,'identical':x,'single_sample':y,'stereo_difference':z,'refused':len(bad)},indent=2));print('23 methods, 5 actual native PCM operations, 9 refusals, all schemas valid')
finally:p.stdin.close();p.wait(timeout=15);p.stdout.close()
