"""Fixed educational and ordinary measurement arithmetic; exact rationals."""
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
from math import isqrt
import re
# Each entry represents base units per unit and a base-unit offset.
UNITS={}
def family(name,entries):
    for k,v in entries.items():UNITS[k]=(name,F(v),F(0))
family('length',{'m':'1','cm':'0.01','mm':'0.001','km':'1000','in':'0.0254','ft':'0.3048','yd':'0.9144'})
family('mass',{'kg':'1','g':'0.001','mg':'0.000001','lb':'0.45359237','oz':'0.028349523125'})
family('area',{'m2':'1','cm2':'0.0001','mm2':'0.000001','in2':'0.00064516','ft2':'0.09290304'})
family('volume',{'L':'1','mL':'0.001','m3':'1000','cm3':'0.001'})
family('time',{'s':'1','min':'60','h':'3600'})
family('temperature_interval',{'delta_K':'1','delta_C':'1','delta_F':F(5,9)})
UNITS.update({'K':('temperature_absolute',F(1),F(0)),'C':('temperature_absolute',F(1),F('273.15')),'F':('temperature_absolute',F(5,9),F('273.15')-F(160,9))})
def req(ok):
    if not ok:raise ValueError('unsupported bounded measurement')
def fields(a,required):req(type(a) is dict and set(a)==set(required))
def integer(x,lo,hi):req(type(x) is int and lo<=x<=hi);return x
def number(s):
    req(type(s) is str and re.fullmatch(r'-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,12})?',s) is not None)
    return F(s)
def unit(x):req(type(x) is str and x in UNITS);return UNITS[x]
def convert_value(v,source,target,interval=False):
    dim,scale,offset=unit(source);other,mult,shift=unit(target);req(dim==other)
    if interval:return v*scale/mult
    base=v*scale+offset
    if dim=='temperature_absolute':req(base>=0)
    return (base-shift)/mult
def places(a):return integer(a['places'],0,12)
def format_scaled(n,p):
    sign='-' if n<0 else '';n=abs(n);s=str(n)
    return sign+s if p==0 else sign+s.zfill(p+1)[:-p]+'.'+s.zfill(p+1)[-p:]
def round_even(v,p):
    scaled=abs(v)*10**p;q,r=divmod(scaled.numerator,scaled.denominator)
    if 2*r>scaled.denominator or (2*r==scaled.denominator and q%2):q+=1
    return format_scaled(-q if v<0 else q,p)
def exact(v,p):return {'numerator':str(v.numerator),'denominator':str(v.denominator),'display':round_even(v,p)}
def convert(a):
    fields(a,('value','from_unit','to_unit','places'));v=number(a['value']);p=places(a);x=convert_value(v,a['from_unit'],a['to_unit'])
    return {'from_unit':a['from_unit'],'to_unit':a['to_unit'],'dimension':unit(a['to_unit'])[0],'converted':exact(x,p),'rounding':'half_even','places':p}
def summarize(a):
    fields(a,('items','to_unit','places'));target=a['to_unit'];dim=unit(target)[0];p=places(a);items=a['items'];req(type(items) is list and 1<=len(items)<=1000)
    vals=[];missing=0
    for item in items:
        fields(item,('value','unit'));req(unit(item['unit'])[0]==dim)
        if item['value'] is None:missing+=1
        else:vals.append(convert_value(number(item['value']),item['unit'],target))
    total=sum(vals,F(0))
    return {'unit':target,'dimension':dim,'count':len(vals),'missing':missing,'sum':exact(total,p) if vals and dim!='temperature_absolute' else None,'mean':exact(total/len(vals),p) if vals else None,'min':exact(min(vals),p) if vals else None,'max':exact(max(vals),p) if vals else None,'rounding':'half_even','scope':'Unweighted compatible units; no sum for absolute temperature or all-missing data'}
