import sys,json
from sheet_math import compute,ARITIES,Refused
try:
    if len(sys.argv)!=2 or sys.argv[1] not in ARITIES:raise Refused('Unknown formula')
    raw=sys.stdin.buffer.read(8101)
    if len(raw)>8100:raise Refused('Input too large')
    result=compute(sys.argv[1],json.loads(raw,parse_constant=lambda _:(_ for _ in ()).throw(Refused('Invalid number'))))
    print(json.dumps({'status':'EXECUTED','result':result},allow_nan=False))
except (ValueError,TypeError,OverflowError,RecursionError):
    print(json.dumps({'status':'REFUSED'}));raise SystemExit(2)
