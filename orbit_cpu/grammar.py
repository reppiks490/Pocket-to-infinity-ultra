"""Finite decimal output grammar for optional model answers."""
import re
from .assets import require

PREFIX=re.compile(r"-?(?:(?:0|[1-9][0-9]*)(?:\.[0-9]*)?)?")
DIGITS=list("0123456789")


def allowed(prefix,remaining):
    require(type(prefix) is str and len(prefix)<96 and PREFIX.fullmatch(prefix))
    require(type(remaining) is int and 1<=remaining<=96-len(prefix))
    if not prefix:
        return DIGITS+(["-"] if remaining>1 else [])
    if prefix=="-" or prefix.endswith("."):
        return list(DIGITS)
    choices=[""]  # stop
    if prefix not in ("0","-0"):
        choices+=DIGITS
    if remaining>1 and "." not in prefix:
        choices.append(".")
    return choices
