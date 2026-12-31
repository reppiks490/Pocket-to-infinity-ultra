import sqlite3, json, os, re, hashlib, collections, datetime, shutil
ROOT=os.path.expanduser('~/workspace/pocket-to-infinity')
OUT=os.path.join(ROOT,'auditable-handoff-2333')
con=sqlite3.connect(f'file:{ROOT}/index/catalog.sqlite?mode=ro',uri=True); con.row_factory=sqlite3.Row
recs=[dict(r) for r in con.execute('select * from records order by idx')]
inv={r['idx']:dict(r) for r in con.execute('select * from invoke_registry')}
def san(s):
    if s is None: return None
    s=str(s).replace('/home/hatch/workspace/pocket-to-infinity/','<pocket>/').replace('/home/hatch/','<home>/').replace('~/workspace/','<workspace>/')
    s=re.sub(r'(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*\S+',r'\1=<redacted>',s)
    return s
def parse_ep(ep):
    if not ep: return None
    try: return json.loads(ep)
    except: return ep
rows=[]
for r in recs:
    i=inv.get(r['idx'],{})
    rows.append(dict(id=r['idx'],kind=r['kind'],name=r['name'],description=san(r['description']),origin=san(r['origin']),
      route_or_input=san(r['route_or_input']),requirements=san(r['requirements']),license=r['license'] or i.get('license'),
      source_ref=san(r['url'] or i.get('source')),version_or_revision=r['revision'],record_status=san(r['status']),
      invoke_status=i.get('invoke_status') or ('bound_route' if r['kind'] in ('local','remote') else None),
      download_status=i.get('download_status'),bytes=i.get('bytes'),entrypoint=san(i.get('entrypoint')),
      blocker_or_limitations=san(i.get('blocker')),vet_flags=san(i.get('vet_flags'))))
with open(f'{OUT}/registry.jsonl','w') as f:
    for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')
# invocable set
bound=[r for r in rows if r['kind'] in ('local','remote')]
cats={'bound_routes':bound,
 'native_connected':[r for r in rows if r['invoke_status']=='invocable_now_muse_native_or_connected'],
 'invocable_now':[r for r in rows if r['invoke_status']=='invocable_now'],
 'public_api_no_key':[r for r in rows if r['invoke_status']=='public_api_no_key'],
 'activated_venv':[r for r in rows if r['invoke_status']=='invocable_now_activated_venv']}
def pkg_key(r):
    ep=parse_ep(inv.get(r['id'],{}).get('entrypoint') or '')
    if isinstance(ep,list) and ep and isinstance(ep[0],dict):
        e=ep[0]; return e.get('package') or e.get('name')
    if isinstance(ep,dict): return ep.get('package') or ep.get('name')
    return None
def evidence(r):
    ep=parse_ep(inv.get(r['id'],{}).get('entrypoint') or '')
    ev=None
    if isinstance(ep,list) and ep and isinstance(ep[0],dict): ev=ep[0].get('smoke_evidence')
    if isinstance(ep,dict): ev=ep.get('smoke_evidence')
    if r['kind'] in ('local','remote'): return ('bound_route_catalog','route registered in app ROUTE-INVENTORY; per-route receipt only where app EVIDENCE.md/reports name it',None)
    if ev:
        low=ev.lower()
        if any(k in low for k in ['import-only','import only','import-inspect','--help','help','construct','startup','version']): cls='import/help/startup/construction'
        else: cls='real_task_synthetic_smoke'
        return (cls,ev,ep)
    if r['invoke_status']=='invocable_now_muse_native_or_connected': return ('host_connector_no_receipt_in_registry','requires authorized Muse host/connected account; no per-tool execution receipt in registry',ep)
    if r['invoke_status']=='public_api_no_key': return ('public_api_no_receipt_in_registry','keyless public API per registry; per-endpoint receipt only where phase2 report names it',ep)
    return ('missing_receipt','no smoke_evidence in entrypoint',ep)
receipts=[]
for cname,rs in cats.items():
    for r in rs:
        cls,ev,ep=evidence(r)
        receipts.append(dict(id=r['id'],category=cname,kind=r['kind'],name=r['name'],package=pkg_key(r),
          invoke_status=r['invoke_status'],evidence_class=cls,receipt=san(ev),entrypoint=r['entrypoint'],
          input_schema=r['route_or_input'],output_schema=None,output_schema_note='not in registry unless receipt/report states it',
          limitations=r['blocker_or_limitations'],license=r['license'],source_ref=r['source_ref'],
          requires=dict(authorized_host=cname=='native_connected',credentials='see limitations/blocker',paid='unknown unless limitations state it',dependencies=pkg_key(r))))
with open(f'{OUT}/invocable-receipts.jsonl','w') as f:
    for r in receipts: f.write(json.dumps(r,ensure_ascii=False)+'\n')
# reconciliation
allids=[r['id'] for rs in cats.values() for r in rs]
dup_ids=[k for k,v in collections.Counter(allids).items() if v>1]
name_groups=collections.defaultdict(list)
for r in receipts: name_groups[r['name'].lower()].append(r)
dup_names={k:[x['id'] for x in v] for k,v in name_groups.items() if len(v)>1}
pkg_groups=collections.defaultdict(list)
for r in receipts:
    if r['package']: pkg_groups[r['package']].append(r['id'])
multi_pkg={k:v for k,v in pkg_groups.items() if len(v)>1}
# unique capability estimate: bound routes unique names + native unique names + public unique + activated/invocable_now collapsed by package (fallback name)
def uniq(rs,key): return len({key(r) for r in rs})
corrected = uniq(cats['bound_routes'],lambda r:r['name'].lower())+uniq(cats['native_connected'],lambda r:r['name'].lower())+uniq(cats['public_api_no_key'],lambda r:r['name'].lower())+len({(pkg_key(r) or r['name'].lower()) for r in cats['invocable_now']+cats['activated_venv']})
ev_counts=collections.Counter(r['evidence_class'] for r in receipts)
summary=dict(generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),registry_total=len(rows),
 categories={k:len(v) for k,v in cats.items()},claimed_total=sum(len(v) for v in cats.values()),
 duplicate_ids=dup_ids,duplicate_name_groups=len(dup_names),duplicate_name_examples=dict(list(dup_names.items())[:30]),
 multi_record_packages={k:len(v) for k,v in sorted(multi_pkg.items(),key=lambda x:-len(x[1]))},
 multi_record_package_records=sum(len(v) for v in multi_pkg.values()),
 corrected_unique_capability_estimate=corrected,evidence_classes=dict(ev_counts),
 native_empty_entrypoint=sum(1 for r in cats['native_connected'] if not r['entrypoint']))
json.dump(summary,open(f'{OUT}/reconciliation.json','w'),indent=1)
print(json.dumps(summary,indent=1)[:4000])
