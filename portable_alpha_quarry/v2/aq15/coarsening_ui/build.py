from pathlib import Path
from hashlib import sha256
from base64 import b64encode
p=Path(__file__).resolve().parent
model=(p/'coarsening.js').read_bytes()
assert sha256(model).hexdigest()=='b4bdd7fea25a4cfe192b757558f0411ca977e0d3381c31c72e2386ee1cb5d6f5'
s='\n'.join((p/n).read_text() for n in ('coarsening.js','workbench.js','app.js'))
assert '</script' not in s.lower()
t=(p/'template.html').read_text();assert t.count('@SCRIPT@')==t.count('@HASH@')==1
(p/'index.html').write_text(t.replace('@HASH@',b64encode(sha256(s.encode()).digest()).decode()).replace('@SCRIPT@',s))
