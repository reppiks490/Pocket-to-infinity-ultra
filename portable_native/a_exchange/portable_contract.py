import json

MAX_INPUT = 32768

class Refused(ValueError):
    pass

def canonical(v):
    return json.dumps(v, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()
