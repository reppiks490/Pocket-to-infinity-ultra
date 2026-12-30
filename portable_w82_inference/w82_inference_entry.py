"""Fixed anonymous educational inference; no external actions or data access."""
from w82_inference import inference
from w82_inference.core import OPS,routes
from pocket_executor import Refused
NAMES=frozenset(OPS)
def checked(n,a):
    if n not in NAMES:raise Refused('Unknown inference operation')
    op=OPS[n]
    return op.call(op.validate(a))
