import json,base64,hashlib,sys,re
from pathlib import Path
from document_ops import checked_rtf
# Restricted recognizer for only the fixed, inert output grammar; not a general RTF reader.
PREFIX=r'{\rtf1\ansi\uc1{\fonttbl{\f0 Arial;}}\f0\fs24\sa220 '
TOK=re.compile(r'\\(?:u(-?[0-9]+)\?|((?:par|line) )|([{}\\]))|([ -~])')
def extract(b):
 t=b.decode('ascii')
 if not t.startswith(PREFIX) or not t.endswith('}'):raise ValueError('envelope')
 text=t[len(PREFIX):-1];pos=0;units=[]
 while pos<len(text):
  m=TOK.match(text,pos)
  if not m:raise ValueError('token')
  pos=m.end()
  n,ctrl,esc,literal=m.groups()
  if n is not None:
   x=int(n)
   if not -32768<=x<=32767:raise ValueError('unit')
   units.append(x%65536)
  elif ctrl:units.append(10)
  elif esc:units.append(ord(esc))
  elif literal not in '{}\\':units.append(ord(literal))
  else:raise ValueError('raw brace')
 return b''.join(v.to_bytes(2,'little') for v in units).decode('utf-16-le')
cases=[]
for i,a,w in [
 ('mixed-text',dict(recipient='Éva',sender='林',address='10 Cedar Way\r\nSuite B',body=['Résumé {draft} \\ notes','e\u0301, 👩\u200d🔬, 東京, שלום','line one\r\nline two']), '10 Cedar Way\nSuite B\nDear Éva,\nRésumé {draft} \\ notes\ne\u0301, 👩\u200d🔬, 東京, שלום\nline one\nline two\nSincerely,\n林'),
 ('plain-letter',dict(recipient='Reader',sender='Writer',address='',body=['First.','Second.']),'Dear Reader,\nFirst.\nSecond.\nSincerely,\nWriter')]:
 r=checked_rtf(a);raw=base64.b64decode(r['file']['base64'],validate=True)
 got=dict(text=extract(raw),filename=r['file']['name'],mime=r['file']['mime'],paragraphs=r['paragraphs'],recipient=r['recipient'],integrity=len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256'])
 want=dict(text=w,filename='letter.rtf',mime='application/rtf',paragraphs=len(a['body']),recipient=a['recipient'],integrity=True)
 cases.append(dict(id=i,args=a,expected=want,actual=got,bytes=len(raw),artifact_sha256=hashlib.sha256(raw).hexdigest(),pass_=got==want))
 if i=='mixed-text': first=raw
for i,b in [('truncated-envelope',first[:-1]),('truncated-unicode',PREFIX.encode()+b'\\u123}'),('unpaired-unit',PREFIX.encode()+b'\\u-10179?}')]:
 try:extract(b);a='accepted'
 except (ValueError,UnicodeError):a='refused'
 cases.append(dict(id=i,scope='restricted recognizer only',expected='refused',actual=a,pass_=a=='refused'))
for i,a in [('blank-body',dict(recipient='A',sender='B',address='',body=[' '])),('recipient-newline',dict(recipient='A\nB',sender='C',address='',body=['Text']))]:
 try:checked_rtf(a);r='accepted'
 except ValueError:r='refused'
 cases.append(dict(id=i,scope='generator wrapper',args=a,expected='refused',actual=r,pass_=r=='refused'))
assert b'?' in first and '?' not in cases[0]['actual']['text'] # incorrect ANSI fallback-only extraction differs
print(json.dumps(dict(target_commit='daefae5d82e2f06337748607a132e0c2f0482b16',target_sha256=hashlib.sha256(Path('document_ops.py').read_bytes()).hexdigest(),python=sys.version,scope='fixed RTF text grammar only; not general document parser or rendered validation',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
