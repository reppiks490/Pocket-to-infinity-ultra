"""Fixed same-evidence comparison of two caller-declared scalar contracts."""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l13/contract-check/contract_check.py',10471,'a5f3ddb6e48e304dd810768224b2ae63f2fd4e50c59919be000bc12481683398'),
('portable_lattice/l01/schema_drift.py',6188,'ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9'),
('portable_lattice/l06/missingness.py',6459,'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'),
('portable_lattice/l16/quarantine.py',4694,'7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'))
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded identical supplied JSONL and two exact scalar contracts."}}\n'
MAX_WIRE=4*1024*1024
MAX_OUTPUT=4*1024*1024
WITNESS_CAP=64
REASONS=('missing_required','null_disallowed','type_disallowed','unknown_field')
TRANS=('both_conform','gained_conformity','lost_conformity','both_invalid')

def check(v):
    if not v:raise ValueError('invalid contract evolution request')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8','strict')
def h(v):return hashlib.sha256(canon(v)).hexdigest()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def _load():
    # Preflight all fixed original paths before activating the reviewed A
    # root from held bytes. A's own literal loader separately checks and
    # compiles its exact original dependency bytes, no unverified read.
    saved=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        with p.open('rb') as f:raw=f.read(size+1)
        check(len(raw)==size and sha(raw)==pin);saved.append((p,raw))
    p,raw=saved[0];name='_lattice_l13_v3_b_reviewed_contract'
    check(name not in sys.modules)
    m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m
    exec(compile(raw,str(p),'exec',dont_inherit=True),m.__dict__)
    return m
try:A=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)

