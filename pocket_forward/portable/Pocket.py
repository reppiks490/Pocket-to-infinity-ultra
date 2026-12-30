#!/usr/bin/env python3
"""Pocket by name. Only local tools run. Supply --example, --args or a JSON object on stdin."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'source'/'execution-bridge'))
from pocket_executor import Executor, canonical, digest, ProviderError
from security_boundary import parse_frame, MAX_FRAME_BYTES
from workflow import run_workflow
from local_delivery import run_local_task
from local_office import OFFICE


def offline(*a,**kw):
    raise ProviderError("External calls disabled")


def checked(value):
    if not isinstance(value,dict) or not isinstance(value.get('file'),dict):
        return canonical(value)+b'\n'
    raw=base64.b64decode(value['file']['base64'],validate=True)
    pin=hashlib.sha256(raw).hexdigest()
    if pin!=value.get('sha256',pin) or len(raw)!=value.get('bytes',len(raw)):
        raise ValueError("Invalid file proof")
    return raw


def save(path,data):
    # Exclusive creation also refuses symlinks. No existing output is replaced.
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_BINARY',0),0o600),'wb') as f:
        f.write(data)


def emit(value):
    sys.stdout.buffer.write(canonical(value)+b'\n')


class Parser(argparse.ArgumentParser):
    def error(self,message):
        self.exit(2,'Check options or use --help.\n')


def main():
    parser=Parser(description=__doc__,allow_abbrev=False)
    dest=parser.add_mutually_exclusive_group(required=True)
    dest.add_argument('route',nargs='?',help='Exact route or workflow name.')
    dest.add_argument('--find',metavar='QUERY',help='Search local names and descriptions.')
    dest.add_argument('--describe',metavar='NAME',help='Show contract and starter input.')
    dest.add_argument('--goal',help='Ask for a local task. Provide inputs as a JSON object.')
    dest.add_argument('--collection',action='store_true',help='Combine up to six local file jobs from JSON. Use --plan first, then --review.')
    args=parser.add_mutually_exclusive_group()
    args.add_argument('--example',action='store_true',help='Run the shipped example for this name.')
    args.add_argument('--args',help='Public JSON input. Use stdin for private data.')
    args.add_argument('--input',type=Path,help='Local input file in the selected format.')
    parser.add_argument('--format',choices=('json','text','csv','note','python','outline','numbers','passages','png','gpx','ics','cashbook','project','srt','md',*OFFICE),default='json',
                        help='Choose a format for --goal. Use md for Markdown, srt for subtitles, project or cashbook for task or transaction CSV.')
    parser.add_argument('--start',help='Project start date in YYYY-MM-DD.')
    parser.add_argument('--review',help='SHA-256 from a reviewed task or collection plan.')
    parser.add_argument('--plan',action='store_true')
    parser.add_argument('--out',type=Path,help='Save verified file bytes or result JSON to a new path.')
    parser.add_argument('--receipt',type=Path,help='Save the complete response to a new path.')
    a=parser.parse_args()
    if (a.collection and a.example or a.start is not None and (not a.goal or a.format!="project")
            or a.review is not None and (a.plan or not (a.collection or a.goal))):
        parser.error('incompatible options')
    if a.format!='json' and not a.goal:
        parser.error('use --format with --goal')
    if a.out and (a.plan or a.out==a.receipt):
        parser.error('incompatible output')
    index=json.loads((ROOT/'ROUTE-INVENTORY.json').read_bytes())['routes']
    recipes=json.loads((ROOT/'recipes.json').read_bytes())
    local={r['route']:r for r in index if r['kind']=='local_compute'}
    by_name={**local,**{r['route']:r for r in recipes}}
    if a.find is not None:
        from local_search import search
        emit(search(list(by_name.values()),a.find,limit=50))
        return 0
    if not a.collection and a.goal is None and (a.describe or a.route) not in by_name:
        emit(dict(status='UNAVAILABLE_LOCALLY',attempted=False,action='Use --find or an authorized external host.'))
        return 1
    if a.describe:
        if a.describe.startswith('workflow.'):
            from local_recipes import describe
            emit(describe(Executor(http=offline),a.describe,recipes))
            return 0
        emit(by_name[a.describe])
        return 0
    if (a.out and os.path.lexists(a.out)) or (a.receipt and os.path.lexists(a.receipt)):
        parser.exit(2,'Output already exists. Choose a new name.\n')
    if a.example:
        if a.goal:
            parser.error('no example')
        data=by_name[a.route]['example_arguments']
    else:
        if a.args is not None:
            raw=a.args.encode()
        elif a.input:
            with a.input.open('rb') as f:
                raw=f.read(MAX_FRAME_BYTES+1)
        else:
            raw=b'' if sys.stdin.isatty() else sys.stdin.buffer.read(MAX_FRAME_BYTES+1)
        if len(raw)>MAX_FRAME_BYTES:
            raise ValueError()
        data=parse_frame(raw or b'{}') if a.format=='json' else {}
    if not isinstance(data,dict):
        raise ValueError()
    mode='plan' if a.plan else 'execute'
    engine=Executor(http=offline)
    if a.collection:
        if set(data)!={"items"}:
            parser.error('supply collection items')
        if a.review is not None:
            data["review"]=a.review
        response=run_local_task(engine,dict(collection=data,mode=mode))
        result=response["artifact"].get("file")
    elif a.goal:
        if a.format in (*OFFICE,'png'):
            raw=base64.b64encode(raw)
        supplied={"inputs":data} if a.format=='json' else {"format":a.format,"text":raw.decode("utf-8-sig")}
        if a.start is not None:supplied["start"]=a.start
        if a.review is not None:supplied["review"]=a.review
        response=run_local_task(engine,{"goal":a.goal,"mode":mode,**supplied})
        art=response['artifact']
        result=art.get("file",art.get("value",art))
        if 'value' in art and digest(art['value'])!=art.get("value_sha256"):
            raise ValueError()
    elif a.route in local:
        response=engine.run(a.route,data,mode)
        result=response.get('result')
        if response['status']=='EXECUTED' and response.get('result_sha256')!=digest(result):
            raise ValueError()
    else:
        from local_recipes import bind
        steps=bind(engine,a.route,data,recipes)
        response=run_workflow(engine,steps,mode)
        result=None
        if response['status']=='WORKFLOW_EXECUTED':
            if response['result_sha256']!=digest(response['steps']):
                raise ValueError()
            result=response['steps'][-1]['receipt']['result']
    success=response['status'] in ('EXECUTED','WORKFLOW_EXECUTED','TASK_EXECUTED',
                                   'TASK_PLANNED','READY_TO_TEST','WORKFLOW_PLANNED')
    if a.receipt:
        save(a.receipt,canonical(response)+b'\n')
    if a.out and success:
        raw=checked(result)
        save(a.out,raw)
        emit(dict(status=response['status'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
    else:
        emit(response)
    return 0 if success else 1


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except (ValueError,TypeError,KeyError,OSError,RecursionError):
        sys.exit("Check inputs, output paths and package integrity. Use --describe for the exact contract.")
