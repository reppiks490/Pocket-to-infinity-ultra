import json
class Refused(ValueError):pass
def fields(args,required,optional=()):
    if type(args) is not dict or set(args)-set(required)-set(optional) or set(required)-set(args):raise Refused('fields')
    if len(json.dumps(args,allow_nan=False,ensure_ascii=False).encode())>240000:raise Refused('input bound')
    return args
