"""Nine fixed passive spreadsheet calculations. No I/O or external actions."""
import math,json
ARITIES={'sheet.sln':(3,),'sheet.syd':(4,),'sheet.ddb':(4,5),'sheet.effect':(2,),'sheet.nominal':(2,),'sheet.rri':(3,),'sheet.fvschedule':(2,),'sheet.pduration':(3,),'sheet.npv':(2,5)}
class Refused(ValueError):pass
def need(c):
    if not c:raise Refused('Invalid bounded spreadsheet arithmetic')
def number(v):return type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e12
def integer(v,lo,hi):return number(v) and lo<=v<=hi and int(v)==v
def rate(v):return number(v) and 0<=v<=1
def vector(v):return type(v) is list and 1<=len(v)<=64 and all(number(x) for x in v)
def log_ratio(fv,pv):
    return math.log1p((fv-pv)/pv) if abs(fv-pv)<=pv/2 else math.log(fv)-math.log(pv)
def compute(name,input):
    need(name in ARITIES and type(input) is dict and set(input)=={'args'} and type(input['args']) is list)
    a=input['args'];need(len(a) in ARITIES[name])
    try:need(len(json.dumps(input,separators=(',',':'),allow_nan=False).encode())<=8100)
    except (ValueError,TypeError,OverflowError,RecursionError):raise Refused('Invalid input') from None
    formula=name[6:].upper()
    if formula=='FVSCHEDULE':need(number(a[0]) and vector(a[1]))
    elif formula=='NPV' and len(a)==2 and type(a[1]) is list:need(number(a[0]) and vector(a[1]))
    else:need(all(number(v) for v in a))
    try:
        if formula in ('SLN','SYD','DDB'):
            cost,salvage,life=a[:3];need(cost>=salvage>=0 and integer(life,1,1200))
            if formula=='SLN':value=(cost-salvage)/life
            else:
                period=a[3];need(integer(period,1,life))
                if formula=='SYD':value=(cost-salvage)*2*(life-period+1)/(life*(life+1))
                else:
                    factor=a[4] if len(a)==5 else 2;need(0<factor<=3)
                    book=cost;value=0
                    for _ in range(int(period)):
                        value=max(0,min(book-salvage,book*factor/life));book-=value
        elif formula in ('EFFECT','NOMINAL'):
            r,n=a;need(rate(r) and r>0 and integer(n,1,365))
            value=math.expm1(n*math.log1p(r/n)) if formula=='EFFECT' else n*math.expm1(math.log1p(r)/n)
        elif formula=='RRI':
            n,pv,fv=a;need(integer(n,1,1200) and pv>0 and fv>0)
            value=math.expm1(log_ratio(fv,pv)/n)
        elif formula=='FVSCHEDULE':
            value,rates=a;need(all(rate(r) for r in rates))
            for r in rates:value*=1+r
        elif formula=='PDURATION':
            r,pv,fv=a;need(rate(r) and r>0 and pv>0 and fv>=pv);value=log_ratio(fv,pv)/math.log1p(r)
        elif formula=='NPV':
            r=a[0];need(rate(r));flows=a[1] if len(a)==2 and type(a[1]) is list else a[1:]
            value=sum(v/(1+r)**(i+1) for i,v in enumerate(flows))
        else:raise Refused('Unknown operation')
        need(math.isfinite(value))
        return {'formula':formula,'value':value}
    except (ArithmeticError,TypeError):raise Refused('Invalid numerical domain') from None
