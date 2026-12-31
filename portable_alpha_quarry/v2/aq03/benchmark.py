"""Generate a bounded synthetic fixture, run real CLI, record performance."""
import argparse,hashlib,json,pathlib,subprocess,sys,tempfile,time
try:
    import resource
except ImportError:
    resource=None
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--rows",type=int,default=250000)
    n=p.parse_args().rows
    if not 1<=n<=1000000:
        p.error("rows must be 1..1000000")
    digest=hashlib.sha256()
    with tempfile.TemporaryFile() as f:
        def write(b):
            f.write(b);digest.update(b)
        write(b'id,temp,reading\n')
        for i in range(n):
            write(f"{i},{'NaN' if i%1000==0 else '21.5'},{'' if i%2000==0 else '10.0'}\n".encode())
        size=f.tell();f.seek(0);start=time.perf_counter()
        r=subprocess.run([sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("csvqa.py")),
                          "--numeric","temp","--numeric","reading","--chunk-rows","10000"],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
        duration=time.perf_counter()-start
    assert r.returncode==0,r.stderr
    result=[json.loads(line) for line in r.stdout.splitlines()]
    s=result[-1]
    assert s["rows"]==n and s["nonfinite"]==(n+999)//1000 and s["missing"]==(n+1999)//2000
    assert s["numeric_cells"]==n*2 and s["width_mismatch"]==0 and s["bytes_read"]==size and s["chunks"]==(n+9999)//10000
    rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if resource and sys.platform.startswith("linux") else None
    print(json.dumps({"fixture_sha256":digest.hexdigest(),"bytes":size,"rows":n,
                      "summary":s,"receipt_sha256":hashlib.sha256(r.stdout).hexdigest(),
                      "elapsed_seconds":round(duration,4),"child_peak_rss_kib_linux":rss,
                      "python":sys.version.split()[0],"platform":sys.platform},sort_keys=True,indent=2))
if __name__=="__main__":main()
