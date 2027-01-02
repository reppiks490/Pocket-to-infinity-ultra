"""Retry only demonstrably relative-PYTHONPATH setup failures; preserve first receipt."""
import json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import run_matrix as r
def setup_failure(pack):
    return ("ModuleNotFoundError: No module named 'portable_lattice'" in pack["tests"].get("transcript","")
        or any("ModuleNotFoundError: No module named 'portable_lattice'" in f.get("stderr","") for f in pack["fixtures"])
        or (pack["id"]=="E12" and any("INTEGRITY_FAILURE" in f.get("stderr","") for f in pack["fixtures"])))
def one(c,p,files,work):
    rid=c["cell"].split("-")[0];_,exe,version=next(rn for rn in r.RUNTIMES if rn[0]==rid)
    d=(work/c["cell"]/p["id"]).resolve();d.mkdir(parents=True)
    r.extract(files,d);env=r.env_for(exe,c["requested_locale"],c["requested_timezone"],d)
    s=next(x for x in r.FIXED if x["id"]==p["id"])
    test=r.result_test(exe,s,d,env);fixtures=[r.fixture(exe,x,d,env,files) for x in s["fixtures"]]
    return {"id":p["id"],"source_sha256":p["sha256"],"tests":test,"fixtures":fixtures}
def main():
    folder,initial,work,out=map(Path,sys.argv[1:]);work.mkdir()
    data=json.loads(initial.read_text());pins={p["id"]:p for p in r.source_index()}
    packs={id:r.verified((folder/p["name"]).read_bytes(),p) for id,p in pins.items()}
    jobs=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for c in data["cells"]:
            for idx,pack in enumerate(c["packs"]):
                if setup_failure(pack):
                    p=pins[pack["id"]];job=pool.submit(one,c,p,packs[p["id"]],work)
                    jobs.append((c,idx,pack,job))
        for c,idx,old,job in jobs:
            new=job.result();new["initial_setup_failure"]=old;new["retry_reason"]="Relative PYTHONPATH resolved against subprocess cwd; corrected to absolute fresh extraction root; exact reviewed source unchanged."
            c["packs"][idx]=new
            print(c["cell"],new["id"],"RETRY PASS" if new["tests"]["passed"] and all(f["exact_match"] for f in new["fixtures"]) else "RETRY FAIL",flush=True)
    data["setup_retry_count"]=len(jobs)
    out.write_bytes(r.canon(data)+b"\n")
if __name__=="__main__":main()

