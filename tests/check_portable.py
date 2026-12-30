"""Optional full replay. Supply W08 portable/Pocket.zip, never an unverified runtime."""
from pathlib import Path
import json
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ultra.common import digest, require
from ultra.portable import Portable, W08
from ultra.research import ROUTES

def replay(path, node=None):
    start = time.monotonic()
    app = Portable(path, node)
    require(not set(ROUTES).intersection(app.routes))
    proofs = {}
    for mode in ("plan", "execute"):
        batch = [(name, r["example_arguments"], mode) for name,r in app.routes.items()
                 if mode == "plan" or r["kind"] == "local_compute"]
        for i in range(0, len(batch), 48):
            requests = batch[i:i+48]
            replies = app.batch(requests)
            require(len(requests) == len(replies))
            for (name, _, _), receipt in zip(requests, replies):
                if receipt["status"] != ("READY_TO_TEST" if mode == "plan" else "EXECUTED"):
                    raise ValueError(name + " failed " + mode)
                if mode == "plan":
                    proofs[name] = dict(input=receipt["input_sha256"])
                else:
                    require(proofs[name]["input"] == receipt["input_sha256"], "plan mismatch")
                    proofs[name]["result"] = receipt["result_sha256"]
    return dict(portable_sha256=W08, planned=len(proofs), executed=sum("result" in x for x in proofs.values()),
                public_executions=0, route_evidence_sha256=digest(proofs), seconds=round(time.monotonic()-start,3))

if __name__ == "__main__":
    print(json.dumps(replay(*map(Path,sys.argv[1:])), indent=2))
