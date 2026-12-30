"""Read one numeric task on stdin. Plan by default. Use a reviewed digest to run."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit_cpu.client import Pilot
from orbit_cpu.host import model_or_none,reply
from ultra.common import parse,require,Refusal


def run(args,task):
    require(type(task) is dict and type(task.get("task")) is str)
    if args.direct:
        require(args.model_directory is not None and not args.approve)
        return reply(model_or_none(args.model_directory),task["task"],limit=args.tokens,decimal_only=args.decimal_only)
    with Pilot() as pilot:
        if not args.approve:
            p=pilot.review(task)
            if p["status"]=="PLANNED":
                p["next"]="Review the input values, steps and output path. Use --approve with review_sha256 on the identical request."
            return p
        evidence=pilot.compute(task,args.approve,"checked-value")
    model=None
    try:
        model=model_or_none(args.model_directory)
    except (ValueError,OSError,ImportError,MemoryError):
        pass
    result=reply(model,task["task"],evidence,args.tokens,decimal_only=args.decimal_only)
    if args.model_directory is not None and model is None:
        result["model_status"]="UNAVAILABLE"
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-directory",type=Path)
    parser.add_argument("--decimal-only",action="store_true",help="Restrict the optional model to a signed decimal number")
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--approve")
    mode.add_argument("--direct",action="store_true",help="Use just the question text and optional CPU host")
    parser.add_argument("--tokens",type=int,choices=range(1,97),default=12,metavar="1..96")
    args=parser.parse_args()
    os.umask(0o077)
    try:
        result=run(args,parse(sys.stdin.buffer.read(420001),420000))
    except (ValueError,OSError,ImportError,KeyError,TypeError,RuntimeError,MemoryError):
        result=dict(status="REFUSED",reason="Check the fields, model data, host dependencies, plan approval and requested numeric path.")
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    sys.exit(2 if result["status"]=="REFUSED" else 0)
