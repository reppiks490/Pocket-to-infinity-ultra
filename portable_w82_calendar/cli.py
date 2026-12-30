"""Fixed passive civil-calendar operations using JSON input only."""
import json,sys
from w82_calendar_entry import NAMES,checked
from pocket_executor import Refused,ProviderError
def main():
    try:
        if len(sys.argv)!=2 or sys.argv[1] not in NAMES:raise Refused('Unknown calendar operation')
        raw=sys.stdin.buffer.read(32769)
        if len(raw)>32768:raise Refused('Input exceeds bound')
        result=checked(sys.argv[1],json.loads(raw,parse_constant=lambda _:(_ for _ in ()).throw(Refused('Invalid numeric value'))))
        print(json.dumps({'status':'EXECUTED','result':result},ensure_ascii=False,allow_nan=False))
    except (ValueError,TypeError,OverflowError,RecursionError,KeyError,ProviderError):
        print(json.dumps({'status':'REFUSED'}));return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
