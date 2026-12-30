"""Bounded, data-only configuration and static Python structure helpers."""
import ast
import datetime as dt
from decimal import Decimal
import hashlib
import json
import math
import tomllib

MAX_NODES=5000
RESERVED={'__proto__','prototype','constructor'}
TYPES={'object','array','string','integer','number','boolean','null'}
def require(ok):
    if not ok:raise ValueError('invalid bounded configuration')
def fields(x,required,optional=()):
    require(type(x) is dict and set(required)<=set(x)<=set(required)|set(optional))
def string(s,maxlen=400):
    require(type(s) is str and len(s)<=maxlen and len(s.encode('utf8'))<=maxlen*4 and '\0' not in s)
    return s
def key(s):require(string(s,200) not in RESERVED)
def kind(x):
    return {dict:'object',list:'array',str:'string',int:'integer',float:'number',bool:'boolean',type(None):'null'}[type(x)]
def walk(x):
    stack=[(x,0)];count=0
    while stack:
        v,d=stack.pop();count+=1;require(count<=MAX_NODES and d<=20)
        t=kind(v)
        if t=='object':
            for k,y in v.items():key(k);stack.append((y,d+1))
        elif t=='array':stack.extend((y,d+1) for y in v)
        elif t=='string':string(v,20000)
        elif t=='integer':require(abs(v)<=9007199254740991)
        elif t=='number':require(math.isfinite(v) and abs(v)<=1e100)
    return count
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':'))
def digest(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def esc(s):return s.replace('~','~0').replace('/','~1')
def python_outline(a):
    fields(a,('source',));s=string(a['source'],50000);require(len(s.splitlines())<=1500)
    tree=ast.parse(s,mode='exec')
    require(sum(1 for _ in ast.walk(tree))<=8000)
    symbols=[];imports=[]
    def visit(body,scope=(),depth=0):
        require(depth<=16)
        for n in body:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                name='.'.join((*scope,n.name))
                entry={'name':name,'kind':'class' if isinstance(n,ast.ClassDef) else 'async_function' if isinstance(n,ast.AsyncFunctionDef) else 'function','line_start':n.lineno,'line_end':n.end_lineno}
                if not isinstance(n,ast.ClassDef):
                    args=n.args
                    entry['parameters']=[x.arg for x in (*args.posonlyargs,*args.args,*args.kwonlyargs)]
                    entry['vararg']=args.vararg.arg if args.vararg else None;entry['kwarg']=args.kwarg.arg if args.kwarg else None
                symbols.append(entry)
                if isinstance(n,ast.ClassDef):visit(n.body,(*scope,n.name),depth+1)
            elif isinstance(n,(ast.Import,ast.ImportFrom)):
                imports.append({'scope':'.'.join(scope),'line':n.lineno,'module':n.module if isinstance(n,ast.ImportFrom) else None,'relative_level':n.level if isinstance(n,ast.ImportFrom) else 0,'names':[{'name':v.name,'alias':v.asname} for v in n.names]})
    visit(tree.body);require(len(symbols)+len(imports)<=500)
    return {'source_sha256':digest(s),'symbols':symbols,'imports':imports,'scope':'DIRECT MODULE AND CLASS DECLARATIONS ONLY; NO EXECUTION OR IMPORT'}
def toml_decode(a):
    fields(a,('text',));s=string(a['text'],50000)
    def finite_float(raw):
        value=float(raw)
        require(math.isfinite(value) and (value!=0 or Decimal(raw.replace("_",""))==0))
        return value
    data=tomllib.loads(s,parse_float=finite_float)
    # Dates are preserved as explicitly typed values; reject collision with the reserved tag.
    def convert(v,depth=0):
        require(depth<=20)
        if type(v) is dict:
            require('$toml_type' not in v)
            return {k:convert(x,depth+1) for k,x in v.items()}
        if type(v) is list:return [convert(x,depth+1) for x in v]
        if isinstance(v,(dt.datetime,dt.date,dt.time)):
            t='offset_datetime' if isinstance(v,dt.datetime) and v.tzinfo is not None else 'local_datetime' if isinstance(v,dt.datetime) else 'local_date' if isinstance(v,dt.date) else 'local_time'
            return {'$toml_type':t,'iso':v.isoformat()}
        return v
    result=convert(data);walk(result)
    return {'source_sha256':digest(s),'data':result,'temporal_encoding':'tagged_iso8601','scope':'TOML 1.0 read only'}
def json_profile(a):
    fields(a,('data',));v=a['data'];total=walk(v);counts={t:0 for t in sorted(TYPES)}
    depths=[(v,0)];maxdepth=0
    while depths:
        x,d=depths.pop();counts[kind(x)]+=1;maxdepth=max(maxdepth,d)
        if type(x) is dict:depths.extend((y,d+1) for y in x.values())
        if type(x) is list:depths.extend((y,d+1) for y in x)
    top=[{'key':k,'type':kind(x)} for k,x in sorted(v.items())] if type(v) is dict else []
    return {'canonical_sha256':digest(canonical(v)),'node_count':total,'max_depth':maxdepth,'type_counts':counts,'root_type':kind(v),'top_level_fields':top}
def schema_check(a):
    fields(a,('data','schema'));data=a['data'];schema=a['schema'];walk(data);walk(schema)
    def validate_schema(s,d=0):
        require(d<=12);fields(s,('type',),('properties','required','additionalProperties','items'))
        t=s['type'];require(type(t) is str and t in TYPES)
        if t=='object':
            require('items' not in s)
            p=s.get('properties',{});r=s.get('required',[])
            require(type(p) is dict and type(r) is list and all(type(k) is str for k in r) and len(r)==len(set(r)) and set(r)<=set(p) and type(s.get('additionalProperties',True)) is bool)
            for c in p.values():validate_schema(c,d+1)
        elif t=='array':
            require(set(s)=={'type','items'});validate_schema(s['items'],d+1)
        else:require(set(s)=={'type'})
    validate_schema(schema)
    errors=[]
    def err(path,code,**details):
        require(len(errors)<500);errors.append({'path':path,'code':code,**details})
    def check(x,s,p=''):
        actual=kind(x);expected=s['type']
        if actual!=expected and not(expected=='number' and actual=='integer'):err(p,'TYPE',expected=expected,actual=actual);return
        if actual=='object':
            props=s.get('properties',{})
            for k in sorted(set(s.get('required',[]))-set(x)):err(p+'/'+esc(k),'MISSING')
            for k,v in sorted(x.items()):
                if k in props:check(v,props[k],p+'/'+esc(k))
                elif not s.get('additionalProperties',True):err(p+'/'+esc(k),'EXTRA')
        elif actual=='array':
            for i,v in enumerate(x):check(v,s['items'],p+'/'+str(i))
    check(data,schema)
    return {'valid':not errors,'errors':errors,'data_sha256':digest(canonical(data)),'schema_sha256':digest(canonical(schema)),'scope':'Restricted explicit structural schema; not full JSON Schema'}
def pointer(p):
    string(p,1000);require(p.startswith('/'));tokens=[]
    for t in p.split('/')[1:]:
        i=0;k=''
        while i<len(t):
            if t[i]=='~':
                require(i+1<len(t) and t[i+1] in '01');k+='~' if t[i+1]=='0' else '/';i+=2
            else:k+=t[i];i+=1
        key(k);tokens.append(k)
    require(len(tokens)<=20);return tokens
def locate(v,k):
    if type(v) is dict:require(k in v);return v[k]
    require(type(v) is list and k.isascii() and k.isdigit() and len(k)<=4 and (k=='0' or not k.startswith('0')) and int(k)<len(v))
    return v[int(k)]
def patch_preview(a):
    fields(a,('data','edits'));data=a['data'];walk(data);edits=a['edits'];walk(edits)
    require(type(edits) is list and 1<=len(edits)<=100)
    before=canonical(data);out=json.loads(before);results=[]
    for e in edits:
        require(type(e) is dict and type(e.get('op')) is str)
        op=e['op'];require(op in ('add','remove','replace','test'))
        fields(e,('op','path')+({'add':('value',),'remove':('expected',),'replace':('expected','value'),'test':('expected',)}[op]))
        parts=pointer(e['path']);parent=out
        for k in parts[:-1]:parent=locate(parent,k)
        k=parts[-1]
        if op=='add':
            require(type(parent) is dict and k not in parent);parent[k]=e['value']
        else:
            old=locate(parent,k);require(canonical(old)==canonical(e['expected']))
            if op=='remove':require(type(parent) is dict);del parent[k]
            elif op=='replace':
                parent[k if type(parent) is dict else int(k)]=e['value']
        results.append({'op':op,'path':e['path'],'status':'MATCHED' if op=='test' else 'PREVIEWED'})
    walk(out)
    return {'original_sha256':digest(before),'preview_sha256':digest(canonical(out)),'preview':out,'edits':results,'scope':'In-memory only; no files written. Exact preconditions; arrays replace/test only.'}
OPERATIONS={'code.python_outline':python_outline,'config.toml_decode':toml_decode,'config.json_profile':json_profile,'config.schema_check':schema_check,'config.patch_preview':patch_preview}
