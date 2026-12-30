"""Fixed three-operation interface for bounded JSON input."""
import sys,json
from locale_number_ops import OPERATIONS
def checked(route,args):
 if route not in OPERATIONS:raise ValueError('Unknown route')
 return OPERATIONS[route](args)
if __name__=='__main__':
 try:
  data=sys.stdin.buffer.read(32769)
  if len(data)>32768 or len(sys.argv)!=2:raise ValueError('Invalid request')
  result=checked(sys.argv[1],json.loads(data))
  print(json.dumps(dict(status='EXECUTED',result=result),ensure_ascii=False,allow_nan=False))
 except (ValueError,TypeError,KeyError,OverflowError):
  print(json.dumps(dict(status='REFUSED',result=None)))
