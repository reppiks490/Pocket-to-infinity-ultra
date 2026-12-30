"""Bounded 16-bit PCM metrics. FFmpeg decodes only independently validated canonical WAV."""
import base64,hashlib,os,pathlib,shutil,struct,subprocess,tempfile
MAX=100000

def decode(encoded):
 if not isinstance(encoded,str) or not 1<=len(encoded)<=MAX:raise ValueError('base64 bounds')
 raw=base64.b64decode(encoded,validate=True)
 # Only canonical PCM RIFF, no arbitrary chunks or metadata sent to native decoder.
 if len(raw)<46 or raw[:4]!=b'RIFF' or raw[8:16]!=b'WAVEfmt ' or raw[36:40]!=b'data':raise ValueError('PCM container')
 size,fmt_size=struct.unpack_from('<I',raw,4)[0],struct.unpack_from('<I',raw,16)[0]
 codec,ch,sr,byte_rate,align,bits=struct.unpack_from('<HHIIHH',raw,20);data_size=struct.unpack_from('<I',raw,40)[0]
 if size!=len(raw)-8 or fmt_size!=16 or codec!=1 or ch not in (1,2) or sr not in (8000,16000,22050,44100,48000) or bits!=16 or align!=2*ch or byte_rate!=sr*align or data_size!=len(raw)-44 or data_size%align or not 1<=data_size//align<=sr*5:raise ValueError('PCM shape')
 frames=raw[44:];exe=shutil.which('ffmpeg')
 if not exe:raise RuntimeError('FFmpeg unavailable')
 with tempfile.TemporaryDirectory(prefix='pocket-pcm-metrics-') as t:
  p=pathlib.Path(t)/'input.wav';p.write_bytes(raw);env={'PATH':os.path.dirname(exe)+os.pathsep+os.defpath,'HOME':t,'LANG':'C'}
  cmd=[exe,'-nostdin','-hide_banner','-loglevel','error','-threads','1','-protocol_whitelist','file,pipe','-f','wav','-i',str(p),'-map','0:a:0','-map_metadata','-1','-f','s16le','-c:a','pcm_s16le','pipe:1']
  decoded=subprocess.run(cmd,capture_output=True,check=True,timeout=12,env=env).stdout
  version=subprocess.run([exe,'-version'],capture_output=True,text=True,check=True,timeout=8,env=env).stdout.splitlines()[0]
 if decoded!=frames:raise ValueError('Decoded PCM mismatch')
 return ch,sr,data_size//align,list(struct.unpack('<'+'h'*(len(decoded)//2),decoded)),hashlib.sha256(decoded).hexdigest(),hashlib.sha256(raw).hexdigest(),version

def audit(a):
 if not isinstance(a,dict) or set(a)!={'wav_base64'}:raise ValueError('fields')
 ch,sr,n,s,pcm,h,ver=decode(a['wav_base64']);stats=[]
 for i in range(ch):
  q=s[i::ch];stats.append({'channel':i,'minimum':min(q),'maximum':max(q),'sum':sum(q),'sum_squares':sum(x*x for x in q),'zero_samples':sum(x==0 for x in q),'full_scale_samples':sum(x in (-32768,32767) for x in q)})
 return {'engine':ver,'channels':ch,'sample_rate':sr,'frames':n,'channel_metrics':stats,'pcm_sha256':pcm,'file_sha256':h,'scope':'EXACT_PCM_SAMPLE_METRICS_NOT_PERCEPTUAL_LOUDNESS'}
def compare(a):
 if not isinstance(a,dict) or set(a)!={'left_wav_base64','right_wav_base64'}:raise ValueError('fields')
 ch,sr,n,s,pcm,h,ver=decode(a['left_wav_base64']);ch2,sr2,n2,r,pcm2,h2,ver2=decode(a['right_wav_base64'])
 if (ch,sr,n,ver)!=(ch2,sr2,n2,ver2):raise ValueError('PCM layouts differ')
 stats=[];changed=0
 for i in range(ch):
  d=[abs(x-y) for x,y in zip(s[i::ch],r[i::ch])];count=sum(x!=0 for x in d);changed+=count;stats.append({'channel':i,'different_samples':count,'absolute_error_sum':sum(d),'max_absolute_error':max(d)})
 return {'engine':ver,'channels':ch,'sample_rate':sr,'frames':n,'channel_differences':stats,'different_samples':changed,'pcm_identical':pcm==pcm2,'file_identical':h==h2,'scope':'SAMPLE_ALIGNED_EXACT_PCM_NOT_PERCEPTUAL_OR_MUSIC_RECOGNITION'}
