"""Independent structure/readback verification of recorded capsule results (no code execution)."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PIN='d57aecbc050b4484f1ea6dc2cf2e63d0eb20ffc4d43e74376af31ed14ffa5548'
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok:raise ValueError('Recorded cumulative-v2 evidence mismatch.')
def tree_count(t):return 1+sum(tree_count(x) for x in t['nested'].values())
def main():
    raw=(ROOT/'SOURCE_MANIFEST.json').read_bytes();need(sha(raw)==PIN)
    pins=json.loads(raw)['archives'];byid={p['id']:p for p in pins}
    receipt=(ROOT/'replay.expected.json').read_bytes();r=json.loads(receipt)
    need(r['source_manifest_sha256']==PIN and r['status']=='PASS')
    results=r['archives']
    need(len(pins)==len(byid)==len(results)==25 and {p['id'] for p in results}==set(byid))
    need(sum(tree_count(p['tree']) for p in pins)==54)
    old=methods=fixtures=cases=evidence=0
    for p in results:
        x=byid[p['id']];need(p['sha256']==x['sha256'] and p['members']==len(x['tree']['members']) and p['archive_nodes']==tree_count(x['tree']))
        if p['id']=='L20-E':
            need(p['status']=='PASS' and p['methods']==492 and p['fixtures']==49 and p['separate_prior_verifier_methods']==7)
            need(p['receipt_sha256']=='0929779e79b977a80cb0f02f2e06d27578490f3e157738077f936032a4067946')
            old=492
        elif p['id'] in ('L20-F','L20-G','L20-H','L01-C'):
            need(p['status']=='evidence_integrity_only' and p['methods']==p['fixtures']==0)
            if p['id']=='L20-H':need(p['evidence_status']=='BLOCKED_browser_proof_not_run')
            evidence+=1
        else:
            need(p['status']=='PASS' and p['methods']==x['methods'] and p['fixtures']==x['fixtures'])
            need(len(p['fixture_receipts'])==p['fixtures'])
            for f in p['fixture_receipts']:
                src=f['fixture']
                expected=src.replace('example.strict.json','example.strict.expected.json') if 'example.strict.json' in src else src.rsplit('.',1)[0]+'.expected.json'
                need(f['stdout_sha256']==x['tree']['members'][expected]['sha256'])
            if p['id'] in ('L11-C','L17-C'):
                parity=p['separate_parity'];n=160 if p['id']=='L11-C' else 171
                need(parity['node_cli_invocations']==n and parity['counts']['passed']==n and parity['counts']['failed']==0)
                want=next(k for k in x['tree']['members'] if k.endswith('/parity.expected.json'))
                need(parity['receipt_sha256']==x['tree']['members'][want]['sha256'])
                cases+=n
            methods+=p['methods'];fixtures+=p['fixtures']
    need((old,methods,fixtures,cases,evidence)==(492,147,21,331,4))
    need(r['existing_methods_total']==639 and r['exact_fixed_cli_fixtures_total']==70 and r['browser_proof_status']=='BLOCKED_not_run')
    remote=json.loads((ROOT/'REMOTE_READBACK.json').read_text())
    need(remote['matches']==25 and len(remote['records'])==25)
    for p in remote['records']:
        x=byid[p['id']];need(p['match'] is True and p['remote_blob_sha1']==p['git_blob_sha1']==x['git_blob_sha1'] and p['remote_size']==p['bytes']==x['bytes'])
    print(json.dumps({'status':'PASS','outer_archives':25,'recursive_archive_nodes':54,'existing_methods_total':639,'fixed_cli_fixtures':70,
       'separate_parity_invocations':331,'evidence_only_outer_archives':4,'browser_proof':'BLOCKED_not_run',
       'remote_git_blob_matches':25,'replay_receipt_sha256':sha(receipt),'scope':'recorded evidence structure only'},sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