def _kind(v):return {type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
def _issues(row,contract):
    # Independent row predicate reconstruction, not the capped witness
    # lists or caller totals. All rule occurrences retained.
    declarations={f['name']:f for f in contract['fields']}
    out=set()
    for name,f in declarations.items():
        if name not in row:
            if f['required']:out.add((name,'missing_required','absent'))
        elif row[name] is None:
            if not f['nullable']:out.add((name,'null_disallowed','null'))
        elif _kind(row[name]) not in f['types']:
            out.add((name,'type_disallowed',_kind(row[name])))
    if contract['unknown_fields']=='reject':
        out.update((name,'unknown_field',_kind(row[name])) for name in row if name not in declarations)
    return out

def _rule(name,contract):
    mapping={f['name']:f for f in contract['fields']}
    if name not in mapping:return dict(declared=False,unknown_policy=contract['unknown_fields'])
    f=mapping[name]
    return dict(declared=True,required=f['required'],nullable=f['nullable'],types=sorted(f['types']))

def _change(a,b):
    if a==b:return 'unchanged'
    if a['declared'] and not b['declared']:return 'declaration_removed'
    if b['declared'] and not a['declared']:return 'declaration_added'
    return 'declaration_changed' if a['declared'] else 'unknown_policy_changed'

def _verify_a(actual,counts,issue_counts,witnesses,total):
    c=actual['counts']
    check(c['valid_accepted_rows']==counts[True] and c['invalid_accepted_rows']==counts[False] and c['violations']==total)
    actual_counts=Counter()
    for f in actual['violation_table']:
        for reason,count in f['violations'].items():
            if count:actual_counts[f['field'],reason]=count
    check(actual_counts==issue_counts)
    check(actual['violation_witnesses']==witnesses[:WITNESS_CAP] and actual['violation_witnesses_omitted']==max(0,total-WITNESS_CAP))

def audit(req):
    exact(req,('source_base64','source_sha256','accepted_sha256','old_contract','new_contract','receipt_sha256'))
    exact(req['receipt_sha256'],('old','new'))
    check(len(canon(req))<=MAX_WIRE)
    common={k:req[k] for k in ('source_base64','source_sha256','accepted_sha256')}
    contracts=[req['old_contract'],req['new_contract']]
    requests=[dict(common,contract=c) for c in contracts]
    reports=[A.audit(r) for r in requests]
    digests={s:h(r) for s,r in zip(('old','new'),reports)}
    check(digests==req['receipt_sha256'])
    # independently rederive actual physical accepted/rejected inventory
    raw=base64.b64decode(common['source_base64'],validate=True)
    q=A.l16.quarantine(raw)
    accepted=q['accepted'];rejected=q['rejected']
    check(q['input_sha256']==common['source_sha256']==sha(raw) and h(accepted)==common['accepted_sha256'])
    check(sorted(row['line'] for row in accepted+rejected)==list(range(1,q['counts']['lines']+1)))
    for r in reports:
        check(r['source_sha256']==q['input_sha256'] and r['accepted_sha256']==h(accepted))
        check(r['counts']['lines']==q['counts']['lines'] and r['counts']['accepted_rows']==len(accepted) and r['counts']['rejected_lines']==len(rejected))
        check(r['quarantine_reasons']==dict(sorted(Counter(x['reason'] for x in rejected).items())))
        check(r['quarantine_witnesses']==rejected[:WITNESS_CAP] and r['quarantine_witnesses_omitted']==max(0,len(rejected)-WITNESS_CAP))
    check(reports[0]['producer_receipts']['l01_sha256']==reports[1]['producer_receipts']['l01_sha256'])
    trans=Counter();events=Counter();changed=0;witnesses=[];side_counts=[Counter(),Counter()];side_issues=[Counter(),Counter()];side_witnesses=[[],[]];totals=[0,0]
    observed=set()
    for a in accepted:
        row=a['record'];observed.update(row)
        o,n=(_issues(row,c) for c in contracts)
        old_valid,new_valid=not o,not n
        label='both_conform' if old_valid and new_valid else 'gained_conformity' if not old_valid and new_valid else 'lost_conformity' if old_valid and not new_valid else 'both_invalid'
        trans[label]+=1
        for i,issues in enumerate((o,n)):
            side_counts[i][not issues]+=1;totals[i]+=len(issues)
            for field,reason,kind in sorted(issues):
                side_issues[i][field,reason]+=1
                if len(side_witnesses[i])<WITNESS_CAP:
                    side_witnesses[i].append(dict(line=a['line'],line_sha256=a['sha256'],field=field,reason=reason,observed_kind=kind))
        for field,reason,kind in o|n:
            k=(field,reason,kind)
            if k in o:events[field,reason,'old']+=1
            if k in n:events[field,reason,'new']+=1
            events[field,reason,('persisted' if k in o and k in n else 'resolved' if k in o else 'introduced')]+=1
        if o!=n:
            changed+=1
            if len(witnesses)<WITNESS_CAP:
                witnesses.append(dict(line=a['line'],line_sha256=a['sha256'],transition=label,
                    old_valid=old_valid,new_valid=new_valid,old_violation_count=len(o),new_violation_count=len(n),
                    introduced_count=len(n-o),resolved_count=len(o-n),persisted_count=len(o&n),
                    introduced_issue_sha256=h(sorted(n-o)),resolved_issue_sha256=h(sorted(o-n)),persisted_issue_sha256=h(sorted(o&n))))
    for i,r in enumerate(reports):_verify_a(r,side_counts[i],side_issues[i],side_witnesses[i],totals[i])
    check(sum(trans.values())==len(accepted))
    check(trans['both_conform']+trans['lost_conformity']==side_counts[0][True])
    check(trans['both_conform']+trans['gained_conformity']==side_counts[1][True])
    fields=sorted(observed|{f['name'] for c in contracts for f in c['fields']})
    table=[];balance=Counter()
    for name in fields:
        old,new=(_rule(name,c) for c in contracts);reasons=[]
        for reason in REASONS:
            vals={k:events[name,reason,k] for k in ('old','new','persisted','resolved','introduced')}
            check(vals['old']==vals['persisted']+vals['resolved'] and vals['new']==vals['persisted']+vals['introduced'])
            balance.update(vals);reasons.append(dict(reason=reason,**vals))
        table.append(dict(field=name,old_rule=old,new_rule=new,rule_change=_change(old,new),reasons=reasons))
    check(balance['old']==totals[0] and balance['new']==totals[1])
    result=dict(schema='pocket.lattice.l13.contract_evolution.v1',
        scope='Same exact supplied accepted records under two caller declarations; no inferred schema, future validity, migration, repair, source truth or external change.',
        input_sha256=h(req),source_sha256=q['input_sha256'],accepted_sha256=h(accepted),same_accepted_data_verified=True,
        contract_digests=dict(old=h(contracts[0]),new=h(contracts[1])),receipt_sha256=digests,
        counts=dict(lines=q['counts']['lines'],accepted_rows=len(accepted),rejected_lines=len(rejected)),
        row_transitions={k:trans[k] for k in TRANS},changed_violation_rows=changed,
        old_accepted_conform=reports[0]['accepted_rows_conform'],new_accepted_conform=reports[1]['accepted_rows_conform'],
        old_source_conforms=reports[0]['supplied_source_conforms'],new_source_conforms=reports[1]['supplied_source_conforms'],
        unknown_policy=dict(old=contracts[0]['unknown_fields'],new=contracts[1]['unknown_fields']),
        violation_totals={k:balance[k] for k in ('old','new','persisted','resolved','introduced')},
        rule_contributions=table,transition_witnesses=witnesses,transition_witnesses_omitted=changed-len(witnesses),
        quarantine_reasons=reports[0]['quarantine_reasons'],quarantine_witnesses=rejected[:WITNESS_CAP],quarantine_witnesses_omitted=max(0,len(rejected)-WITNESS_CAP),
        actual_migration_performed=False,raw_payload_disclosed=False,source_truth_verified=False)
    check(len(canon(result))<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=A.l01._object,parse_int=A.l01._integer,parse_float=A.l01._real,parse_constant=A.l01._constant)
        result=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError):
        sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
