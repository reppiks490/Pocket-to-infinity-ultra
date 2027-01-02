"""Exact decimal nomination gate for actual fixed hypothetical pair membership."""
import hashlib,json,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l10/bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
    ("portable_lattice/l10/conditional-pair-membership/membership.py",10122,"0b3844c3751c68ce08e3c9009a3873d476e1d6b4e1eced953f5b410caef12bc4"),
    ("portable_lattice/l10/conditional-rate-support/conditional_support.py",9588,"cce72e6feb7c4c9ca2db5a466c5ca50d4fbb6c350e2a2c6f73915d0c1844a09f"),
    ("portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
    ("portable_lattice/l10/eligibility-count-profile/profile.py",9012,"b5dd6addefe0d419b379c92e7f0bea6ebf10ab367919ad627e1188143f6e0783"),
    ("portable_lattice/l10/joint-feasibility/joint_feasibility.py",10217,"e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05"),
    ("portable_lattice/l10/multi-metric-joint/multi_metric.py",11602,"4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b"),
    ("portable_lattice/l10/one-bit-sensitivity/sensitivity.py",12398,"ba3f0ae9f429ec146fac2ba196c8edc0b69f3c1a6dc53782dbff071a59a8056c"),
    ("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"),
)
H='portable_lattice/l10/conditional-pair-membership/membership.py'
MAX_H=1048576+4096
MAX_INPUT=1048576+8192
MAX_OUTPUT=1048576
DECIMAL=re.compile(r'[+-]?[0-9]{1,32}(?:\.[0-9]{1,32})?\Z')
RATIONAL=re.compile(r'-?(0|[1-9][0-9]{0,8})(/[1-9][0-9]{0,8})?\Z')
DIGEST=re.compile(r'[0-9a-f]{64}\Z')
STATUSES={'joint_member','marginally_supported_joint_absent','not_joint_member','empty_condition','joint_undefined_only'}
MODELS={'empty_condition','joint_undefined_only','partial_joint_defined','joint_defined'}
class DependencyMismatch(ValueError):pass

def require(condition):
    if not condition:raise ValueError('INVALID_DECIMAL_ADMISSION')
def exact(v,names):require(type(v) is dict and set(v)==set(names))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return type(v) is str and DIGEST.fullmatch(v) is not None
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def integer(s):
    require(s in {str(i) for i in range(13)})
    return int(s)
def invalid(_):raise ValueError('INVALID_NUMBER')
def parse(raw,strict=True):
    kwargs=dict(object_pairs_hook=unique,parse_float=invalid,parse_constant=invalid)
    if strict:kwargs['parse_int']=integer
    return json.loads(raw.decode('utf-8','strict'),**kwargs)
def rational(s):
    require(type(s) is str and RATIONAL.fullmatch(s) is not None)
    q=Fraction(s);require(str(q)==s and -1<=q<=1);return q
def decimal(s):
    require(type(s) is str and DECIMAL.fullmatch(s) is not None)
    return Fraction(s)
def representable(q):
    # For original H's bounded [-1,1] reduced rationals, the 32-digit
    # integer limit is automatically satisfied. Exact scaling is sufficient.
    return (q*10**32).denominator==1

def preflight():
    out=[]
    for rel,n,d in PINS:
        p=ROOT/rel
        if p.is_symlink():raise DependencyMismatch()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise DependencyMismatch() from None
        if len(b)!=n or sha(b)!=d:raise DependencyMismatch()
        out.append((rel,b))
    return out

def audit(req):
    exact(req,('pair_request','pair_stdout_sha256','decimal_proposals'))
    require(len(canon(req))<=MAX_INPUT)
    h=req['pair_request'];pin=req['pair_stdout_sha256'];proposals=req['decimal_proposals']
    exact(h,('conditional_request','conditional_stdout_sha256','target_pairs'))
    wire=canon(h);require(len(wire)<=MAX_H and digest(pin))
    targets=h['target_pairs'];require(type(targets) is list and 1<=len(targets)<=8)
    require(type(proposals) is list and len(proposals)==len(targets))
    values=[];proposed=[]
    for pair,p in zip(targets,proposals):
        require(type(pair) is list and len(pair)==2)
        values.append(tuple(rational(x) for x in pair))
        if p is None:proposed.append(None)
        else:
            require(type(p) is list and len(p)==2)
            proposed.append(tuple(decimal(x) for x in p))
    require(len(set(values))==len(values))
    checked=preflight()
    with tempfile.TemporaryDirectory(prefix='l10-decimal-admission-') as tmp:
        root=Path(tmp)
        for rel,b in checked:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        r=subprocess.run([sys.executable,'-I','-B',str(root/H)],cwd=root,input=wire,capture_output=True,
                         env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONHASHSEED':'0'},timeout=90)
        require(r.returncode==0 and not r.stderr and 0<len(r.stdout)<=MAX_OUTPUT and sha(r.stdout)==pin)
    actual=parse(r.stdout,strict=False)
    require(r.stdout==canon(actual)+b'\n' and actual['schema']=='pocket.lattice.l10.conditional_pair_membership.v1')
    require(actual['request_sha256']==sha(wire) and actual['status'] in MODELS and actual['query_count']==len(targets))
    require(all(actual[k] is False for k in ('actual_eligibility_inferred','assignment_selected','population_inference_verified','probability_estimated','rate_values_disclosed')))
    queries=actual['queries'];require(type(queries) is list and len(queries)==len(targets))
    rows=[]
    for i,(t,p,q) in enumerate(zip(values,proposed,queries)):
        require(q['query_ordinal']==i+1 and q['target_pair_sha256']==sha(canon(targets[i])))
        membership=q['membership_status'];n=q['both_match']
        require(membership in STATUSES and type(n) is int and 0<=n<=4096)
        require((membership=='joint_member')==(n>0))
        finite=all(representable(x) for x in t)
        eq=None if p is None else p==t
        require(eq is not True or finite)
        if membership!='joint_member':status='membership_withheld'
        elif not finite:status='not_finitely_representable'
        elif p is None:status='proposal_missing'
        elif not eq:status='decimal_mismatch'
        else:status='admitted_exact_decimal_pair'
        rows.append(dict(query_ordinal=i+1,target_pair_sha256=q['target_pair_sha256'],
                         proposal_sha256=None if p is None else sha(canon(proposals[i])),
                         membership_status=membership,joint_member=membership=='joint_member',
                         finitely_representable=finite,decimal_pair_exact=eq,
                         admission_status=status,admitted=status=='admitted_exact_decimal_pair'))
    return dict(schema='pocket.lattice.l10.exact_decimal_admission.v1',
                scope='Exact lexical decimal handoff of caller-nominated hypothetical pair only; no rounding, geometry, actual rates, source truth, or population inference.',
                request_sha256=sha(canon(req)),pair_stdout_sha256=pin,
                pair_model_status=actual['status'],query_count=len(rows),
                admitted_pair_count=sum(x['admitted'] for x in rows),queries=rows,
                rounding_performed=False,rate_values_disclosed=False,geometry_evaluated=False,
                assignment_selected=False,actual_eligibility_inferred=False,
                population_inference_verified=False,probability_estimated=False)

def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        result=canon(audit(parse(raw)))+b'\n';require(len(result)<=MAX_OUTPUT);sys.stdout.buffer.write(result);return 0
    except DependencyMismatch:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_DECIMAL_ADMISSION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
