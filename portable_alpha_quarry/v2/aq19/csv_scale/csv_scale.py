"""Independent scale measurements for one exact, reviewed AQ03 CSV QA candidate."""
import argparse
import base64
import hashlib
import io
import json
import platform
import statistics
import subprocess
import sys
import time
import zipfile

ZIP_SHA = "31483c9afae64cd1f2de5bf9ffc4ef3826287d16dcd2eb0534409790a6770c0d"
SOURCE_SHA = "2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"
PIN = "9f03f870f02a94baad9d2fe17551c56dd4c88e84"
SIZES = (1001, 10000, 100003, 500000)
CHUNK = 10000
HEADER = b"row,x,y,note\n"
# Each case has a raw CSV suffix, a known parsed-cell suffix, and expected counter deltas.
# The known parsed cells/counters are specified independently of the candidate parser.
CASES = (
    (b"1,2,ok\n", ["1","2","ok"], (0,2,0,0,0)),
    (b"NaN,3,ok\n", ["NaN","3","ok"], (0,2,0,1,0)),
    (b",4,ok\n", ["","4","ok"], (0,2,1,0,0)),
    (b"1,nope,ok\n", ["1","nope","ok"], (0,2,0,0,1)),
    (b"1,2\n", ["1","2"], (1,0,0,0,0)),
    (b"1,2,ok,extra\n", ["1","2","ok","extra"], (1,0,0,0,0)),
    (b'1,2,"a,b"\n', ["1","2","a,b"], (0,2,0,0,0)),
    (b'1,2,"line\nbreak"\n', ["1","2","line\nbreak"], (0,2,0,0,0)),
    (b'1,2,"a""b"\n', ["1","2",'a"b'], (0,2,0,0,0)),
    (b"-Infinity, ,ok\n", ["-Infinity"," ","ok"], (0,2,1,1,0)),
)
KEYS = ("width_mismatch","numeric_cells","missing","nonfinite","invalid_numeric")

def sha(x):
    return hashlib.sha256(x).hexdigest()

def compact(x):
    return json.dumps(x, ensure_ascii=True, separators=(",",":")).encode("ascii")

def pinned(blob):
    if sha(blob) != ZIP_SHA:
        raise ValueError("unapproved AQ03 source archive")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if z.testzip() is not None or z.namelist().count("csvqa.py") != 1:
            raise ValueError("corrupt candidate archive")
        source = z.read("csvqa.py")
    if sha(source) != SOURCE_SHA:
        raise ValueError("unapproved AQ03 source")
    return source.decode("utf-8")

