"""Reviewed, conservative shape preflight for common deterministic workflow consumers.
Known-type mismatch is a proof of invalid input; an unknown path or route is deferred
to normal execution validation. Does not call producers, create grants or read network.
"""
import math,re
from pocket_executor import Refused
INPUTS={
 'math.summary':{'values':'number_array'},
 'math.quantile':{'values':'number_array','q':'unit_interval'},
 'math.correlation':{'x':'paired_array','y':'paired_array'},
 'math.linear_fit':{'x':'paired_array','y':'paired_array'},
 'math.sha256':{'text':'text'},
 'text.metrics':{'text':'text'},
 'text.lines':{'text':'text','start':'line_start','limit':'line_limit'},
}
OUTPUTS={
 'math.summary':{'/count':'integer','/minimum':'number','/maximum':'number','/mean':'number','/median':'number','/population_stddev':'number'},
 'math.quantile':{'/quantile':'number'},
 'math.correlation':{'/correlation':'number'},
 'math.linear_fit':{'/slope':'number','/intercept':'number','/r_squared':'number'},
 'math.sha256':{'/sha256':'string','/bytes':'integer'},
 'text.metrics':{'/bytes':'integer','/characters':'integer','/words':'integer','/lines':'integer'},
 'text.lines':{'/lines':'string_array','/total':'integer'},
 'math.returns':{'/returns':'number_array'},
 'math.normalize':{'/values':'number_array'},'math.cumulative':{'/values':'number_array'},'math.zscore':{'/values':'number_array'},
 'math.moving_average':{'/values':'number_array'},'math.ema':{'/values':'number_array'},'math.difference':{'/values':'number_array'},
 'math.rolling_minmax':{'/minimum':'number_array','/maximum':'number_array'},
 'math.drawdown':{'/values':'number_array','/maximum_drawdown':'number'},
 'math.histogram':{'/counts':'integer_array','/underflow':'integer','/overflow':'integer'},
 'math.lag':{'/values':'nullable_number_array'},'data.deduplicate':{'/items':'array','/removed':'integer'},

}
def source_type(ref,by):
    producer=by[ref['$ref']];route=producer['route'];path=ref['path']
    if route not in OUTPUTS:return None
    if not path:return 'object'
    parts=path[1:].split('/');known=OUTPUTS[route].get('/'+parts[0])
    for k in parts[1:]:
        if known is None or known=='object':return None
        if known in ('array','string_array','number_array','integer_array','nullable_number_array'):
            if not re.fullmatch(r"0|[1-9][0-9]*",k) or len(k)>=8:raise Refused('Known workflow array reference has invalid index')
            if known=='nullable_number_array':
                period=producer['arguments'].get('period')
                known=('null' if int(k)<period else 'number') if type(period) is int and period>0 else 'nullable_number'
            else:known={'array':None,'string_array':'string','number_array':'number','integer_array':'integer'}[known]
        else:raise Refused('Known workflow scalar reference cannot have a child')
    return known
def is_ref(v):return isinstance(v,dict) and '$ref' in v
def compatible(known,want):
    if known is None:return True
    if want in ('number','unit_interval','line_start','line_limit'):return known in ('number','integer','nullable_number')
    if want in ('number_array','paired_array'):return known in ('number_array','integer_array','array')
    if want=='text':return known=='string'
    return known==want
def checked(v,want,by):
    if is_ref(v):
        if not compatible(source_type(v,by),want):raise Refused('Known workflow reference type mismatch')
        return
    if want in ('number_array','paired_array'):
        if not isinstance(v,list) or not (2 if want=='paired_array' else 1)<=len(v)<=1000:raise Refused('Invalid workflow literal array shape')
        for x in v:checked(x,'number',by)
    elif want=='text':
        if not isinstance(v,str) or len(v)>16000:raise Refused('Invalid workflow literal text')
    elif want in ('line_start','line_limit'):
        if type(v) is not int or not 1<=v<=(16001 if want=='line_start' else 100):raise Refused('Invalid workflow literal bound')
    elif want in ('number','unit_interval'):
        if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e100 or want=='unit_interval' and not 0<=v<=1:raise Refused('Invalid workflow literal number')
def typed_template(route,args,by):
    """True only when a reviewed consumer shape was checked; never proof of full validity."""
    if route not in INPUTS:return False
    if is_ref(args):
        if not compatible(source_type(args,by),'object'):raise Refused('Known workflow reference must be argument object')
        return True
    schema=INPUTS[route]
    if set(args)!=set(schema):raise Refused('Invalid workflow argument fields')
    for k,want in schema.items():checked(args[k],want,by)
    if route in ('math.linear_fit','math.correlation') and isinstance(args['x'],list) and isinstance(args['y'],list) and len(args['x'])!=len(args['y']):raise Refused('Paired workflow arrays differ in length')
    return True
def branch_preflight(when,by):
    if when and source_type(when,by) in ('object','array','string_array','number_array','integer_array','nullable_number_array'):raise Refused('Known workflow branch output is not scalar')
