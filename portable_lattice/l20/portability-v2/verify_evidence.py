"""Independent structural readback; this does not execute source archives."""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent
PIN='74790944192487a649f6039900652e280cdad027bbf102b193e18e080aae445e'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def need(ok):
    if not ok:raise ValueError('Recorded matrix evidence mismatch.')

def verify():
    raw=(ROOT/'SOURCE_INDEX.json').read_bytes()
    need(sha(raw)==PIN)
    index=json.loads(raw)['archives']
    pins={p['id']:p for p in index}
    need(len(index)==len(pins)==19 and sum(p['methods'] for p in index)==193 and sum(p['fixtures'] for p in index)==22)
    report=json.loads((ROOT/'matrix.json').read_text())
    need(report['source_index_sha256']==PIN)
    cells=report['cells']
    expected={f'{r}-{l}-{z}' for r in ('py312','py313') for l in ('c','utf8') for z in ('utc','chicago')}
    need(len(cells)==8 and {c['cell'] for c in cells}==expected)
    count_methods=count_fixtures=count_suites=0
    witnesses={}
    for cell in cells:
        r,l,z=cell['cell'].split('-')
        env=cell['runtime_probe']['environment']
        probe=cell['runtime_probe']
        lang='C' if l=='c' else 'C.UTF-8'
        zone='UTC' if z=='utc' else 'America/Chicago'
        need(env['LC_ALL']==env['LANG']==lang and env['TZ']==zone)
        need(probe['version']=={'py312':'3.12.16','py313':'3.13.5'}[r] and probe['system']=='Linux')
        need(probe['ctype_initial']==lang and probe['locale_configured']==lang and probe['utf8_mode']==(1 if l=='c' else 0))
        need(probe['tzname']==(['UTC','UTC'] if z=='utc' else ['CST','CDT']))
        need(probe['january_local']==('2025-01-01T00:00:00' if z=='utc' else '2024-12-31T18:00:00'))
        need(probe['july_local']==('2025-07-01T00:00:00' if z=='utc' else '2025-06-30T19:00:00'))
        packs=cell['packs']
        need(len(packs)==19 and {p['id'] for p in packs}==set(pins))
        for pack in packs:
            pin=pins[pack['id']];test=pack['tests'];fixtures=pack['fixtures']
            need(pack['source_sha256']==pin['sha256'])
            observed=re.findall(r'^Ran (\d+) tests? in ',test['transcript'],flags=re.MULTILINE)
            need(observed==[str(pin['methods'])] and test['observed_methods']==test['expected_methods']==pin['methods'])
            need(test['exit_code']==0 and test['passed'] and test['transcript'].rstrip().endswith('OK'))
            count_methods+=pin['methods'];count_suites+=1
            need(len(fixtures)==pin['fixtures'] and len({f['input'] for f in fixtures})==len(fixtures))
            for f in fixtures:
                need(f['input_sha256']==pin['members'][f['input']]['sha256'])
                need(f['expected_stdout_sha256']==pin['members'][f['expected']]['sha256']==f['actual_stdout_sha256'])
                need(f['stdout_bytes']==pin['members'][f['expected']]['bytes'])
                need(f['exit_code']==0 and f['exact_match'] and f['stderr']=='' and f['stderr_sha256']==sha(b''))
                k=(pin['id'],f['input']);witnesses.setdefault(k,set()).add(f['actual_stdout_sha256'])
                count_fixtures+=1
    need((count_methods,count_fixtures,count_suites)==(1544,176,152) and len(witnesses)==22 and all(len(x)==1 for x in witnesses.values()))
    counts=report['counts']
    need(counts=={'cells':8,'successful_suite_executions':152,'successful_repeated_method_executions':1544,
                  'successful_exact_fixture_comparisons':176,'distinct_existing_methods':193,'distinct_cli_fixtures':22,
                  'failed_suite_executions':0,'failed_fixture_comparisons':0})
    return {'cells_verified':8,'direct_suite_executions':152,'existing_unique_methods':193,'repeated_successful_method_executions':1544,
            'existing_unique_cli_fixtures':22,'exact_repeated_cli_comparisons':176,'cross_cell_output_digest_groups':22,
            'source_index_sha256':PIN,'matrix_sha256':sha((ROOT/'matrix.json').read_bytes()),
            'scope':'recorded evidence structure only; source not reexecuted'}

if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,separators=(',',':')))
