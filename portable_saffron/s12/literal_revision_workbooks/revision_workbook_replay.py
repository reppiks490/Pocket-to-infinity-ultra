import json,hashlib
from revision_workbooks import generate_pair
from test_revision_workbooks import audit,fixtures
d,_=fixtures();b=generate_pair(d);m=audit(d,b)
print(json.dumps(dict(bundle_bytes=len(b),bundle_sha256=hashlib.sha256(b).hexdigest(),sides=m['sides'],revision=m['revision'],scope='Known generated literal workbook output, independent value XML readback, actual isolated.'),sort_keys=True,indent=2))
