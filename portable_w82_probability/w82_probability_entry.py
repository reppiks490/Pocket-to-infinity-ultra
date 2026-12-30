"""Fixed bounded probability math; synthetic educational inputs only."""
from w82_probability import probability
from w82_probability.core import OPS,routes
from pocket_executor import Refused
NAMES=frozenset(OPS)
def checked(n,a):
    if n not in NAMES:raise Refused('Unknown probability operation')
    op=OPS[n]
    return op.call(op.validate(a))
