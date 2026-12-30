import argparse,json
from calendar_ops import OPERATIONS
p=argparse.ArgumentParser();p.add_argument('route',choices=sorted(OPERATIONS));p.add_argument('--args',required=True);a=p.parse_args()
try:
    if len(a.args)>64000:raise ValueError('Bounded input')
    print(json.dumps({'status':'EXECUTED','result':OPERATIONS[a.route](json.loads(a.args))},ensure_ascii=False))
except (ValueError,TypeError,OverflowError,KeyError):print(json.dumps({'status':'REFUSED'}))
