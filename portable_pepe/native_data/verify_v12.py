"""Actual fixed-tool CLI and stdio arithmetic, receipt and original binary artifact checks."""
import base64,hashlib,io,json,pathlib,struct,subprocess,sys,wave,zlib
from fractions import Fraction
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
N="math.euclidean_norm_diagnostic";C="data.compact_civil_coverage_receipt";P="design.literal_rgba_png";W="media.original_silent_pcm_wav";D="project.civil_date_coverage"
def call(name,args,mode,refused=False):
    if mode=="cli":
        r=subprocess.run(BASE+["call",name],input=json.dumps(args),text=True,capture_output=True,timeout=10)
        if refused:
            assert r.returncode!=0 and not r.stdout
            return
        assert r.returncode==0,r.stderr
        return json.loads(r.stdout)
    q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":args}}]
    r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,check=True,timeout=10)
    i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="36.0.0"
    if refused:
        assert z["error"]["code"]==-32602
        return
    return json.loads(z["result"]["content"][0]["text"])
def arg(x):return {"json_text":json.dumps(x,ensure_ascii=False,separators=(",",":"))}
def read_binary(r,mime):
    b=base64.b64decode(r["base64"],validate=True)
    assert r["mime_type"]==mime and r["bytes"]==len(b) and hashlib.sha256(b).hexdigest()==r["sha256"]
    return b
def png_check(b,w,h,pixels):
    assert b[:8]==b"\x89PNG\r\n\x1a\n"
    i=8; chunks=[]
    while i<len(b):
        n=struct.unpack(">I",b[i:i+4])[0];kind=b[i+4:i+8];data=b[i+8:i+8+n]
        assert zlib.crc32(kind+data)&0xffffffff==struct.unpack(">I",b[i+8+n:i+12+n])[0]
        chunks.append((kind,data));i+=12+n
    assert i==len(b) and [k for k,_ in chunks]==[b"IHDR",b"IDAT",b"IEND"]
    assert struct.unpack(">IIBBBBB",chunks[0][1])==(w,h,8,6,0,0,0)
    raw=bytes.fromhex("".join(p[1:] for p in pixels))
    assert zlib.decompress(chunks[1][1])==b"".join(b"\0"+raw[i*w*4:(i+1)*w*4] for i in range(h))
def wav_check(b,r,c,s,f):
    with wave.open(io.BytesIO(b),"rb") as a:
        assert (a.getframerate(),a.getnchannels(),a.getsampwidth(),a.getnframes())==(r,c,s,f)
        assert a.readframes(f)==(b"\x80" if s==1 else b"\0\0")*c*f
    assert struct.unpack("<I",b[4:8])[0]==len(b)-8
    assert len(b)==44+f*c*s+(f*c*s)%2
positive=negative=0;results=[]
names=subprocess.run(BASE+["list"],capture_output=True,text=True,check=True)
assert len({x["name"] for x in json.loads(names.stdout)})==101
for mode in ("cli","stdio"):
    result=[]
    for values in (["3","4"],["1e300","1e-300"],["0"]):
        a=arg({"values":values,"relative_squared_tolerance":"1e-15"})
        r=call(N,a,mode);positive+=1
        assert Fraction(r["exact_squared_norm"])==sum(Fraction(x)**2 for x in values)
        assert r["input_sha256"]==hashlib.sha256(a["json_text"].encode()).hexdigest()
        assert r["stable"]["within_tolerance"]
        if values[0]=="1e300":assert r["naive"]["status"]=="nonfinite result"
        result.append(r)
    # Explicit synthetic compatible receipt, not authenticated source evidence.
    source={"schema":"saffron-date-coverage-v1","input_sha256":"a"*64,"days":3,"covered_days":2,"overlap_days":1,"uncovered_days":1,"convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption","segments":[{"start":"2024-01-01","end":"2024-01-02","days":1,"ids":[]},{"start":"2024-01-02","end":"2024-01-03","days":1,"ids":["α"]},{"start":"2024-01-03","end":"2024-01-04","days":1,"ids":["α","β"]}]}
    r=call(C,arg(source),mode);positive+=1
    b=r["compact_json"].encode();assert json.loads(b)==source and len(b)==r["bytes"] and hashlib.sha256(b).hexdigest()==r["sha256"] and "not authentication" in r["scope"];result.append(r)
    actual=call(D,arg({"start":"2024-02-27","end":"2024-03-04","spans":[{"id":"α","start":"2024-02-27","end":"2024-03-01"},{"id":"β","start":"2024-02-29","end":"2024-03-02"}]}),mode);positive+=1
    assert (actual["covered_days"],actual["overlap_days"],actual["uncovered_days"])==(4,1,2)
    comp=call(C,arg(actual),mode);positive+=1
    assert json.loads(comp["compact_json"])==actual;result.append(comp)
    for w,h,p in ((2,2,["#00000000","#FF000080","#0000FFFF","#12345678"]),(32,32,[f"#{i%256:02X}0000FF" for i in range(1024)])):
        r=call(P,arg({"width":w,"height":h,"pixels":p}),mode);positive+=1
        png_check(read_binary(r,"image/png"),w,h,p);result.append(r["sha256"])
    for rate,c,s,f in ((44100,1,1,3),(48000,2,2,48000)):
        r=call(W,arg({"sample_rate":rate,"channels":c,"sample_width":s,"frames":f}),mode);positive+=1
        wav_check(read_binary(r,"audio/wav"),rate,c,s,f);result.append(r["sha256"])
    bad=[
      (N,arg({"values":["1e301"],"relative_squared_tolerance":"0"})),(N,arg({"values":["1"],"relative_squared_tolerance":"-1"})),
      (C,arg(dict(source,covered_days=True))),(C,arg(dict(source,segments=[dict(source["segments"][0],ids=["α"]),source["segments"][1],dict(source["segments"][2],ids=["β","α"])]))),
      (P,arg({"width":33,"height":1,"pixels":["#00000000"]*33})),(P,arg({"width":1,"height":1,"pixels":["#000000"]})),
      (W,arg({"sample_rate":48000,"channels":2,"sample_width":2,"frames":48001})),(W,arg({"sample_rate":48000,"channels":True,"sample_width":2,"frames":1})),
      (C,{"json_text":" "*524289}),("unknown",{})
    ]
    for n,a in bad:call(n,a,mode,True);negative+=1
    results.append(result)
assert results[0]==results[1]
print(json.dumps({"fixed_methods":101,"new_methods":4,"positive_transport_calls":positive,"refusals":negative,"cli_stdio_exact_parity":True,"original_png_and_silent_wav_verified":True}))
