import base64,hashlib,io,json,pathlib,statistics,subprocess,sys,time,wave,zlib,struct
from fractions import Fraction
from datetime import date,timedelta
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).resolve().parents[3]/"portable_pepe/native_data/native_data.py")]
def run(name,inp,mode,refuse=False):
 args={"json_text":json.dumps(inp,ensure_ascii=False,separators=(",",":"))}
 t=time.perf_counter()
 if mode=="cli":
  p=subprocess.run(base+["call",name],input=json.dumps(args),text=True,capture_output=True,timeout=15)
  if refuse:assert p.returncode and not p.stdout;return None,time.perf_counter()-t
  assert not p.returncode,p.stderr;r=json.loads(p.stdout)
 else:
  p=subprocess.run(base+["mcp"],input=json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":name,"arguments":args}})+"\n",text=True,capture_output=True,check=True,timeout=15)
  r=json.loads(p.stdout)
  if refuse:assert r["error"]["code"]==-32602;return None,time.perf_counter()-t
  r=json.loads(r["result"]["content"][0]["text"])
 return r,time.perf_counter()-t
def canonical(r):return hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
def binary(r):
 b=base64.b64decode(r["base64"],validate=True);assert len(b)==r["bytes"] and hashlib.sha256(b).hexdigest()==r["sha256"];return b
N="math.euclidean_norm_diagnostic";C="data.compact_civil_coverage_receipt";P="design.literal_rgba_png";W="media.original_silent_pcm_wav";D="project.civil_date_coverage"
start=date(2024,1,1);spans=[{"id":f"span-{i:02d}-α","start":(start+timedelta(days=i)).isoformat(),"end":(start+timedelta(days=i+100)).isoformat()} for i in range(64)]
coverage={"start":"2024-01-01","end":"2024-12-31","spans":spans}
pixels=[f"#{i%256:02X}{(i*17)%256:02X}{(i*29)%256:02X}{(i*7)%256:02X}" for i in range(1024)]
norm={"values":["1e300","1e-300"]*16,"relative_squared_tolerance":"1e-15"}
tests=[];times={};refusals=0
for mode in ["cli","stdio"]:
 times[mode]=[];digest=[]
 def check(op,inp,validator):
  r,elapsed=run(op,inp,mode);validator(r);times[mode].append(elapsed);digest.append(canonical(r));return r
 def normcheck(r):
  assert Fraction(r["exact_squared_norm"])==sum(Fraction(v)**2 for v in norm["values"]);assert r["naive"]["status"]=="nonfinite result" and r["stable"]["within_tolerance"]
 def daycheck(r):
  daily=[sum(x["start"]<=str(start+timedelta(days=i))<x["end"] for x in spans) for i in range((date(2024,12,31)-start).days)]
  assert (r["days"],r["covered_days"],r["overlap_days"],r["uncovered_days"])==(len(daily),sum(x>0 for x in daily),sum(x>1 for x in daily),sum(x==0 for x in daily))
 def pngcheck(r):
  b=binary(r);assert b[:8]==b"\x89PNG\r\n\x1a\n";i=8;chunks=[]
  while i<len(b):
   n=struct.unpack(">I",b[i:i+4])[0];k=b[i+4:i+8];d=b[i+8:i+8+n];assert zlib.crc32(k+d)&0xffffffff==struct.unpack(">I",b[i+8+n:i+12+n])[0];chunks.append((k,d));i+=n+12
  assert [k for k,d in chunks]==[b"IHDR",b"IDAT",b"IEND"]
  raw=bytes.fromhex("".join(p[1:] for p in pixels));assert zlib.decompress(chunks[1][1])==b"".join(b"\0"+raw[128*i:128*(i+1)] for i in range(32))
 def wavcheck(r):
  b=binary(r)
  with wave.open(io.BytesIO(b),"rb") as a:
   assert (a.getframerate(),a.getnchannels(),a.getsampwidth(),a.getnframes())==(48000,2,2,48000);assert a.readframes(48000)==b"\0"*192000
 check(N,norm,normcheck)
 d=check(D,coverage,daycheck)
 def compcheck(r):
  raw=r["compact_json"].encode();assert json.loads(raw)==d and len(raw)==r["bytes"] and hashlib.sha256(raw).hexdigest()==r["sha256"]
 check(C,d,compcheck)
 check(P,{"width":32,"height":32,"pixels":pixels},pngcheck)
 check(W,{"sample_rate":48000,"channels":2,"sample_width":2,"frames":48000},wavcheck)
 check(N,{"values":["3","4"],"relative_squared_tolerance":"0"},lambda r: (r["exact_squared_norm"]=="25" and r["stable"]["value"]==5) or (_ for _ in ()).throw(AssertionError()))
 tests.append(digest)
 for op,x in [(N,{"values":["1e301"],"relative_squared_tolerance":"0"}),(C,dict(d,covered_days=True)),(P,{"width":33,"height":1,"pixels":["#00000000"]*33}),(W,{"sample_rate":48000,"channels":2,"sample_width":2,"frames":48001})]:
  run(op,x,mode,True);refusals+=1
assert tests[0]==tests[1]
result={"native_commit":"3a650a33e34d05c11e7819d69acf3226076d7bb5","source_files":69,"method_count":57,"positive_fresh_process_calls":12,"expected_refusals":refusals,"cases":["32-value analytic norm","64-span daily-reference coverage","typed receipt compaction","1024 original pixel PNG","48000-frame stereo silent WAV","3-4-5 exact norm"],"exact_cli_stdio_receipts":tests[0],"cold_median_ms":{k:round(statistics.median(v)*1000,2) for k,v in times.items()},"scope":"Fixed local synthetic workload only; no external model or installed host; no live app claims."}
print(json.dumps(result))
