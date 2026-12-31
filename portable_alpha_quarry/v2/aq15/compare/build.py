from pathlib import Path
import hashlib,base64
here=Path(__file__).resolve().parent
p=(here/'model_pinned.js').read_bytes()
if hashlib.sha256(p).hexdigest()!='571b8a3b030ad41d08d60018a26f90949f429b454694643ca1bf149d56e93503':
    raise SystemExit('model pin mismatch')
js='\n'.join((p.decode('utf-8'),(here/'compare.js').read_text(),(here/'ui.js').read_text()))
if '</script' in js.lower():raise SystemExit('unsafe inline script marker')
hash64=base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
template=(here/'page.template.html').read_text()
assert template.count('__JS__')==1 and template.count('__JS_HASH__')==1
(here/'index.html').write_text(template.replace('__JS_HASH__',hash64).replace('__JS__',js))
