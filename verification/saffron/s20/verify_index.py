import json,hashlib,base64,io,zipfile
from pathlib import Path
root=Path('receipts');manifest=json.loads(Path('sources.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
entries=[];seen=set();duplicate=[];unknown_input=0
for x in manifest:
    id=x['id'];raw=(root/(id+('.b64' if id=='S19' else '.json'))).read_bytes()
    data=base64.b64decode(raw.strip(),validate=True) if id=='S19' else raw
    actual=sha(data);assert actual==x['hash'],(id,actual,x['hash'])
    e={**x,'sha256Verified':actual,'readback':'exact bytes; no source authenticity inference'}
    if id=='S19':
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            assert z.testzip() is None
            members=z.namelist();assert set(members)=={'README.md','SHA256SUMS','meridian_sensor_ops.py','replay.mjs','replay.py','s01-original.json','stability.mjs'}
            for line in z.read('SHA256SUMS').decode().splitlines():
                digest,name=line.split(None,1);assert sha(z.read(name.strip()))==digest
        e['scope']='package byte/manifest readback only in this audit; S19 prior clean replay 9+9 separate'
        e['casesStatus']='replay not counted as new inputs'
        e['target']='76c23a96991d2fc15d270f525f07d394c73cea4b'
        entries.append(e);continue
    report=json.loads(data)
    e['target']=report.get('targetCommit') or report.get('target') or (report.get('base') if x['grade'].startswith('actual-isolated') else None)
    e['host']=report.get('node') or report.get('python') or None
    e['summary']={key:report[key] for key in ['pass','fail','passCount','failCount','refusals','caseCount','cases','hostMatches','hostMismatches','sourceObservations','renderBlocker','negativeControl','s07'] if key in report and key!='cases'}
    cases=report.get('cases') if isinstance(report.get('cases'),list) else report.get('checks') or report.get('rows') or []
    cidx=[]
    for c in cases:
        cid=c.get('caseId') or c.get('name')
        if not cid or not isinstance(cid,str):continue
        status=c.get('result') if isinstance(c.get('result'),str) else c.get('renderStatus')
        if id=='S01-boundary':status='MEASURED_NONZERO' if c.get('nonzeroRetained') else 'MEASURED_ZERO_AT_TINY_INPUT'
        if id=='S18':status='REPLAY_MATCH' if c.get('hostMatch') else 'REPLAY_MISMATCH'
        keys=['args','arguments','inputs','inputHex','packet','values','weights','quantile','foreground','background','zone','wall','day','input','source','target','p','columns','assumedFontPx','viewport']
        inp={k:c[k] for k in keys if k in c}
        if not inp and 'input' in report:inp={'input':report['input'],'case':cid}
        if not inp:
            digest=None;unknown_input+=1
        else:digest=sha(canonical(inp))
        if e['target'] and digest and id!='S18':
            identity=(e['target'],digest,cid)
            if identity in seen:duplicate.append(identity)
            seen.add(identity)
        cidx.append(dict(id=cid,inputDigest=digest,status=status or 'UNCLASSIFIED',replay=id=='S18'))
    e['caseIndex']=cidx
    e['countsByStatus']={k:sum(c['status']==k for c in cidx) for k in sorted({c['status'] for c in cidx})}
    entries.append(e)
assert len(entries)==20 and not duplicate
print(json.dumps({'base':'f1e92f106755ad238c84e01d51fea3074a28b2a2', 'receiptFilesVerified':len(entries),'duplicateExactTargetInputCaseIdentity':len(duplicate),'casesWithoutEmbeddedInputDigest':unknown_input,'policy':'Do not aggregate across standalone, target, measured, replay and not-run. Hashes confirm exact bytes; not authenticity, coverage or executable tool count. Missing embedded input stays null. S18/S19 replays are not new inputs.', 'next':['S17 browser rendering only on authorized available host; no install','S16 document owner evaluate explicit foreground/background pairing','S01 corrected main precision PR144 and S19 replay documented; next use new edge cases, not same trials','S04/S05/S07/S14/S15 standalone fixtures need matching reviewed targets','S18 compare S03/S09/S12 to reviewed alternate host with same inputs'], 'entries':entries},indent=2,ensure_ascii=True))
