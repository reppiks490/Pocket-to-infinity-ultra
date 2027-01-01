"""Source-pinned bounded spreadsheet formula routes from the reviewed F branch."""
import sys,pathlib,json,math
from pocket_executor import Route,Refused
from schema_extended import validate_json
ROOT=pathlib.Path(__file__).resolve().parent.parent/'native_sheet'
sys.path.insert(0,str(ROOT.parent))
from native_sheet.adapter import TOOLS,EXAMPLES
def validate(a,schema):
 validate_json(a,schema)
 # Reject unsafe or excessive nested input prior to execution. Shape and limits
 # mirror the original reviewed evaluator.
 args=a['args'];count=0
 def check(v,depth):
  nonlocal count
  count+=1
  if count>768:raise Refused('spreadsheet cell budget exceeded')
  if isinstance(v,list):
   if depth>=2 or len(v)>64:raise Refused('bounded range required')
   for x in v:check(x,depth+1)
  elif type(v) is str:
   if len(v)>256 or any(0xD800<=ord(c)<=0xDFFF for c in v):raise Refused('invalid bounded text cell')
  elif v is not None and type(v) is not bool and (type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e12):raise Refused('invalid number cell')
 for v in args:check(v,0)
 if len(json.dumps(a,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())>8100:raise Refused('spreadsheet input exceeds bound')
 return a
def routes():
 def run(a,http,f):
  try:return f(a)
  except (TypeError,ValueError,UnicodeError) as e:raise Refused('spreadsheet formula refused') from None
 return {name:Route(desc,'Formula.js 4.6.1 reviewed F branch','local_compute',lambda a,http,f=f:run(a,http,f),lambda a,schema=schema:validate(a,schema),input_schema=schema) for name,(desc,schema,f) in TOOLS.items()}
