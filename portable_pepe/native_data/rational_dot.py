"""Exact bounded rational dot product; pure local arithmetic."""
import re
from fractions import Fraction

def rational_dot(args):
    def refuse():
        raise ValueError("Invalid bounded rational dot product input")
    if type(args) is not dict or set(args) != {"left","right"}:
        refuse()
    left,right=args["left"],args["right"]
    if type(left) is not list or type(right) is not list or not 1 <= len(left) <= 32 or len(left)!=len(right):
        refuse()
    def parse(t):
        if type(t) is not list or len(t)!=2 or type(t[0]) is not str or type(t[1]) is not str:
            refuse()
        if re.fullmatch(r"0|-?[1-9][0-9]{0,9}",t[0]) is None or re.fullmatch(r"[1-9][0-9]{0,9}",t[1]) is None:
            refuse()
        n,d=int(t[0]),int(t[1])
        if not -10**9<=n<=10**9 or d>10**9:
            refuse()
        return Fraction(n,d)
    result=sum((parse(a)*parse(b) for a,b in zip(left,right)),Fraction(0))
    return {"numerator":str(result.numerator),"denominator":str(result.denominator),"terms":len(left),"scope":"EXACT_RATIONAL_DOT_PRODUCT"}
