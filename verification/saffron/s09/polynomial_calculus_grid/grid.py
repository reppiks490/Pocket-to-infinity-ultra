"""Independent direct literal typed maximum projection, Decimal display reference."""
import csv,io,json,hashlib
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
from calculus_csv import export,read_rows
FIELDS=("kind","id","degree","detail","present","raw","state","exact","known_subtotal","full","unknown_degrees","required_weights","weight","display","residual","available")
def rounded(x):
    with localcontext() as c:
        c.prec=100
        return format((Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(".01"),rounding=ROUND_HALF_EVEN),"f")
def vis(x):
    s=rounded(F(x));return dict(display=s,residual=str(F(s)-F(x)),available=True)
def main():
    d=dict(coefficients=[{"value":"1"}]*32,bounds=["0","1"],places=2,mode="half_even")
    terms=[F(1,i+1) for i in range(32)];total=sum(terms);ind=sum(F(rounded(t)) for t in terms);r=rounded(total)
    reconcile=dict(independent_sum_display=rounded(ind),rounded_exact_display=r,display_sum_minus_rounded_exact=str(ind-F(r)))
    expect=[]
    for k,v in [("bounds",["0","1"]),("places",2),("mode","half_even"),("scope","Formal sparse polynomial; unknown coefficients are not assigned values, zero functional weights alone eliminate their influence."),("integral_reconciliation",reconcile)]:expect.append(dict(kind="summary",id=k,detail=v))
    for k in ("absent","null","blank","invalid","observed"):expect.append(dict(kind="state",state=k,detail=32 if k=="observed" else 0))
    for k,v,n in [("value_at_start",F(1),1),("value_at_end",F(32),32),("derivative_at_start",F(1),1),("derivative_at_end",F(496),31),("signed_integral",total,32)]:
        expect.append(dict(kind="functional",id=k,known_subtotal=str(v),full=str(v),unknown_degrees=[],required_weights=n,**vis(v)))
    for i in range(32):expect.append(dict(kind="coefficient",degree=i,present=True,raw="1",state="observed",exact="1",**vis(F(1))))
    for i in range(31):expect.append(dict(kind="derivative",degree=i,exact=str(i+1),**vis(F(i+1))))
    for i in range(33):
        v=F(1,i) if i else F(0);expect.append(dict(kind="primitive_zero_constant",degree=i,exact=str(v),**vis(v)))
    for i,v in enumerate(terms):expect.append(dict(kind="integral_term",degree=i,weight=str(v),exact=str(v),**vis(v)))
    raw=export(d);assert raw==export(d);g=list(csv.reader(io.StringIO(raw,newline="")));assert tuple(g[0])==FIELDS
    target=[[json.dumps(x.get(k),ensure_ascii=True,sort_keys=True,separators=(",",":")) for k in FIELDS] for x in expect];assert g[1:]==target and len(target)==143
    assert len(read_rows(raw))==143
    rejected=0
    for z in (raw.replace("kind,","wrong,",1),raw.replace("null","NaN",1),raw+"x\r\n"):
        try:read_rows(z)
        except ValueError:rejected+=1
    assert rejected==3
    m=[x[:] for x in target];m[-1][7]='"0"';assert m!=g[1:]
    return dict(rows=143,columns=16,exact_cells=2288,shape_refusals=rejected,wrong_value_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path("calculus_csv.py").read_bytes()).hexdigest(),scope="Independent literal formal polynomial maximum, no spreadsheet or installed host evidence")
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))
