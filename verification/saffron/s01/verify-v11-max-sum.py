"""Maximum S01 adopted-source cancellation and ordering controls."""
from pathlib import Path
from fractions import Fraction
import hashlib,json
p=Path(__file__).with_name("saffron_sum_diagnostic.py")
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=="814eb6166e9d8b55f2a4037ed941974766addb43f405fe44089df5f46205fd98"
from saffron_sum_diagnostic import evaluate
B="999999999999999999.999999999999";E="0.000000000001"
a=[v for _ in range(16) for v in (B,E,"-"+B,"0")]
b=[v for _ in range(16) for v in (B,"-"+B)]+[E]*16+["0"]*16
assert len(a)==len(b)==64
reference=Fraction(16,10**12);binary_reference=Fraction.from_float(float(E))*16
def go(values,tol):
    raw=json.dumps({"values":values,"tolerance":tol},sort_keys=True,separators=(",",":")).encode()
    x=evaluate(raw);assert x["exact_sum"]==str(reference) and x["exact_binary_input_sum"]==str(binary_reference)
    assert x["input_representation_error"]==str(abs(binary_reference-reference))
    return {"input_sha256":sha(raw),"naive":x["naive"],"compensated":x["compensated"]}
first=go(a,E);second=go(b,E)
assert first["naive"]["value"]==0 and not first["naive"]["within_tolerance"]
assert second["naive"]["within_tolerance"]
assert first["compensated"]==second["compensated"] and first["compensated"]["within_tolerance"]
strict=go(a,"0");assert not strict["compensated"]["within_tolerance"]
try:evaluate(json.dumps({"values":a+["0"],"tolerance":E}).encode())
except ValueError:pass
else:raise AssertionError("65 elements accepted")
print(json.dumps({"grade":"actual isolated v11 adopted direct source; not host invocation",
 "source_sha256":sha(p.read_bytes()),"exact_sum":str(reference),"exact_binary_input_sum":str(binary_reference),
 "cancellation_order":first,"paired_order":second,"zero_tolerance_refused":not strict["compensated"]["within_tolerance"],
 "65_values_refused":True},indent=2,sort_keys=True))
