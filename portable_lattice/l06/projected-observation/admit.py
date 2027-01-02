"""Fixed native projected-observation admission; outside scope is withheld."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
MAX_BYTES=1_048_576
PINS={
    'native_unpivot': ('portable_pepe/native_data/typed_unpivot.py',2546,'2474fa72fefb9bf92cfcb0b85aa97238073f4176ab346010c5a02d7d9313e1a0'),
    'lattice_missingness': ('portable_lattice/l06/missingness.py',6459,'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'),
}
class Refusal(ValueError):pass
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def fixed_modules():
    # Exact fixed relative sources only, not an input-selectable module or path.
    for path,n,digest in PINS.values():
        p=ROOT/path
        if p.is_symlink() or not p.is_file():raise Refusal('dependency missing')
        b=p.read_bytes()
        if len(b)!=n or sha(b)!=digest:raise Refusal('dependency mismatch')
    result=[]
    for name,(path,_,_) in PINS.items():
        spec=importlib.util.spec_from_file_location(name,ROOT/path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        result.append(module)
    return tuple(result)
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise Refusal('duplicate object key')
        d[k]=v
    return d
def integer(s):
    if len(s)>17:raise Refusal('integer range')
    v=int(s)
    if abs(v)>9007199254740991:raise Refusal('integer range')
    return v
def reject_number(_):raise Refusal('only exact integer scalars supported')
def label(s):
    if type(s) is not str or not s or len(s)>128:raise Refusal('column label')
    try:n=len(s.encode('utf-8','strict'))
    except UnicodeError:raise Refusal('column label') from None
    if n>128:raise Refusal('column label')
    return s
def evaluate(q):
    if type(q) is not dict or set(q)!={'projection','projection_sha256','columns'}:raise Refusal('request schema')
    p=q['projection'];pin=q['projection_sha256'];cols=q['columns']
    if type(pin) is not str or len(pin)!=64 or any(c not in '0123456789abcdef' for c in pin):raise Refusal('digest syntax')
    if type(p) is not dict or sha(canonical(p))!=pin:raise Refusal('projection digest mismatch')
    if type(cols) is not list or not 1<=len(cols)<=32:raise Refusal('column count')
    for c in cols:label(c)
    if len(set(cols))!=len(cols):raise Refusal('duplicate column')
    native,l06=fixed_modules()
    # Native evaluate validates seven exact fields, typed axes, complete unique positions.
    restored=native.evaluate(p)
    selected=[label(p[k]) for k in ('row_field','column_field','value_field')]
    admitted=[c for c in cols if c in selected];withheld=[c for c in cols if c not in selected]
    rows=restored['records']
    report=l06.report(rows,admitted) if admitted else None
    return dict(schema='pocket.lattice.l06.projected_observation.v1',projection_sha256=pin,
        declared_selected_fields=selected,admitted_columns=admitted,withheld_columns=withheld,
        projected_row_count=len(rows),report=report,full_original_scope_verified=False,
        qualification='caller-declared projection only; excluded fields are unknown, not observed absent; original labels or truth not attested')
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise Refusal('input size')
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=reject_number,parse_constant=reject_number)
        out=evaluate(q);print(canonical(out).decode());return 0
    except (Refusal,ValueError,UnicodeError,RecursionError,OverflowError,KeyError,TypeError,OSError):
        print('projected observation input or dependency refused',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
