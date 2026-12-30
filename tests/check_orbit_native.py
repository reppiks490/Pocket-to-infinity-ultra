"""Run the native-only samples through the same planner as the Atlas."""
from pathlib import Path
import json
import os
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit.catalog import Catalog
from orbit.flow import Runner
from ultra.common import require,digest


def check():
    c=Catalog()
    runner=Runner(c)
    start=time.monotonic()
    proof={}
    for name,entry in c.entries.items():
        if entry["engine"] in {"offline","research","decision","evidence"}:
            continue
        require(name in c.examples,"no sample for "+name)
        args=c.describe(name)["example"]
        f={"steps":[dict(id="job",route=name,args=args)],"return":{"$from":"job","path":[]}}
        try:
            p=runner.plan(f)
            r=runner.run(f,p["plan_sha256"],name)
            require(r["status"]=="EXECUTED","execution failed")
            require(digest(args)==r["steps"][0]["input_sha256"])
            require(digest(r["result"])==r["steps"][0]["result_sha256"]==r["result_sha256"])
            require(runner.run(f,p["plan_sha256"],name)["replayed"])
            proof[name]=r["result_sha256"]
        except Exception as exc:
            raise ValueError(name+" failed") from exc
    require(len(proof)==150+len(c.lab_routes) and c.lab_routes<=proof.keys())
    return dict(operations=len(proof),replays=len(proof),external_calls=0,
                seconds=round(time.monotonic()-start,3),example_result_sha256=proof,
                note="Document metadata can vary by runtime. See portable_unified verification for independent content checks.")


if __name__=="__main__":
    print(json.dumps(check(),indent=2))
