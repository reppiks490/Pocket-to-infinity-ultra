"""Bounded JSON Schema compatibility for owner-reviewed existing MCP tools.
Supports explicit structural schemas, local definitions and compositions. Unsupported
constraints fail closed, including remote references and arbitrary regular expressions.
"""
import math,re
from decimal import Decimal
from pocket_executor import Refused,canonical
ALLOWED={"type","properties","required","additionalProperties","items","enum","const","minimum","maximum","minLength","maxLength","minItems","maxItems","description","title","default","$schema","$defs","definitions","$ref","anyOf","allOf","oneOf","exclusiveMinimum","exclusiveMaximum","minProperties","maxProperties","uniqueItems","prefixItems","multipleOf","examples","deprecated","readOnly","writeOnly"}
TYPES={"object","array","string","number","integer","boolean","null"}
MAX_SCHEMA_VISITS=8_192
MAX_VALIDATION_VISITS=8_192
class BudgetRefused(Refused):
    """Resource exhaustion is a hard refusal, never a failed union alternative."""

def equality_key(v):
    # JSON Schema uses value equality (1 == 1.0, but true != 1), including nested values.
    if v is None:return ("null",)
    if type(v) is bool:return ("bool",v)
    if type(v) in (int,float):return ("num",Decimal(str(v)))
    if type(v) is str:return ("str",v)
    if type(v) is list:return ("arr",tuple(equality_key(x) for x in v))
    if type(v) is dict:return ("obj",tuple(sorted((k,equality_key(x)) for k,x in v.items())))
    raise Refused("not a JSON value")
