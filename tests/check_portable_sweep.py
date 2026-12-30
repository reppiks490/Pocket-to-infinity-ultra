"""Re-execute every local example in the checked W08 bundle through bounded MCP.

Run in an isolated network namespace. Do not import unreviewed archives here.
Success validates the envelope, scope and result digest. It is not a benchmark
of accuracy. Public-read routes are never invoked, even in planning mode.
"""
from collections import Counter
import json
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ultra.common import Refusal, digest, require
from ultra.portable import W08, Portable


def sweep(path):
    started = time.monotonic()
    node = shutil.which("node")
    require(node is not None,"Use a trusted Node.js installation.")
    portable = Portable(path, Path(node).resolve())
    local = [r for r in portable.routes.values() if r["kind"]=="local_compute"]
    cases = [(r["route"],r["example_arguments"],"execute") for r in local]
    require(len(cases)==len({r[0] for r in cases})==1093,"Unexpected local inventory.")
    passed, failed, retry, batches = {}, {}, [], 0

    def dispatch(requests):
        nonlocal batches
        batches += 1
        try:
            replies=portable.batch(requests)
            require(len(replies)==len(requests))
        except Refusal:
            # Split oversized or timed-out batches. Never count retries as new operations.
            if len(requests)==1:
                failed[requests[0][0]]="TRANSPORT_REFUSED"
                return
            split=len(requests)//2
            retry.append(len(requests))
            dispatch(requests[:split])
            dispatch(requests[split:])
            return
        for (route,args,_),reply in zip(requests,replies):
            require(route not in passed and route not in failed and reply.get("route")==route)
            if reply["status"]!="EXECUTED":
                failed[route]=reply["status"]
                continue
            require(reply["result_sha256"]==digest(reply["result"]))
            passed[route]=reply["result_sha256"]

    for pos in range(0,len(cases),36):
        dispatch(cases[pos:pos+36])
        print(f"{len(passed)} executed, {len(failed)} failed",file=sys.stderr,flush=True)
    require(passed.keys()|failed.keys()=={r[0] for r in cases})
    return dict(source_zip_sha256=W08,local_examples=len(cases),invoked_distinct=len(passed),
                excluded_public=len(portable.routes)-len(cases),external_calls=0,
                batches=batches,split_batches=retry,failures=failed,
                seconds=round(time.monotonic()-started,3),
                executed_by_namespace=dict(sorted(Counter(k.split(".")[0] for k in passed).items())),
                scope="MCP execution and digest integrity on bundled local examples. No independent accuracy inference.",
                result_sha256=passed)


if __name__=="__main__":
    report=sweep(Path(sys.argv[1]))
    print(json.dumps(report,indent=2,ensure_ascii=False))
    sys.exit(bool(report["failures"]))
