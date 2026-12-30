import json,sys
from cli import checked
yes=no=0
for c in json.load(open(sys.argv[1])):
 try:actual=checked(c['route'],c['arguments'])
 except (ValueError,TypeError,KeyError,OverflowError):
  assert c['status']=='REFUSED',c;no+=1
 else:
  assert c['status']=='EXECUTED' and actual==c['result'],(c,actual);yes+=1
print(dict(positive=yes,refusal=no))
