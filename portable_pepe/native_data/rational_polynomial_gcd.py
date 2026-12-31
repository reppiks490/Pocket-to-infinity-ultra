"""Bounded exact polynomial GCD over rational coefficients (ascending powers)."""
from fractions import Fraction
import re

TOKEN=re.compile(r"-?(?:0|[1-9][0-9]{0,7})")
def coeff(p):
    if type(p) is not list or len(p)!=2 or any(type(x) is not str or not TOKEN.fullmatch(x) or x=="-0" for x in p):
        raise ValueError("invalid coefficient")
    a,b=map(int,p)
    if b<=0:raise ValueError("denominator must be positive")
    return Fraction(a,b)
def trim(a):
    while len(a)>1 and a[-1]==0:a.pop()
    return a
def checked(x):
    if max(x.numerator.bit_length(),x.denominator.bit_length())>2048:
        raise ValueError("exact arithmetic limit")
    return x
def polynomial(v):
    if type(v) is not list or not 1<=len(v)<=9:raise ValueError("degree limit")
    return trim([coeff(p) for p in v])
def divrem(a,b):
    if b==[0]:raise ValueError("zero divisor")
    a=a[:];q=[Fraction(0)]*max(1,len(a)-len(b)+1)
    while a!=[0] and len(a)>=len(b):
        k=len(a)-len(b);v=checked(a[-1]/b[-1]);q[k]=v
        for j,x in enumerate(b):a[j+k]=checked(a[j+k]-checked(v*x))
        trim(a)
    return trim(q),a
def serialize(p):
    return [[str(x.numerator),str(x.denominator)] for x in p]
def gcd_exact(args):
    if type(args) is not dict or set(args)!={"left","right"}:raise ValueError("invalid input")
    left,right=polynomial(args["left"]),polynomial(args["right"])
    if left==right==[0]:raise ValueError("both polynomials zero")
    a,b=left,right
    while b!=[0]:
        _,r=divrem(a,b);a,b=b,r
    g=[checked(x/a[-1]) for x in a]
    l,lr=divrem(left,g);r,rr=divrem(right,g)
    if lr!=[0] or rr!=[0]:raise RuntimeError("internal residual")
    return {"gcd":serialize(g),"left_quotient":serialize(l),"right_quotient":serialize(r),"degree":len(g)-1}
