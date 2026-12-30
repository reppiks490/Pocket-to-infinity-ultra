"""Read a structured numeric task or one --text question. Plan by default."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit_cpu.client import Pilot
from orbit_cpu.host import model_or_none,reply,scalar
from ultra.common import parse,require,Refusal


def run(args,task):
    if args.text:
        require(type(task) is str and 1<=len(task)<=4096)
        question=task
    else:
        require(type(task) is dict and type(task.get("task")) is str)
        question=task["task"]
    if args.direct:
        require(args.model_directory is not None and not args.approve)
        return reply(model_or_none(args.model_directory),question,limit=args.tokens,decimal_only=args.decimal_only)
    with Pilot() as pilot:
        if not args.approve:
            p=pilot.review_text(question) if args.text else pilot.review(task)
            if p["status"]=="PLANNED":
                p["next"]="Review the input values, steps and output path. Use --approve with review_sha256 on the identical request."
            return p
        evidence=(pilot.compute_text if args.text else pilot.compute)(task,args.approve,"checked-value")
    if args.text:
        try:
            if evidence["unit"].startswith("base ") and evidence["unit"]!="base 10":
                raise ValueError("The model compares decimal values only.")
            scalar(evidence["value"])
        except ValueError:
            # Dates, non-decimal digits and very large exact integers are
            # useful results. Never send them to a numeric-only prompt.
            require(type(evidence["value"]) is str)
            return dict(status="LOCAL_RESULT",value=evidence["value"],unit=evidence["unit"],evidence=evidence,
                        model_used=False,model_status="OUTPUT_FORMAT_UNSUPPORTED")
    model=None
    try:
        model=model_or_none(args.model_directory)
    except (ValueError,OSError,ImportError,MemoryError):
        pass
    result=reply(model,question,evidence,args.tokens,decimal_only=args.decimal_only)
    if args.text:
        result["unit"]=evidence["unit"]
    if args.model_directory is not None and model is None:
        result["model_status"]="UNAVAILABLE"
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-directory",type=Path)
    parser.add_argument("--text",action="store_true",help="Interpret the input as one English question and show extracted inputs at review")
    parser.add_argument("--decimal-only",action="store_true",help="Restrict the optional model to a signed decimal number")
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--approve")
    mode.add_argument("--direct",action="store_true",help="Use just the question text and optional CPU host")
    parser.add_argument("--tokens",type=int,choices=range(1,97),default=12,metavar="1..96")
    args=parser.parse_args()
    os.umask(0o077)
    try:
        raw=sys.stdin.buffer.read(420001)
        result=run(args,raw.decode("utf8").removesuffix("\n").removesuffix("\r")
                   if args.text else parse(raw,420000))
    except (ValueError,OSError,ImportError,KeyError,TypeError,RuntimeError,MemoryError):
        result=dict(status="REFUSED",reason="Check the fields, model data, host dependencies, plan approval and requested numeric path.")
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    sys.exit(0 if result["status"] in ("PLANNED","LOCAL_RESULT","MODEL_ONLY") else 2)
