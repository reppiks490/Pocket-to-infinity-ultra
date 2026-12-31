"""Fixed offline forecasting and engineering operations over CLI or MCP stdio."""
import argparse
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from calculations import SCHEMAS, DESCRIPTIONS, compute

LIMIT = 131072
TOOLS = [dict(name=name,description=DESCRIPTIONS[name],inputSchema=spec,
              annotations=dict(readOnlyHint=True,destructiveHint=False,
                               idempotentHint=True,openWorldHint=False))
         for name,spec in SCHEMAS.items()]


def unique(pairs):
    data = dict(pairs)
    if len(data)!=len(pairs):
        raise ValueError('Duplicate key')
    return data


def finite(text):
    value = float(text)
    if not math.isfinite(value) or Decimal(text)!=Decimal(str(value)):
        raise ValueError('Unsupported number')
    return value


def parse(raw):
    if len(raw)>LIMIT:
        raise ValueError('Request too large')
    try:
        return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,
                          parse_float=finite,parse_constant=finite)
    except (RecursionError, UnicodeError, InvalidOperation, ValueError):
        raise ValueError('Invalid JSON, repeated key or unsupported number') from None


def emit(obj):
    print(json.dumps(obj,allow_nan=False,ensure_ascii=True,separators=(',',':')),flush=True)


def error(i,code,msg):
    return dict(jsonrpc="2.0",id=i,error=dict(code=code,message=msg))


def reply(msg):
    if type(msg)!=dict or msg.get('jsonrpc')!='2.0' or type(msg.get('method'))!=str:
        return error(None,-32600,'Invalid request')
    if 'id' not in msg:
        return None
    i, method, params=msg['id'], msg['method'], msg.get('params',{})
    if type(i) not in (int,str) or type(params)!=dict:
        return error(None,-32600,'Invalid request')
    if method=='initialize':
        version=params.get('protocolVersion')
        if version not in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25'):
            version='2025-11-25'
        result=dict(serverInfo=dict(name='pocket-models',version='1.0.0'),
                    protocolVersion=version,capabilities={'tools':{'listChanged':False}})
    elif method=='tools/list':
        result=dict(tools=TOOLS)
    elif method=='ping':
        result={}
    elif method=='tools/call':
        name=params.get('name')
        if (type(name)!=str or name not in SCHEMAS or params.keys()-{'name','arguments','_meta'}):
            return error(i,-32602,'Unknown tool or unsupported fields')
        try:
            data=compute(name,params.get('arguments',{}))
        except ValueError as e:
            result=dict(isError=True,content=[dict(type='text',text=str(e))])
        else:
            result=dict(isError=False,content=[dict(type='text',text=json.dumps(data,allow_nan=False))],
                        structuredContent=data)
    else:
        return error(i,-32601,'Unknown method')
    return dict(jsonrpc="2.0",id=i,result=result)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['list','call','example','mcp'])
    parser.add_argument('name',nargs='?')
    a=parser.parse_args()
    if a.command in ('call','example'):
        try:
            if a.name not in SCHEMAS:
                raise ValueError('Choose a model ID from list')
            if a.command=='example':
                emit(json.loads((HERE/'examples.json').read_bytes())[a.name])
            else:
                emit(compute(a.name,parse(sys.stdin.buffer.read(LIMIT+1))))
        except ValueError as e:
            emit(dict(status='REFUSED',detail=str(e)))
            return 3
    elif a.name is not None:
        parser.error("No route expected")
    elif a.command=='list':
        emit(TOOLS)
    else:
        while raw:=sys.stdin.buffer.readline(LIMIT+1):
            if len(raw)>LIMIT:
                emit(error(None,-32600,'Request exceeds 128 KiB'))
                return 3
            try:
                msg=reply(parse(raw))
            except ValueError:
                msg=error(None,-32700,'Invalid JSON')
            if msg is not None:
                emit(msg)
    return 0


if __name__=='__main__':
    sys.exit(main())