def validate_json(value,schema,depth=0):
    if len(canonical(schema))>131072:raise Refused("schema size bound")
    if len(canonical(value))>32768:raise Refused("input size bound")
    inspect_visits=0;validation_visits=0
    root=schema
    def ref(x):
        if not isinstance(x,str) or not x.startswith(("#/$defs/","#/definitions/")) or len(x)>512:raise Refused("only exact local definition references")
        v=root
        for k in x[2:].split("/"):
            if re.search(r"~(?![01])",k):raise Refused("invalid reference")
            k=k.replace("~1","/").replace("~0","~")
            if not isinstance(v,dict) or k not in v:raise Refused("missing local definition")
            v=v[k]
        return v
    def inspect(s,n,trail):
        nonlocal inspect_visits
        inspect_visits+=1
        if inspect_visits>MAX_SCHEMA_VISITS or n>20:raise BudgetRefused("schema inspection budget exceeded")
        if isinstance(s,bool):return
        if not isinstance(s,dict) or set(s)-ALLOWED:raise Refused("unsupported schema keyword; use a reviewed adapter")
        t=s.get("type")
        if t is not None and not (isinstance(t,str) and t in TYPES or isinstance(t,list) and 0<len(t)<=7 and all(isinstance(x,str) and x in TYPES for x in t) and len(set(t))==len(t)):raise Refused("unsupported type")
        if "$ref" in s:
            x=s["$ref"]
            if not isinstance(x,str) or x in trail:raise Refused("recursive schema reference")
            inspect(ref(x),n+1,trail|{x})
        for k in ("properties","$defs","definitions"):
            if k in s:
                if not isinstance(s[k],dict) or len(s[k])>1000:raise Refused("invalid properties")
                for v in s[k].values():inspect(v,n+1,trail)
        if "required" in s and (not isinstance(s["required"],list) or any(not isinstance(x,str) for x in s["required"]) or len(set(s["required"]))!=len(s["required"])):raise Refused("invalid required fields")
        for k in ("anyOf","allOf","oneOf","prefixItems"):
            if k in s:
                if not isinstance(s[k],list) or not 1<=len(s[k])<=32:raise Refused("invalid schema composition")
                for v in s[k]:inspect(v,n+1,trail)
        for k in ("additionalProperties","items"):
            if k in s:
                if s[k] is True:raise Refused("unconstrained values need reviewed adapter")
                inspect(s[k],n+1,trail)
        for k in ("minimum","maximum","exclusiveMinimum","exclusiveMaximum","multipleOf"):
            if k in s and (type(s[k]) not in (int,float) or not math.isfinite(s[k]) or (k=="multipleOf" and s[k]<=0)):raise Refused("invalid numeric schema constraint")
        for k in ("minLength","maxLength","minItems","maxItems","minProperties","maxProperties"):
            if k in s and (type(s[k]) is not int or not 0<=s[k]<=100000):raise Refused("invalid size constraint")
        if "enum" in s and (not isinstance(s["enum"],list) or not s["enum"]):raise Refused("invalid enum")
        if "uniqueItems" in s and type(s["uniqueItems"]) is not bool:raise Refused("invalid uniqueness constraint")
    inspect(schema,depth,set())
    def matchtype(v,t):
        return {"object":isinstance(v,dict),"array":isinstance(v,list),"string":isinstance(v,str),"number":type(v) in (int,float) and math.isfinite(v),"integer":type(v) is int,"boolean":type(v) is bool,"null":v is None}[t]
    def check(v,s,n):
        nonlocal validation_visits
        validation_visits+=1
        if validation_visits>MAX_VALIDATION_VISITS or n>20:raise BudgetRefused("schema validation budget exceeded")
        if s is False:raise Refused("false schema")
        if s is True:return
        if "$ref" in s:check(v,ref(s["$ref"]),n+1)
        t=s.get("type")
        if t is not None and not any(matchtype(v,x) for x in (t if isinstance(t,list) else [t])):raise Refused("type mismatch")
        for k in ("anyOf","allOf","oneOf"):
            if k in s:
                count=0
                for child in s[k]:
                    try:check(v,child,n+1);count+=1
                    except BudgetRefused:raise
                    except Refused:pass
                if (k=="anyOf" and count==0) or (k=="oneOf" and count!=1) or (k=="allOf" and count!=len(s[k])):raise Refused("schema composition mismatch")
        if "enum" in s and not any(equality_key(v)==equality_key(x) for x in s["enum"]):raise Refused("enum mismatch")
        if "const" in s and not (equality_key(v)==equality_key(s["const"])):raise Refused("const mismatch")
        if isinstance(v,dict) and (t is not None or any(x in s for x in ("properties","required","additionalProperties","minProperties","maxProperties"))):
            props=s.get("properties",{});extra=s.get("additionalProperties",False)
            if not s.get("minProperties",0)<=len(v)<=min(s.get("maxProperties",1000),1000) or set(s.get("required",[]))-set(v):raise Refused("object shape")
            for k,x in v.items():
                if k in props:check(x,props[k],n+1)
                elif extra is not False:check(x,extra,n+1)
                else:raise Refused("unapproved field")
        elif isinstance(v,list) and (t is not None or any(x in s for x in ("items","prefixItems","minItems","maxItems","uniqueItems"))):
            if not s.get("minItems",0)<=len(v)<=min(s.get("maxItems",1000),1000):raise Refused("array size")
            prefix=s.get("prefixItems",[])
            for i,x in enumerate(v):
                child=prefix[i] if i<len(prefix) else s.get("items",False);check(x,child,n+1)
            if s.get("uniqueItems") and len({equality_key(x) for x in v})!=len(v):raise Refused("duplicate array item")
        elif isinstance(v,str):
            if not s.get("minLength",0)<=len(v)<=min(s.get("maxLength",16000),16000):raise Refused("string length")
        elif type(v) in (int,float):
            if not math.isfinite(v) or not s.get("minimum",-1e100)<=v<=s.get("maximum",1e100) or ("exclusiveMinimum" in s and v<=s["exclusiveMinimum"]) or ("exclusiveMaximum" in s and v>=s["exclusiveMaximum"]):raise Refused("number range")
            if "multipleOf" in s:
                from decimal import Decimal,InvalidOperation
                try:
                    if Decimal(str(v))%Decimal(str(s["multipleOf"]))!=0:raise Refused("multipleOf")
                except InvalidOperation:raise Refused("multipleOf overflow") from None
    # A schema with no actual constraint must not become a generic grant.
    if isinstance(schema,dict) and not set(schema)&{"type","$ref","anyOf","allOf","oneOf","enum","const"}:raise Refused("missing schema type or constraint")
    check(value,schema,depth);return value
