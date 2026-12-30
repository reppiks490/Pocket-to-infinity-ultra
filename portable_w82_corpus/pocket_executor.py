"""Local compatibility definitions, not a generic executor."""
import json
class Refused(ValueError):
    pass
def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