def root_display(v,p):
    req(v>=0);scaled=v*10**(2*p);q=isqrt(scaled.numerator//scaled.denominator)
    midpoint=F(2*q+1,2)**2
    if scaled>midpoint or (scaled==midpoint and q%2):q+=1
    return format_scaled(q,p)
def uncertainty(a):
    fields(a,('items','to_unit','places'));target=a['to_unit'];dim=unit(target)[0];req(dim!='temperature_absolute');p=places(a)
    items=a['items'];req(type(items) is list and 1<=len(items)<=1000)
    total=F(0);variance=F(0)
    for item in items:
        fields(item,('value','standard_uncertainty','unit'));v=number(item['value']);u=number(item['standard_uncertainty']);req(u>=0)
        total+=convert_value(v,item['unit'],target);v0=convert_value(u,item['unit'],target,True);variance+=v0*v0
    n=isqrt(variance.numerator);d=isqrt(variance.denominator)
    rational=F(n,d) if n*n==variance.numerator and d*d==variance.denominator else None
    return {'unit':target,'count':len(items),'sum':exact(total,p),'variance_exact':{'numerator':str(variance.numerator),'denominator':str(variance.denominator)},'standard_uncertainty_display':root_display(variance,p),'standard_uncertainty_exact':None if rational is None else exact(rational,p),'rounding':'half_even','scope':'Independent additive standard uncertainties (root sum of squares); not correlated, calibration or safety certification'}
def significant(a):
    fields(a,('value','digits'));number(a['value']);n=integer(a['digits'],1,12)
    with localcontext() as ctx:
        ctx.prec=50;ctx.rounding=ROUND_HALF_EVEN
        v=Decimal(a['value']);v=abs(v) if not v else v
        exponent=v.adjusted() if v else 0
        rounded=v.quantize(Decimal(1).scaleb(exponent-n+1))
        # Normalize scale after rounding carries to next power of ten.
        if rounded:rounded=rounded.quantize(Decimal(1).scaleb(rounded.adjusted()-n+1))
        if not rounded:rounded=abs(rounded)
        scientific=f'{rounded:.{n-1}E}'
        return {'value':a['value'],'digits':n,'decimal_display':format(rounded,'f'),'scientific_display':scientific,'rounding':'half_even','scope':'Explicit requested significant digits; not inferred measurement precision'}
def tolerance(a):
    fields(a,('items','to_unit','lower','upper','places'));target=a['to_unit'];dim=unit(target)[0];p=places(a);lo=number(a['lower']);hi=number(a['upper']);req(lo<=hi)
    if dim=='temperature_absolute':convert_value(lo,target,target)
    items=a['items'];req(type(items) is list and 1<=len(items)<=1000)
    records=[];counts={'within':0,'outside':0,'overlaps_boundary':0}
    for i,it in enumerate(items):
        fields(it,('value','half_width','unit'));v=convert_value(number(it['value']),it['unit'],target);w=number(it['half_width']);req(w>=0);w=convert_value(w,it['unit'],target,True)
        a0,b0=v-w,v+w
        if dim=='temperature_absolute':convert_value(a0,target,target)
        status='within' if lo<=a0 and b0<=hi else 'outside' if b0<lo or hi<a0 else 'overlaps_boundary'
        counts[status]+=1;records.append({'index':i,'nominal':exact(v,p),'interval_lower':exact(a0,p),'interval_upper':exact(b0,p),'status':status})
    return {'unit':target,'lower':exact(lo,p),'upper':exact(hi,p),'counts':counts,'items':records,'rounding':'half_even','scope':'Exact interval classification versus caller limits; descriptive only, not a compliance or safety decision'}
def scale_drawing(a):
    fields(a,('actual_length','actual_unit','drawing_unit','drawing_parts','actual_parts','places'))
    req(unit(a['actual_unit'])[0]==unit(a['drawing_unit'])[0]=='length')
    v=number(a['actual_length']);req(v>=0);p=places(a)
    num=integer(a['drawing_parts'],1,1000000);den=integer(a['actual_parts'],1,1000000);ratio=F(num,den)
    converted=convert_value(v,a['actual_unit'],a['drawing_unit'])
    return {'drawing_unit':a['drawing_unit'],'scale':{'drawing_parts':ratio.numerator,'actual_parts':ratio.denominator},'drawing_length':exact(converted*ratio,p),'actual_length_in_drawing_unit':exact(converted,p),'rounding':'half_even','scope':'Ordinary drawing-scale conversion, no physical design or safety certification'}
OPERATIONS={'measure.convert':convert,'measure.summarize':summarize,'measure.independent_sum':uncertainty,'measure.significant_round':significant,'measure.tolerance_check':tolerance,'measure.scale_drawing':scale_drawing}
