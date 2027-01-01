"""Fixed synthetic ordinal-stratum typed quality evidence contract."""
import collections,hashlib,json,math,sys
from fractions import Fraction
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l01/schema_drift.py', 6188, 'ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9'))
MAX_INPUT=1024*1024
MAX_ROWS=256
TYPES=('boolean','integer','real','string')
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_QUALITY_CONTRACT')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def pairs(p):
    d={}
    for k,v in p:require(k not in d);d[k]=v
    return d
def integer(s):require(len(s)<=17 and s!='-0');return int(s)
def real(s):require(len(s)<=512);v=float(s);require(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_QUALITY_CONTRACT')
def load():
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise PinError()
        held.append((p,b))
    modules=[]
    for (p,b),name in zip(held,('_exact_missingness','_exact_schema')):
        m=ModuleType(name);m.__file__=str(p);exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);modules.append(m)
    return modules
def fraction(v):
    exact(v,('numerator','denominator'));a,b=v['numerator'],v['denominator']
    require(type(a) is int and type(b) is int and 0<=a<=b<=10**9 and b>0);return a,b
def ratio(k,n):
    if not n:return None
    f=Fraction(k,n);return dict(numerator=f.numerator,denominator=f.denominator)
def kind(v):return {bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
def audit(q):
    exact(q,('rows','columns','strata'));require(len(canon(q))<=MAX_INPUT)
    rows,cols,strata=q['rows'],q['columns'],q['strata']
    require(type(rows) is list and len(rows)<=MAX_ROWS and type(cols) is list and 1<=len(cols)<=8 and type(strata) is list and 1<=len(strata)<=8)
    names=[];policies=[]
    for c in cols:
        exact(c,('name','max_absent_fraction','max_null_fraction','allowed_observed_types'))
        name=c['name'];require(type(name) is str and len(name.encode('utf-8','strict'))<=128 and name not in names)
        allowed=c['allowed_observed_types'];require(type(allowed) is list and 1<=len(allowed)<=4 and all(type(t) is str and t in TYPES for t in allowed) and len(set(allowed))==len(allowed))
        names.append(name);policies.append((fraction(c['max_absent_fraction']),fraction(c['max_null_fraction']),set(allowed)))
    fields=set(names)
    for row in rows:
        require(type(row) is dict and len(row)<=128);fields.update(row);require(len(fields)<=128)
    assigned=set();spec=[]
    for s in strata:
        exact(s,('row_ordinals','min_rows','min_joint_conforming_fraction'));ords=s['row_ordinals'];minimum=s['min_rows']
        require(type(ords) is list and len(ords)<=len(rows) and type(minimum) is int and 1<=minimum<=MAX_ROWS)
        for i in ords:require(type(i) is int and 0<=i<len(rows) and i not in assigned);assigned.add(i)
        spec.append((ords,minimum,fraction(s['min_joint_conforming_fraction'])))
    require(assigned==set(range(len(rows))))
    M,L=load();reports=[]
    for i,(ords,minimum,j_limit) in enumerate(spec,1):
        data=[rows[j] for j in ords];n=len(data);enough=n>=minimum
        # Actual original L06 validates ALL source fields, including unselected.
        m=M.report(data,names);require(m['row_count']==n and m['columns']==names and m['observation_only'] is True)
        proj=[{f'f{k}':r[name] for k,name in enumerate(names) if name in r} for r in data]
        l=L.compare([],proj);require(l['rows_before']==0 and l['rows_after']==n and l['comparison_available'] is False)
        lookup={x['field']:x['after'] for x in l['fields']};present_keys=set()
        # Build exact independent row states (not merely L06 pair marginals)
        pattern=collections.Counter(tuple('MISSING' if name not in r else 'NULL' if r[name] is None else 'OBSERVED' for name in names) for r in data)
        require(m['patterns']==[dict(states=list(v),count=k) for v,k in sorted(pattern.items())] and sum(pattern.values())==n)
        conforming=[True]*n;col_reports=[];flags=[]
        for k,(name,(a_limit,z_limit,allowed)) in enumerate(zip(names,policies)):
            missing=null=0;types=dict.fromkeys(TYPES,0)
            for j,r in enumerate(data):
                if name not in r:missing+=1;conforming[j]=False
                elif r[name] is None:null+=1;conforming[j]=False
                else:
                    t=kind(r[name]);types[t]+=1
                    if t not in allowed:conforming[j]=False
            observed=sum(types.values());disallowed=sum(v for t,v in types.items() if t not in allowed)
            require(m['column_counts'][k]==dict(column=name,denominator=n,absent=missing,null=null,observed=observed,unobserved=missing+null))
            key=f'f{k}';expected=dict(present=n-missing,absent=missing,null=null,types={t:v for t,v in types.items() if v},required_observed=(missing==0) if n else None)
            if observed+null:
                present_keys.add(key);require(lookup.get(key)==expected)
            else:require(key not in lookup)
            a_met=missing*a_limit[1]<=n*a_limit[0] if enough else None
            z_met=null*z_limit[1]<=n*z_limit[0] if enough else None
            t_met=disallowed==0 if enough and observed else None
            flags.extend((a_met,z_met,t_met))
            col_reports.append(dict(column_ordinal=k+1,absent=missing,null=null,observed=observed,observed_types=types,disallowed_observed=disallowed,
                 absent_rate=ratio(missing,n),null_rate=ratio(null,n),observed_rate=ratio(observed,n),absent_met=a_met,null_met=z_met,type_met=t_met))
        require(set(lookup)==present_keys)
        joint=sum(conforming);j_met=joint*j_limit[1]>=n*j_limit[0] if enough else None;flags.append(j_met)
        # Per-row support cannot exceed actual L06 all-observed pattern.
        all_observed=pattern[('OBSERVED',)*len(names)];require(joint<=all_observed)
        disposition='withheld' if not enough else 'not_met' if False in flags else 'withheld' if None in flags else 'met'
        reports.append(dict(stratum_ordinal=i,row_count=n,min_rows=minimum,sufficient_rows=enough,withheld_reason=('zero_rows' if not n else 'below_minimum_rows') if not enough else 'no_observed_type_evidence' if disposition=='withheld' else None,
          missingness_receipt_sha256=digest(m),schema_profile_receipt_sha256=digest(l),all_observed_rows=all_observed,joint_conforming_rows=joint,
          joint_conforming_rate=ratio(joint,n),joint_conforming_met=j_met,disposition=disposition,columns=col_reports))
    require(sum(s['row_count'] for s in reports)==len(rows))
    counts={v:sum(s['disposition']==v for s in reports) for v in ('met','not_met','withheld')}
    overall='not_met' if counts['not_met'] else 'withheld' if counts['withheld'] else 'met'
    return dict(schema='pocket.lattice.l06.ordinal_stratum_quality_contract.v1',scope='Observed synthetic supplied row contract evidence only; no population inference, selection, repair, source truth or authorization.',
      request_sha256=digest(q),row_count=len(rows),column_count=len(names),stratum_count=len(spec),strata=reports,disposition_counts=counts,overall_disposition=overall,
      raw_names_or_values_emitted=False,population_inference_performed=False,source_truth_verified=False,authorization_granted=False,selection_performed=False,repair_performed=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
        b=canon(audit(q))+b'\n';require(len(b)<=262144);sys.stdout.buffer.write(b);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,RecursionError,OverflowError,OSError):
        print('{"error":"INVALID_QUALITY_CONTRACT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
