"""Fixed allowlist, stdin JSON, no commands or external access."""
import json,sys
from w82_sequences import sequences
from w82_sequences.core import OPS
from pocket_executor import Refused
def checked(route,args):
 if route not in OPS:raise Refused('Unknown sequence operation')
 op=OPS[route];return op.call(op.validate(args))
if __name__=='__main__':
 try:
  assert len(sys.argv)==2
  data=sys.stdin.buffer.read(32769)
  if len(data)>32768:raise Refused('Input exceeds size limit')
  print(json.dumps(dict(status='EXECUTED',result=checked(sys.argv[1],json.loads(data))),allow_nan=False))
 except (Refused,ValueError,AssertionError):
  print(json.dumps(dict(status='REFUSED',result=None)))
