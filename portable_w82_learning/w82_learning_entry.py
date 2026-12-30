"""Bounded numerical transformations, no external actions or model runtime."""
from w82_learning import learning
from w82_learning.core import OPS,routes
from pocket_executor import Refused
NAMES=frozenset(OPS)
def checked(n,a):
    if n not in NAMES:raise Refused('Unknown local learning operation')
    op=OPS[n]
    return op.call(op.validate(a))
