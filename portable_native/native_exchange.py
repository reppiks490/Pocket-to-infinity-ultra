#!/usr/bin/env python3
"""Fixed local data/artifact operations. No network, file paths, or external dispatch."""
import argparse
import json
import sys
from pathlib import Path
# Required for the documented isolated Python invocation; static package only.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from a_exchange import TOOLS
from a_exchange.portable_contract import Refused, canonical, MAX_INPUT


def descriptors():
    return [{"name": n, "description": op.description, "inputSchema": op.schema} for n,op in sorted(TOOLS.items())]


def invoke(name, args):
    if not isinstance(name, str) or name not in TOOLS:
        raise Refused("Unknown local route")
    op = TOOLS[name]
    detached = op.validate(args)
    return op.execute(detached, None)


def reply(req):
    if type(req) is not dict or req.get('jsonrpc') != '2.0':
        return {"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Invalid request"}}
    _id=req.get('id'); method=req.get('method'); params=req.get('params',{})
    if 'id' not in req:
        return None
    if type(params) is not dict:
        return {"jsonrpc":"2.0","id":_id,"error":{"code":-32602,"message":"Invalid params"}}
    if method=='initialize':
        result={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"pocket-ultra-native-exchange","version":"1.0.0"}}
    elif method=='ping':result={}
    elif method=='tools/list':result={"tools":descriptors()}
    elif method=='tools/call':
        try:
            value=invoke(params.get('name'),params.get('arguments',{}))
            result={"content":[{"type":"text","text":canonical(value).decode('utf-8')}],"isError":False}
        except (Refused, ValueError, TypeError, OverflowError, RecursionError):
            result={"content":[{"type":"text","text":"Refused invalid or unregistered local request"}],"isError":True}
    else:
        return {"jsonrpc":"2.0","id":_id,"error":{"code":-32601,"message":"Method not found"}}
    return {"jsonrpc":"2.0","id":_id,"result":result}


def serve():
    while True:
        line=sys.stdin.buffer.readline(MAX_INPUT+4097)
        if not line:return
        if len(line)>MAX_INPUT+4096:
            print(json.dumps({"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Request exceeds limit"}}),flush=True)
            return
        try: req=json.loads(line)
        except (ValueError,UnicodeError,RecursionError):
            out={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid JSON"}}
        else:out=reply(req)
        if out is not None:print(canonical(out).decode('utf-8'),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('list','call','mcp'));p.add_argument('route',nargs='?');a=p.parse_args()
    if a.mode=='list':print(canonical(descriptors()).decode());return
    if a.mode=='mcp':serve();return
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise Refused('Input exceeds limit')
        value=invoke(a.route,json.loads(raw)); print(canonical(value).decode())
    except (Refused,ValueError,TypeError,UnicodeError,RecursionError) as e:
        print('Invalid or refused input',file=sys.stderr);raise SystemExit(2) from None

if __name__=='__main__':main()
