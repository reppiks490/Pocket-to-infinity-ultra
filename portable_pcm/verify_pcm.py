"""Exact numerical checks on tiny nonmusical PCM fixtures, no recording or playback."""
import base64,hashlib,io,json,pathlib,struct,subprocess,sys,tempfile,wave
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_pcm'
A='pocket_native_pcm_audit';C='pocket_native_pcm_compare'
def fixture(samples,ch=1,rate=8000):
    b=io.BytesIO()
    with wave.open(b,'wb') as w:
        w.setnchannels(ch);w.setsampwidth(2);w.setframerate(rate);w.writeframes(struct.pack('<'+'h'*len(samples),*samples))
    return base64.b64encode(b.getvalue()).decode()
def replace(raw,offset,value):
    b=bytearray(base64.b64decode(raw));b[offset:offset+len(value)]=value;return base64.b64encode(b).decode()
def verify(unified=False):
    entry=ROOT/'portable_unified/unified.py' if unified else HERE/'native_pcm.py'
    with tempfile.TemporaryDirectory(prefix='pocket-pcm-qa-') as tmp:
        p=subprocess.Popen([sys.executable,'-I','-B',str(entry),'mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        seq=0;positive=0;refusals=0
        def rpc(m,a):
            nonlocal seq;seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':m,'params':a})+'\n');p.stdin.flush()
            r=json.loads(p.stdout.readline());assert r['id']==seq;return r
        def call(n,a):return rpc('tools/call',{'name':n,'arguments':a})
        def good(n,a):
            nonlocal positive
            r=call(n,a);assert 'result' in r and not r['result'].get('isError'),(n,r);positive+=1
            return json.loads(r['result']['content'][0]['text'])
        def bad(n,a):
            nonlocal refusals
            assert 'error' in call(n,a),(n,a);refusals+=1
        try:
            assert 'result' in rpc('initialize',{'protocolVersion':'2025-11-25'})
            names=rpc('tools/list',{})['result']['tools'];expected=json.loads((HERE/'manifest.json').read_text())
            assert [r for r in names if r['name'] in {A,C}]==expected
            a=fixture([0,-32768,32767,1]);b=fixture([0,-32768,32766,1]);s=fixture([0,5,10,-5,-10,0],2);t=fixture([0,5,10,-4,-10,0],2)
            x=good(A,{'wav_base64':a});assert x['channel_metrics']==[{'channel':0,'minimum':-32768,'maximum':32767,'sum':0,'sum_squares':2147418114,'zero_samples':1,'full_scale_samples':2}]
            assert x['pcm_sha256']==hashlib.sha256(base64.b64decode(a)[44:]).hexdigest() and x['file_sha256']==hashlib.sha256(base64.b64decode(a)).hexdigest()
            assert x['channels']==1 and x['frames']==4 and x['sample_rate']==8000 and 'ffmpeg' in x['engine']
            y=good(A,{'wav_base64':s});assert y['channel_metrics'][0]['sum_squares']==200 and y['channel_metrics'][1]['sum_squares']==50 and y['frames']==3
            for left,right,diff in [(a,a,0),(a,b,1),(s,t,1)]:
                q=good(C,{'left_wav_base64':left,'right_wav_base64':right});assert q['different_samples']==diff and q['pcm_identical']==(diff==0) and q['file_identical']==(diff==0)
                assert sum(v['absolute_error_sum'] for v in q['channel_differences'])==diff
            for rate in (16000,22050,44100,48000):
                q=good(A,{'wav_base64':fixture([0],rate=rate)});assert q['sample_rate']==rate and q['frames']==1 and q['channel_metrics'][0]['zero_samples']==1
            extreme=good(C,{'left_wav_base64':fixture([-32768]),'right_wav_base64':fixture([32767])});assert extreme['channel_differences'][0]['max_absolute_error']==65535
            for value in ['bad!',base64.b64encode(base64.b64decode(a)+b'extra').decode(),base64.b64encode(base64.b64decode(a)[:-1]).decode(),fixture([1],rate=12345),'A'*100004,replace(a,20,b'\x03\x00'),replace(a,34,b'\x08\x00'),replace(a,36,b'LIST'),replace(a,32,b'\x04\x00'),replace(a,28,b'\x00\x00\x00\x00'),fixture([],rate=8000)]:
                bad(A,{'wav_base64':value})
            bad(A,{'wav_base64':a,'path':'ignored'});bad(A,{})
            for right in (s,fixture([0,1]),fixture([0,1,2,3],rate=16000)):
                bad(C,{'left_wav_base64':a,'right_wav_base64':right})
            bad(C,{'left_wav_base64':a});bad(C,[])
            assert rpc('ping',{})['result']=={}
            return {'entrypoints':2,'actual_positive':positive,'refusals':refusals,'exact_fixture_checks':positive,'scope':'Canonical WAV signed-16 sample metrics, synthetic nonmusical values only'}
        finally:p.stdin.close();p.wait(timeout=20);p.stdout.close();p.stderr.close()
if __name__=='__main__':
    print(json.dumps(verify('--unified' in sys.argv),indent=2))
