#!/usr/bin/env python3
"""Study CLI and stdio MCP. Inputs are literal data. No network or provider calls."""
import argparse
import base64
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import sys
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from contracts import TOOLS
import deliver
import roadmap
from study_evidence import audit, fields, require
from study_model import assess

MAX_INPUT = 1_048_576
MAX_ZIP = 6_000_000
MAX_EXPANDED = 12_000_000


class Unavailable(Exception):
    pass


def office_available():
    try:
        import docx
        import xlsxwriter
        return hasattr(docx, "Document") and hasattr(xlsxwriter, "Workbook")
    except (ImportError, OSError):
        return False


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON key")
    return result


def number(value):
    v = float(value)
    try:
        require(math.isfinite(v) and Decimal(value) == Decimal(str(v)), "Number loses precision")
    except InvalidOperation:
        raise ValueError("Unsupported exponent") from None
    return v


def decode(data):
    require(len(data) <= MAX_INPUT,"JSON input exceeds 1 MiB")
    try:
        item = json.loads(data.decode("utf-8"),object_pairs_hook=unique,parse_float=number,
                          parse_constant=number)
        require(type(item) is dict,"Expected a JSON object")
        return item
    except (json.JSONDecodeError, UnicodeError, RecursionError):
        raise ValueError("Invalid UTF-8 JSON object") from None


def info(data):
    return dict(bytes=len(data),sha256=sha256(data).hexdigest())


def verify(data):
    """Compare in-memory members against this bundle's manifest. Never extract."""
    require(0 < len(data) <= MAX_ZIP,"Study ZIP size outside bounds")
    try:
        with ZipFile(BytesIO(data)) as z:
            entries = z.infolist()
            names = {x.filename for x in entries}
            require('manifest.json' in names and len(entries) == len(names) <= 8,
                    'Expected unique study members and manifest')
            require(sum(x.file_size for x in entries) <= MAX_EXPANDED and all(
                x.compress_type == ZIP_DEFLATED and not x.flag_bits & 1 and
                x.external_attr>>16 == 0o100644 for x in entries), "Unsupported ZIP members")
            m = decode(z.read("manifest.json"))
            fields(m, ("files","format","input_sha256","office"))
            require(m['format']=='pocket-study/1' and type(m['office']) is bool and
                    type(m['files']) is dict, "Invalid study version or files")
            require(type(m['input_sha256']) is str and len(m['input_sha256']) == 64
                    and all(c in '0123456789abcdef' for c in m['input_sha256']),"Invalid input digest")
            expected = {'study.json','review.md','report.html'}
            if m['office']:
                expected.update(('report.docx','study.xlsx'))
            if 'timeline.svg' in names:
                expected.update(('dependencies.drawio','timeline.svg'))
            require(expected == set(m['files']) and names == expected|{'manifest.json'},
                    "Unexpected or missing bundle member")
            for name in sorted(expected):
                require(info(z.read(name)) == m['files'][name], "Study checksum mismatch in "+name)
    except (BadZipFile, zlib.error, EOFError, RuntimeError, NotImplementedError):
        raise ValueError('Unreadable study ZIP') from None
    return dict(status='INTACT',files=len(expected),authenticated=False,**info(data))


def bundle(spec, office):
    require(type(office) is bool,"office must be boolean")
    if office and not office_available():
        raise Unavailable("Office export requires python-docx and XlsxWriter. Use --lite or office=false.")
    blob = deliver.bundle(spec,office=office)
    verify(blob)
    return blob


def dispatch(name, args):
    """Each operation is local and has a fixed implementation."""
    if name == "study_assess":
        return assess(args), None
    if name == "study_plan":
        return roadmap.schedule(args), None
    if name == "study_evidence":
        fields(args, ('sources','claims'))
        return dict(evidence=audit(args['sources'], args['claims'])), None
    require(name == "study_bundle","Unknown study operation")
    fields(args, ('spec',), ('office',))
    blob = bundle(args['spec'], args.get('office',False))
    meta = info(blob)
    resource = dict(uri='pocket-study://bundle/'+meta['sha256']+'/study.zip',
                    mimeType='application/zip', blob=base64.b64encode(blob).decode('ascii'))
    return dict(name='study.zip', **meta), resource


def rpc_error(i, code, message):
    return dict(jsonrpc="2.0", id=i, error=dict(code=code,message=message))


