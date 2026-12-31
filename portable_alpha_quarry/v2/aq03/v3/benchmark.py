"""Generate a synthetic four-part stream, measure the actual verifier child."""
import argparse, hashlib, json, pathlib, platform, resource, subprocess, sys, time
P=pathlib.Path(__file__).with_name("split_custody.py")
def compact(o):
    return json.dumps(o,sort_keys=True,separators=(",",":")).encode()+b"\n"
def run(rows):
    if not 4<=rows<=1000000 or rows%4: raise ValueError("rows 4..1000000, multiple of 4")
    parts=[]; step=rows//4
    for j in range(4):
        b=bytearray(b"id,reading\n")
        for i in range(j*step,(j+1)*step):
            if i%1000==0: val=""
            elif i%1000==1: val="Inf"
            elif i%1000==2: val="oops"
            elif i%1000==3:
                b.extend(f"{i}\n".encode()); continue
            else: val=str(i*3-7)
            b.extend(f"{i},{val}\n".encode())
        parts.append(bytes(b))
    entries=[{"ordinal":i,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()} for i,b in enumerate(parts,1)]
    head=compact({"schema":"AQ03-V3-parts-1","header":["id","reading"],"numeric":["reading"],"chunk_rows":10000,"parts":entries})
    wire=head+b"".join(compact({"ordinal":i,"bytes":len(b)})+b for i,b in enumerate(parts,1))
    start=time.perf_counter()
    cp=subprocess.run([sys.executable,"-I","-B",str(P)],input=wire,capture_output=True)
    elapsed=time.perf_counter()-start
    receipt=json.loads(cp.stdout)
    # Independent index-congruence formula, not the scanner's classification.
    count=lambda residue:(rows-1-residue)//1000+1 if rows>residue else 0
    expected={"rows":rows,"width_mismatch":count(3),"numeric_cells":rows-count(3),
              "missing":count(0),"nonfinite":count(1),"invalid_numeric":count(2),
              "parse_anomalies":0,"encoding_anomalies":0,"limit_anomalies":0,"parts":4,
              "bytes":sum(len(b) for b in parts)}
    assert cp.returncode==0 and receipt["complete"] and receipt["joined"]==expected,(cp.returncode,receipt)
    assert [p["logical"]["rows"] for p in receipt["parts"]]==[step]*4
    assert [p["raw_sha256"] for p in receipt["parts"]]==[e["sha256"] for e in entries]
    return {"synthetic":True,"rows":rows,"wire_bytes":len(wire),"wire_sha256":hashlib.sha256(wire).hexdigest(),
            "receipt_sha256":hashlib.sha256(cp.stdout).hexdigest(),"joined":expected,
            "seconds":round(elapsed,6),"child_peak_rss_linux_kib":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if sys.platform.startswith("linux") else None,
            "python":platform.python_version(),"platform":platform.machine(),"producer_memory_excluded":True}
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--rows",type=int,default=1000000)
    print(json.dumps(run(ap.parse_args().rows),sort_keys=True,indent=2))