def fixture(n):
    if type(n) is not int or n not in (*SIZES,0,1,10):
        raise ValueError("unsupported synthetic size")
    result = bytearray(HEADER)
    chunks=[]; count=0; d=hashlib.sha256(); sums=[0]*5
    for i in range(n):
        raw,cells,delta=CASES[i%len(CASES)]
        label=str(i)
        result.extend(label.encode("ascii")+b","+raw)
        encoded=compact([label,*cells])
        d.update(len(encoded).to_bytes(8,"big")+encoded)
        for j,v in enumerate(delta):
            sums[j]+=v
        count+=1
        if count==CHUNK or i==n-1:
            chunks.append({"type":"chunk","index":len(chunks)+1,"rows":count,"sha256":d.hexdigest()})
            count=0; d=hashlib.sha256()
    # Separate closed-form count check for the 10-case cycle.
    expected=[(n//10)*sum(c[2][j] for c in CASES)+sum(c[2][j] for c in CASES[:n%10]) for j in range(5)]
    if sums!=expected:
        raise RuntimeError("independent count formulas disagree")
    payload=bytes(result)
    summary={"type":"summary","status":"complete","reason":None,"complete":True,
      "header_sha256":sha(compact(["row","x","y","note"])),"chunk_rows":CHUNK,
      "chunks":len(chunks),"physical_lines_read":n+1+n//10+(n%10>7),"bytes_read":len(payload),
      "rows":n,**dict(zip(KEYS,expected)),"parse_anomalies":0,"encoding_anomalies":0,"limit_anomalies":0}
    return payload,[*chunks,summary]

def run_child(source,payload,args):
    # After exact source validation only: run actual candidate main in a fresh isolated Python.
    # The measurement wrapper reports its process's own RSS, not the parent's memory.
    wrapper='''import sys,json
try:
    import resource
except ImportError:
    resource=None
try:
    exec(compile(SOURCE,"<pinned-csvqa>","exec"),{"__name__":"__main__"})
except SystemExit as e:
    peak=None
    if resource is not None and sys.platform.startswith("linux"):
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({"peak_rss_kib_linux":peak}),file=sys.stderr)
    raise
'''
    code="SOURCE="+repr(source)+"\n"+wrapper
    start=time.perf_counter_ns()
    # Relay never buffers input; fresh candidate is forked/spawned from the small relay,
    # not the fixture-generating parent whose peak grows with input size.
    relay="import subprocess,sys; sys.exit(subprocess.call([sys.executable,'-I','-B','-c',sys.argv[1],*sys.argv[2:]]))"
    p=subprocess.run([sys.executable,"-I","-B","-c",relay,code,*args],input=payload,capture_output=True,timeout=45)
    ms=(time.perf_counter_ns()-start)/1e6
    stderr=p.stderr.decode("utf-8").splitlines()
    try:
        metric=json.loads(stderr[-1])["peak_rss_kib_linux"]
    except (IndexError,ValueError,KeyError):
        raise RuntimeError("missing fresh process measurement")
    return p.returncode,p.stdout,{"wall_ms":round(ms,3),"peak_rss_kib_linux":metric}

def scale(blob,quick=False):
    source=pinned(blob)
    exact=[]; metrics=[]
    for n in ((0,1,10,1001) if quick else SIZES):
        data,expect=fixture(n)
        runs=[]
        for _ in range(1 if quick else 2):
            rc,out,m=run_child(source,data,["--numeric","x","--numeric","y","--chunk-rows",str(CHUNK)])
            records=[json.loads(line) for line in out.splitlines()]
            if rc!=0 or records!=expect:
                raise RuntimeError("candidate differs from independent oracle")
            runs.append(m)
        exact.append({"rows":n,"input_sha256":sha(data),"expected_receipt":expect,
                      "receipt_sha256":sha(out)})
        rss=[r["peak_rss_kib_linux"] for r in runs]
        metrics.append({"rows":n,"input_bytes":len(data),"runs":runs,
          "median_wall_ms":round(statistics.median([r["wall_ms"] for r in runs]),3),
          "max_peak_rss_kib_linux":max(rss) if all(r is not None for r in rss) else None})
    controls=[]
    for name,data,args,reason in (
      ("duplicate_header",b"x,x\n1,2\n",[],"invalid_header"),
      ("invalid_utf8",b"x\n1\n\xff\n",["--numeric","x"],"utf8"),
      ("parse_error",b'x\n"unterminated\n',["--numeric","x"],"csv_parse"),
    ):
        rc,out,_=run_child(source,data,args)
        records=[json.loads(line) for line in out.splitlines()]
        if rc!=2 or records[-1]["reason"]!=reason or records[-1]["complete"] is not False:
            raise RuntimeError("refusal control failed")
        controls.append({"name":name,"exit":rc,"receipt":records})
    return {"schema":"AQ19-V2-csv-scale-1","candidate_commit":PIN,"candidate_zip_sha256":ZIP_SHA,
      "candidate_source_sha256":SOURCE_SHA,"exact":{"scale":exact,"refusals":controls},
      "measurement":{"platform":platform.system(),"machine":platform.machine(),
      "python":platform.python_version(),"mode":"buffered synthetic producer, low-memory relay passes stdin pipe; generation excluded; relay and candidate startup included",
      "runs":metrics}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--quick",action="store_true",help="0/1/10/1001 rows, one run each")
    a=p.parse_args()
    try:
        blob=sys.stdin.buffer.read(100000)
        result=scale(blob,a.quick)
    except (ValueError,RuntimeError,subprocess.TimeoutExpired,zipfile.BadZipFile) as e:
        print("refused: "+str(e),file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
    return 0

if __name__=="__main__":
    sys.exit(main())