def rpc(req):
    i, method = req.get('id'), req.get('method')
    if req.get('jsonrpc') != "2.0" or type(method) is not str:
        return rpc_error(None,-32600,"Invalid request")
    if 'id' not in req:
        return None
    if type(i) not in (int,str) or (type(i) is str and len(i)>256):
        return rpc_error(None,-32600,"Invalid id")
    p = req.get('params',{})
    if type(p) is not dict:
        return rpc_error(i,-32602,"Expected object params")
    if method == 'initialize':
        version = p.get('protocolVersion')
        if version not in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25'):
            version = '2025-11-25'
        result = dict(protocolVersion=version,capabilities={'tools':{'listChanged':False}},
                      serverInfo=dict(name='pocket-study',version='1.0.0'))
    elif method == 'ping':
        result = {}
    elif method == 'tools/list':
        result = dict(tools=TOOLS)
    elif method == 'tools/call':
        name, args = p.get('name'), p.get('arguments',{})
        if name not in [t['name'] for t in TOOLS] or type(args) is not dict or p.keys()-{'name','arguments','_meta'}:
            return rpc_error(i,-32602,"Unknown tool or invalid parameters")
        try:
            value, resource = dispatch(name,args)
            content = [dict(type="text",text=json.dumps(value,ensure_ascii=True,allow_nan=False))]
            if resource:
                content.append(dict(type="resource",resource=resource))
            result = dict(content=content,structuredContent=value,isError=False)
        except (ValueError, TypeError, OverflowError, Unavailable, OSError, ImportError) as exc:
            result = dict(isError=True,content=[dict(type='text',text=error_message(exc))])
    else:
        return rpc_error(i,-32601,'Unknown method')
    return dict(jsonrpc='2.0',id=i,result=result)


def emit(value):
    print(json.dumps(value,ensure_ascii=True,allow_nan=False,separators=(',',':')),flush=True)


def serve():
    while line := sys.stdin.buffer.readline(MAX_INPUT+1):
        if len(line) > MAX_INPUT:
            emit(rpc_error(None,-32600,"Request exceeds 1 MiB"))
            return 3
        try:
            answer = rpc(decode(line))
        except (ValueError, TypeError, RecursionError, OverflowError):
            answer = rpc_error(None,-32700,"Invalid JSON")
        if answer is not None:
            emit(answer)
    return 0


def error_message(exc):
    if isinstance(exc, FileExistsError):
        return "Output already exists. Choose a new name."
    if isinstance(exc, (Unavailable, ValueError)) and not isinstance(exc,UnicodeError):
        return str(exc)[:240]
    return "Local input or export unavailable. Check dependencies and output directory."


def save(blob, path):
    with path.open('xb') as out:
        try:
            out.write(blob)
            out.flush()
        except OSError:
            path.unlink(missing_ok=True)
            raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd',required=True)
    for cmd,desc in [('doctor','Check Office availability'),('list','Print MCP contracts'),
                     ('example','Print a complete example input'),('mcp','Start local MCP over stdio'),
                     ('analyze','Analyze a JSON study from stdin'),
                     ('check','Analyze stdin and exit 2 if review is required'),
                     ('verify','Verify an exported ZIP on stdin against its member hashes')]:
        sub.add_parser(cmd,help=desc)
    for cmd in ('demo','build'):
        arg = sub.add_parser(cmd,help='Create a ZIP from '+('the example' if cmd=='demo' else 'JSON on stdin'))
        arg.add_argument('--lite',action='store_true',help='Use standard library only, omit Word and Excel')
        arg.add_argument('--out',type=Path,default=Path("pocket-study.zip"),help="New ZIP filename")
    args = parser.parse_args(argv)
    try:
        if args.cmd == 'mcp':
            return serve()
        if args.cmd == 'doctor':
            emit(dict(python=sys.version.split()[0],office_available=office_available(),
                      office_packages=['python-docx','XlsxWriter'],providers_required=[]))
        elif args.cmd == 'list':
            emit(TOOLS)
        elif args.cmd == 'verify':
            emit(verify(sys.stdin.buffer.read(MAX_ZIP+1)))
        else:
            spec = decode((HERE/'example.json').read_bytes() if args.cmd in ('example','demo')
                          else sys.stdin.buffer.read(MAX_INPUT+1))
            if args.cmd == 'example':
                emit(spec)
            elif args.cmd in ('analyze','check'):
                decision = assess(spec)
                emit(decision)
                if args.cmd == 'check' and decision['needs_review']:
                    return 2
            else:
                data = bundle(spec,not args.lite)
                save(data,args.out)
                emit(dict(status="CREATED",name=args.out.name,**info(data)))
        return 0
    except (Unavailable, ValueError, TypeError, OSError, OverflowError, ImportError) as exc:
        missing = isinstance(exc,(Unavailable,ImportError))
        emit(dict(status="UNAVAILABLE" if missing else "REFUSED",detail=error_message(exc)))
        return 4 if missing else 3


if __name__=='__main__':
    sys.exit(main())
