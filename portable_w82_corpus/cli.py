"""Fixed local corpus operation CLI. JSON input from stdin only."""
import json,sys
from retrieval_pack import compute,FIELDS
from pocket_executor import Refused
def main():
    try:
        if len(sys.argv)!=2 or sys.argv[1] not in {"corpus."+n for n in FIELDS}:raise Refused("Unknown corpus operation")
        raw=sys.stdin.buffer.read(32769)
        if len(raw)>32768:raise Refused("input size bound")
        args=json.loads(raw,parse_constant=lambda _:(_ for _ in ()).throw(Refused("invalid number")))
        result=compute(sys.argv[1],args)
        print(json.dumps({"status":"EXECUTED","result":result},ensure_ascii=False,allow_nan=False))
    except (ValueError,TypeError,OverflowError,RecursionError,KeyError):
        print(json.dumps({"status":"REFUSED"}));return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
