"""Exact determinant of a bounded square matrix of rational pairs."""
from fractions import Fraction
import json,re,sys
def fraction(x):
    if type(x) is not list or len(x)!=2 or any(type(i) is not str for i in x):raise ValueError()
    a,b=x
    if not re.fullmatch(r"0|-?[1-9][0-9]{0,6}",a) or not re.fullmatch(r"[1-9][0-9]{0,6}",b):raise ValueError()
    n,d=int(a),int(b)
    if abs(n)>10**6 or d>10**6:raise ValueError()
    return Fraction(n,d)
def determinant(a):
    if type(a) is not dict or set(a)!={"matrix"}:raise ValueError()
    raw=a["matrix"]
    if type(raw) is not list or not 1<=len(raw)<=8 or any(type(row) is not list or len(row)!=len(raw) for row in raw):raise ValueError()
    m=[[fraction(v) for v in row] for row in raw];n=len(m);value=Fraction(1)
    for k in range(n):
        pivot=next((i for i in range(k,n) if m[i][k]),None)
        if pivot is None:value=Fraction(0);break
        if pivot!=k:m[k],m[pivot]=m[pivot],m[k];value=-value
        p=m[k][k];value*=p
        for i in range(k+1,n):
            f=m[i][k]/p
            for j in range(k+1,n):m[i][j]-=f*m[k][j]
            m[i][k]=Fraction(0)
    return {"numerator":str(value.numerator),"denominator":str(value.denominator),"dimension":n,"singular":value==0,"scope":"exact rational determinant"}
def unique(p):
    d={}
    for k,v in p:
        if k in d:raise ValueError()
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        print(json.dumps(determinant(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
