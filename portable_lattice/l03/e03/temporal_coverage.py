"""E03 fixed offline temporal coverage: L04 → L03; independent L09 → L19."""
import hashlib
import json
import math
import sys

from portable_lattice.l04.bitemporal import retrieve
from portable_lattice.l03.grid_coverage import coverage
from portable_lattice.l09.interval_ledger import analyze
from portable_lattice.l19.coverage_report import render

MAX_BYTES=2*1024*1024
MAX_OUTPUT=32*1024*1024
REQUEST={'revisions','effective_at','known_at','grid','interval_window','intervals'}
GRID={'start','end','step_seconds'}


def _canonical(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')


def _sha(value):return hashlib.sha256(_canonical(value)).hexdigest()


def _receipt(req,result):return dict(input_sha256=_sha(req),output_sha256=_sha(result))


def run(revisions,effective_at,known_at,grid,interval_window,intervals):
    """Compose only exact reviewed pure API calls; no read/write paths or dispatch."""
    if type(grid) is not dict or grid.keys()!=GRID:raise ValueError('Invalid grid declaration.')
    selection_input=dict(revisions=revisions,effective_at=effective_at,known_at=known_at)
    selected=retrieve(**selection_input)
    # Only winners visible under both cutoffs contribute effective timestamps.
    # Preserve multiplicity across distinct entities; no dedupe or interval conversion.
    identity_fields=('entity_id','revision_id','effective_at','recorded_at')
    identities=[{k:row[k] for k in identity_fields} for row in selected['selected']]
    grid_input=dict(**grid,observations=[row['effective_at'] for row in identities])
    points=coverage(**grid_input)
    interval_input=dict(window=interval_window,intervals=intervals)
    spans=analyze(**interval_input)
    report_input=dict(grid=points,interval=spans)
    report=render(**report_input)
    selection=dict(effective_at=selected['effective_at'],known_at=selected['known_at'],
                   counts=selected['counts'],selected=identities)
    c=selection['counts']
    if (c['selected']!=len(identities) or points['total_observations']!=len(identities)
        or points['observed_buckets']+points['missing_buckets']!=points['expected_buckets']
        or c['input']!=c['selected']+c['excluded']+c['rejected']+c['superseded']
        or not all(spans['conservation'].values())):raise ValueError('Stage conservation mismatch.')
    return dict(schema='pocket.lattice.e03.temporal_coverage.v1',observation_only=True,
                external_completeness_verified=False,
                scope=dict(grid='effective timestamps of L04 visible winning revisions only',
                           interval='independent caller-declared integer units; not inferred from grid',
                           selection='supplied revision claims; payload omitted from returned projection',
                           selection_hash='full L04 output including payload; projection returned separately'),
                selection=selection,grid=points,interval=spans,report=report,
                conservation=dict(revision_partition=True,selected_to_grid=True,
                                  expected_bucket_partition=True,interval_partition=True),
                stage_hashes=dict(selection=_receipt(selection_input,selected),
                                  selection_projection_sha256=_sha(selection),
                                  grid=_receipt(grid_input,points),interval=_receipt(interval_input,spans),
                                  report=_receipt(report_input,report)))


def _object(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('Duplicate JSON key.')
        out[k]=v
    return out

def _float(s):
    n=float(s)
    if not math.isfinite(n):raise ValueError('Nonfinite number.')
    return n
def _int(s):
    if len(s)>17:raise ValueError('Oversize integer.')
    return int(s)
def _constant(_):raise ValueError('Invalid JSON constant.')


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError('Oversize request.')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=_object,parse_float=_float,
                       parse_int=_int,parse_constant=_constant)
        if type(req) is not dict or req.keys()!=REQUEST:raise ValueError('Invalid request.')
        result=run(**req)
        result['request_sha256']=hashlib.sha256(raw).hexdigest()
        encoded=_canonical(result)
        if len(encoded)>MAX_OUTPUT:raise ValueError('Oversize result.')
    except (ValueError,RecursionError,TypeError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid E03 temporal coverage request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(encoded+b'\n')
    return 0

if __name__=='__main__':raise SystemExit(main())
