"""Passive summary of the fixed reviewed serialization and workbook evidence."""
import hashlib,json,html
from pathlib import Path
PINS={'compact-result.json':'f0932914ecd83a5fbc0486bff787c865a83756099cbf65d27db5010d353fd4ae','xlsx-result.json':'bc174a9419f4d8c5356f3f6eb246febceb9ee45a1a21076de3b83c774f8290c8'}
def source():
    out={}
    for name,h in PINS.items():
        b=Path(name).read_bytes()
        if hashlib.sha256(b).hexdigest()!=h:raise ValueError('evidence pin mismatch')
        out[name]=json.loads(b)
    return out['compact-result.json']['results'],out['xlsx-result.json']['results']
def table(title,cols,rows):
    e=lambda x:html.escape(str(x))
    return '<div class="table-box" tabindex="0" role="region" aria-label="'+e(title)+'"><table><caption>'+e(title)+'</caption><thead><tr>'+''.join('<th scope="col">'+e(x)+'</th>' for x in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def render():
    c,x=source();rows=[(k,v['original_bytes'],v['compact_bytes'],v['saved_bytes'],v['full_state']) for k,v in sorted(c.items())]
    parts=[(k,v['prior_wrapper'],str(v['parts']),str(v['part_units']),v['max_utf16'],v['zip_bytes']) for k,v in sorted(x.items())]
    assert all(a-b==d for _,a,b,d,_ in rows)
    assert all(sum(v['parts'])==146 and max(v['part_units'])<=250000 for v in x.values())
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Dispersion capacity evidence</title><style>*{box-sizing:border-box}body{margin:0;padding:1rem;background:#F8FAFC;color:#172033;font:1rem/1.5 system-ui,sans-serif}main{max-width:65rem;margin:auto}.table-box{overflow-x:auto;max-width:100%;margin:1rem 0}.table-box:focus-visible{outline:3px solid #115E59;outline-offset:2px}table{width:100%;min-width:32rem;border-collapse:collapse;background:#FFFFFF;color:#172033}caption{text-align:left;color:#115E59;font-weight:bold}th,td{text-align:left;vertical-align:top;padding:.5rem;border:1px solid #475569;overflow-wrap:anywhere}th{background:#115E59;color:#FFFFFF}p{max-width:65ch}</style></head><body><main><h1>Exact dispersion capacity evidence</h1><p>Two tested large mixed-denominator inputs exposed the earlier row-only workbook partition failure. The reviewed candidate splits by rows and literal text units without deleting or truncating data. Complete single-copy receipt preserves exact reconstruction; sparse/no-observation packets add 65 bytes. This is isolated evidence, not an installed-host or actual Excel claim.</p>'+table('Single-copy fixed fixture sizes in bytes',['Fixture','Original','Single-copy','Saved','Full state'],rows)+table('Workbook correction and part budgets',['Fixture','Prior failure','Part rows','UTF-16 units by part','Max cell units','ZIP bytes'],parts)+'<p>512 KiB is an illustrative comparison, not a verified Pocket host limit. The fixed existing worksheet builder limits each part to 127 data rows plus header and 250,000 literal UTF-16 units; corrected wrapper keeps those limits. Exact source and artifact hashes: see compact-result.json and xlsx-result.json. No external links or active content.</p></main></body></html>\n'
if __name__=='__main__':print(render(),end='')
