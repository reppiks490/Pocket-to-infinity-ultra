"""One fixed local numerical operation per JSON request, no file or network reads."""
import sys,json
from meridian_sensor_ops import OPERATIONS
def main():
 try:
  raw=sys.stdin.buffer.read(131073)
  if len(raw)>131072:raise ValueError('input limit')
  x=json.loads(raw)
  if type(x) is not dict or set(x)!={'route','arguments'} or type(x['route']) is not str or x['route'] not in OPERATIONS:raise ValueError('route')
  out=OPERATIONS[x['route']](x['arguments'])
  print(json.dumps({'status':'EXECUTED','result':out},allow_nan=False));return 0
 except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
  print(json.dumps({'status':'REFUSED'}));return 3
if __name__=='__main__':raise SystemExit(main())
