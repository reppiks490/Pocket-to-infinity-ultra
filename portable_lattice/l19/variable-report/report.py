"""Fixed static report over reviewed multi-grid and variable-capacity inputs."""
import hashlib, html, importlib.util, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={
'portable_lattice/l09/interval_ledger.py':'8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309',
'portable_lattice/l09/capacity/capacity_audit.py':'134fe399714d9d82e322d87cdec3501ad63b519e1291ddef4198493f954b7fc5',
'portable_lattice/l09/variable-capacity/variable.py':'b77abebcf633cdb32b84fab39e2afb0a4fbe8f5e48b9e29265d273821c380535',
'portable_lattice/l03/grid_coverage.py':'eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868',
'portable_lattice/l03/multi/multi_coverage.py':'c180188565a044cec1936d03f91def85a7de630bbf5e877599a57b7535ea4535'}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def dependencies():
    for name,digest in PINS.items():
        p=ROOT/name
        if p.resolve()!=p or sha(p.read_bytes())!=digest:raise RuntimeError('source pin mismatch')
    from portable_lattice.l03.multi.multi_coverage import audit as grid
    spec=importlib.util.spec_from_file_location('pinned_variable_capacity',ROOT/'portable_lattice/l09/variable-capacity/variable.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return grid,mod.audit
def esc(x):return html.escape(str(x),quote=True)
def label(x):return json.dumps(x,ensure_ascii=True)
def fraction(n,d):return None if not d else dict(numerator=n,denominator=d)
def fraction_text(x,unit):return f"{x['numerator']} / {x['denominator']}" if x is not None else f"Unavailable (zero {unit})"
def table(caption,headers,rows):
    s='<table><caption>'+esc(caption)+'</caption><thead><tr>'+''.join('<th scope="col">'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'
    for row in rows:s+='<tr><th scope="row">'+esc(row[0])+'</th>'+''.join('<td>'+esc(v)+'</td>' for v in row[1:])+'</tr>'
    return s+'</tbody></table>'
def svg(name,title,desc,items,den):
    # Integer display scaling; exact text values authoritative.
    height=54+len(items)*42
    s=f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{name}-title {name}-desc" viewBox="0 0 560 {height}" class="chart"><title id="{name}-title">{esc(title)}</title><desc id="{name}-desc">{esc(desc)}</desc>'
    for i,(k,n) in enumerate(items):
        y=12+i*42;width=0 if not den else n*260//den
        s+=f'<text x="4" y="{y+14}" fill="#102039">{esc(k)}: {n}</text><rect x="290" y="{y}" width="260" height="20" fill="#e5eaf1" stroke="#102039"/><rect x="290" y="{y}" width="{width}" height="20" fill="#183c75"/>'
    return s+'</svg>'
def report(req):
    if type(req) is not dict or req.keys()!={'grid','capacity'}:raise ValueError('invalid envelope')
    if type(req['capacity']) is not dict or req['capacity'].keys()!={'window','intervals','schedule'}:raise ValueError('invalid capacity')
    if len(canon(req))>1048576:raise ValueError('oversize input')
    ga,ca=dependencies();g=ga(req['grid']);c=ca(**req['capacity'])
    gc=g['counts'];d=c['durations'];u=c['unit_time']
    checks=dict(grid_partition=gc['union']+gc['uncovered']==gc['expected'],
        grid_common_bound=0<=gc['common']<=gc['union'], capacity_checks=all(c['conservation'].values()))
    if not all(checks.values()):raise RuntimeError('invariant')
    source_rows=[dict(source_id=s['source_id'],observed=s['receipt']['observed_buckets'],
        missing=s['receipt']['missing_buckets'],duplicate=s['receipt']['duplicate_on_grid_observations'],
        off_grid=s['receipt']['off_grid_observations'],outside=s['receipt']['out_of_window_observations']) for s in g['sources']]
    m=dict(grid=dict(grid=g['grid'],counts=gc,union_fraction=g['union_fraction'],common_fraction=g['common_fraction'],sources=source_rows,
         pairwise=g['pairwise'],all_source_gaps=g['all_source_gaps'],receipt_sha256=sha(canon(g))),
         capacity=dict(window=c['window'],durations=d,unit_time=u,peak_load=c['peak_load'],known_fraction=fraction(d['known'],d['window']),
             segments=c['segments'],receipt_sha256=sha(canon(c))),checks=checks,
         observation_only=True,source_completeness_verified=False,combined_score=None,request_sha256=sha(canon(req)),source_pins=PINS)
    intro='Supplied synthetic observations and declared capacity only. Source completeness unverified. No combined score. UTC grid counts are not caller integer duration units; neither is a measurement of real resource availability.'
    gridrows=[('Start UTC',g['grid']['start']),('End UTC (exclusive)',g['grid']['end']),('Step seconds',g['grid']['step_seconds']),
        ('Expected grid buckets',gc['expected']),('Union observed buckets',gc['union']),('Common observed buckets',gc['common']),('Uncovered buckets',gc['uncovered']),
        ('Union fraction',fraction_text(g['union_fraction'],'expected buckets')),('Common fraction',fraction_text(g['common_fraction'],'expected buckets'))]
    caprows=[('Window start',c['window'][0]),('Window end (exclusive)',c['window'][1]),('Window duration',d['window']),
        ('Known capacity duration',d['known']),('Unknown capacity duration',d['unknown']),('Known coverage fraction',fraction_text(m['capacity']['known_fraction'],'duration')),
        ('Known overload duration',d['over']),('Known at-capacity duration',d['at']),('Known under-capacity duration',d['under']),
        ('Idle duration (orthogonal)',d['idle']),('Empty duration (orthogonal)',d['empty']),('Zero-weight-only duration',d['zero_weight_only']),
        ('Known demand-unit-time',u['known_demand']),('Unknown demand-unit-time',u['unknown_demand']),
        ('Known capacity-unit-time',u['capacity']),('Known overload-unit-time',u['overload']),('Known unused capacity-unit-time',u['unused']),
        ('Outside demand-unit-time',u['demand_outside']),('Peak supplied load',c['peak_load'])]
    sr=[(label(s['source_id']),s['observed'],s['missing'],s['duplicate'],s['off_grid'],s['outside']) for s in source_rows]
    pairs=[(label(p['left'])+' / '+label(p['right']),p['intersection']) for p in g['pairwise']]
    slices=[(f"[{s['start']}, {s['end']})", 'Unknown' if s['capacity'] is None else s['capacity'],
        s['status'],s['load'],s['demand_unit_time'],'Unavailable' if s['overload_unit_time'] is None else s['overload_unit_time'],
        'Unavailable' if s['unused_capacity_unit_time'] is None else s['unused_capacity_unit_time']) for s in c['segments']]
    # Distinct domain charts; each has its own denominator and labeled values.
    charts=[svg('grid','UTC grid bucket counts','Union and common overlap; separate bars, not additive.', [('Union',gc['union']),('Common',gc['common']),('Uncovered',gc['uncovered'])],gc['expected']),
        svg('capacity','Caller integer duration units','Known schedule status and unknown capacity duration; unknown is not zero capacity.',
            [('Over known',d['over']),('At known',d['at']),('Under known',d['under']),('Unknown capacity',d['unknown'])],d['window'])]
    note='Unknown capacity is not zero. Unknown demand is counted separately and cannot be classified as overload or unused. Idle and empty do not imply known capacity. Zero denominators are unavailable.'
    page='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Coverage and declared capacity</title><style>body{font:1rem/1.6 system-ui,sans-serif;color:#102039;background:#fff;margin:1rem auto;max-width:80rem;padding:0 1rem}table{border-collapse:collapse;width:100%;margin:1rem 0}caption{font-weight:bold;text-align:left}th,td{padding:.5rem;border:1px solid #53667b;text-align:left;overflow-wrap:anywhere}thead{background:#183c75;color:white}.scroll{overflow-x:auto}.chart{max-width:100%;height:auto;background:#fff}h1,h2{line-height:1.2}</style></head><body><main><h1>Coverage and declared capacity</h1><p>'+esc(intro)+'</p><section><h2>UTC grid observations</h2>'+charts[0]+table('UTC grid bucket counts and fractions',('Metric','Value'),gridrows)+'<div class="scroll">'+table('Per-source UTC grid counts',('Source ID (JSON literal)','Observed','Missing','Duplicate','Off grid','Outside'),sr)+'</div>'+table('Pairwise observed intersections',('Source pair','UTC bucket count'),pairs)+'</section><section><h2>Declared capacity (caller integer units)</h2>'+charts[1]+table('Duration and demand-unit-time accounting',('Metric','Value'),caprows)+'<div class="scroll">'+table('Declared capacity slices (caller integer units)',('Half-open slice','Capacity','Status','Load','Demand-unit-time','Overload-unit-time','Unused-unit-time'),slices)+'</div><p>'+esc(note)+'</p></section></main></body></html>'
    text='Coverage and declared capacity\n'+intro+'\nUTC grid observations\n'+'\n'.join(f'{k}: {v}' for k,v in gridrows)+'\nPer-source UTC grid counts (observed / missing / duplicate / off grid / outside)\n'+'\n'.join(f'{x[0]}: '+ ' / '.join(map(str,x[1:])) for x in sr)+'\nPairwise observed intersections\n'+'\n'.join(f'{k}: {v}' for k,v in pairs)+'\nDeclared capacity (caller integer units)\n'+'\n'.join(f'{k}: {v}' for k,v in caprows)+'\nDeclared capacity slices (capacity / status / load / demand / overload / unused)\n'+'\n'.join(f'{x[0]}: '+' / '.join(map(str,x[1:])) for x in slices)+'\n'+note+'\n'
    return dict(schema='pocket.lattice.e12.variable_report.v1',machine=m,html=page,text=text,svg=charts,hashes=dict(html=sha(page.encode()),text=sha(text.encode()),machine=sha(canon(m)),svg=[sha(x.encode()) for x in charts]))
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate')
        d[k]=v
    return d
def integer(t):
    if len(t)>11:raise ValueError('integer too long')
    return int(t)
def other(t):raise ValueError('noninteger')
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError('oversize')
        req=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=other,parse_constant=other)
        result=report(req);result['transport_sha256']=sha(raw);out=canon(result)
        if len(out)>16777216:raise ValueError('oversize report')
    except (ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":{"code":"INVALID_INPUT"}}',file=sys.stderr);return 2
    except (RuntimeError,ImportError,OSError):
        print('{"error":{"code":"INTEGRITY_FAILURE"}}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
