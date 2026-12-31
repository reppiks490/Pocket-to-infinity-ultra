from fractions import Fraction as F
from random import Random
import json
from rational_polynomial_gcd import gcd_exact
rng=Random(411)
def mul(a,b):
    p=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):p[i+j]+=x*y
    return p
def enc(a):return [[str(x.numerator),str(x.denominator)] for x in a]
def dec(a):return [F(int(x),int(y)) for x,y in a]
def check(a,b,g):
    r=gcd_exact({"left":enc(a),"right":enc(b)})
    assert dec(r["gcd"])==g and r["degree"]==len(g)-1
    assert mul(g,dec(r["left_quotient"]))==a or a==[0] and all(x==0 for x in dec(r["left_quotient"]))
    assert mul(g,dec(r["right_quotient"]))==b or b==[0] and all(x==0 for x in dec(r["right_quotient"]))
positive=negative=0
for _ in range(220):
    g=[F(1)]
    for __ in range(rng.randint(0,5)):g=mul(g,[F(rng.randint(-4,4),rng.randint(1,3)),F(1)])
    a,b=rng.sample(range(-6,7),2)
    l=mul(g,[F(-a),F(1)]);r=mul(g,[F(-b),F(1)])
    l=[x*F(2,3) for x in l]
    r=[x*F(-3,2) for x in r]
    check(l,r,g);check(r,l,g);positive+=2
for a,b,g in [([F(0)],[F(-2),F(4)],[F(-1,2),F(1)]),([F(5)],[F(0)],[F(1)]),([F(1)],[F(2)],[F(1)]),([F(1),F(2)],[F(1),F(2)],[F(1,2),F(1)])]:
    check(a,b,g);positive+=1
good=[["1","1"]]
bad=[{},{"left":[["0","1"]],"right":[["0","1"]]}, {"left":[],"right":good}, {"left":good*10,"right":good}, {"left":[["1","0"]],"right":good},{"left":[["1","-2"]],"right":good},{"left":[[1,"1"]],"right":good},{"left":[["01","1"]],"right":good},{"left":[["-0","1"]],"right":good},{"left":[["123456789","1"]],"right":good},{"left":good,"right":good,"extra":True}]
for a in bad:
    try:gcd_exact(a)
    except ValueError:negative+=1
    else:raise AssertionError("input accepted")
print(json.dumps({"positive":positive,"refusals":negative,"seed":411,"scope":"Rational textbook polynomial arithmetic only"}))
