"""One bounded JSON request on stdin, exact local route only."""
import json,sys
from annuity import calculate
try:
 buf=sys.stdin.buffer.read(8193)
 if len(buf)>8192:raise ValueError("Input too large")
 x=json.loads(buf);assert type(x) is dict and set(x)=={'route','arguments'}
 print(json.dumps({'status':'EXECUTED','result':calculate(x['route'],x['arguments'])},allow_nan=False))
except (AssertionError,ValueError,TypeError,ArithmeticError,RecursionError):
 print(json.dumps({'status':'REFUSED','result':None}))
