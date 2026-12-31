"""Ordered bounded L14 inert row-chunk transport."""
import hashlib
import json
import sys

from portable_lattice.l14 import inert_table as l14

MAX_ROWS=4000
MAX_CHUNKS=128
MAX_TABLE_BYTES=4*1024*1024
MAX_TRANSPORT_BYTES=12*1024*1024
MAX_WIRE_BYTES=16*1024*1024
SCHEMA='l14-ordered-row-chunks-v1'
MKEYS={'schema','max_chunk_rows','total_rows','columns','chunk_count','header_sha256','table_sha256'}
CKEYS={'index','offset','count','transport','manifest','chunk_sha256'}


def _hash(v):return hashlib.sha256(l14._canonical(v)).hexdigest()
def _keys(v,keys):l14._keys(v,keys)
def _int(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:raise ValueError('Invalid bounded integer.')
    return v

def _digest(v):
    if type(v) is not str or not l14.DIGEST.fullmatch(v):raise ValueError('Invalid digest.')
    return v

def _headers(h):
    if type(h) is not list or not 1<=len(h)<=l14.MAX_COLUMNS:raise ValueError('Invalid headers.')
    if any(type(x) is not str for x in h) or len(set(h))!=len(h):raise ValueError('Invalid headers.')
    return sum(len(l14._cell(x))+1 for x in h)


def _table(table):
    _keys(table,{'headers','rows'})
    h,r=table['headers'],table['rows']
    budget=32+_headers(h)
    if type(r) is not list or len(r)>MAX_ROWS:raise ValueError('Invalid rows.')
    for row in r:
        if type(row) is not list or len(row)!=len(h):raise ValueError('Invalid row shape.')
        budget+=2
        for v in row:
            budget+=len(l14._cell(v))+1
            if budget>MAX_TABLE_BYTES:raise ValueError('Table exceeds budget.')
    raw=l14._canonical(table)
    if len(raw)>MAX_TABLE_BYTES:raise ValueError('Table exceeds byte limit.')
    return hashlib.sha256(raw).hexdigest()


def _count(rows,max_chunk_rows):
    return max(1,(rows+max_chunk_rows-1)//max_chunk_rows)


def split(table,max_chunk_rows):
    """Partition by exact row offset; no adaptive repartition or reordering."""
    n=_int(max_chunk_rows,1,l14.MAX_ROWS)
    full_hash=_table(table)
    h,r=table['headers'],table['rows']
    count=_count(len(r),n)
    if count>MAX_CHUNKS:raise ValueError('Too many chunks.')
    chunks=[];transport_total=0
    for index in range(count):
        offset=index*n;rows=r[offset:offset+n]
        receipt=l14.encode(dict(headers=h,rows=rows))
        transport_total+=len(receipt['transport'])
        if transport_total>MAX_TRANSPORT_BYTES:raise ValueError('Oversize aggregate transport.')
        chunk=dict(index=index,offset=offset,count=len(rows),**receipt)
        chunk['chunk_sha256']=_hash(chunk)
        chunks.append(chunk)
    return dict(manifest=dict(schema=SCHEMA,max_chunk_rows=n,total_rows=len(r),columns=len(h),
                              chunk_count=count,header_sha256=_hash(h),table_sha256=full_hash),chunks=chunks)


def assemble(bundle):
    """Require complete ordered trusted-shape chunks before reconstituting table."""
    _keys(bundle,{'manifest','chunks'})
    m,chunks=bundle['manifest'],bundle['chunks']
    _keys(m,MKEYS)
    if m['schema']!=SCHEMA:raise ValueError('Unknown bundle schema.')
    size=_int(m['max_chunk_rows'],1,l14.MAX_ROWS)
    total=_int(m['total_rows'],0,MAX_ROWS)
    columns=_int(m['columns'],1,l14.MAX_COLUMNS)
    count=_int(m['chunk_count'],1,MAX_CHUNKS)
    if count!=_count(total,size):raise ValueError('Invalid chunk count.')
    header_digest=_digest(m['header_sha256']);full_digest=_digest(m['table_sha256'])
    if type(chunks) is not list or len(chunks)!=count:raise ValueError('Missing or extra chunks.')
    headers=None;rows=[];transport_total=0;table_budget=32
    for index,ch in enumerate(chunks):
        _keys(ch,CKEYS)
        offset=index*size;expected_count=min(size,total-offset)
        if (_int(ch['index'],0,MAX_CHUNKS-1)!=index or _int(ch['offset'],0,MAX_ROWS)!=offset
            or _int(ch['count'],0,l14.MAX_ROWS)!=expected_count):
            raise ValueError('Noncontiguous or reordered chunk.')
        wanted=_digest(ch['chunk_sha256'])
        if type(ch['transport']) is not str:raise ValueError('Invalid transport.')
        transport_total+=len(ch['transport'])
        if transport_total>MAX_TRANSPORT_BYTES:raise ValueError('Oversize aggregate transport.')
        # Pinned L14 decode independently verifies typed tokens and exact sidecar.
        table=l14.decode(ch['transport'],ch['manifest'])
        if _hash({k:v for k,v in ch.items() if k!='chunk_sha256'})!=wanted:
            raise ValueError('Chunk digest mismatch.')
        h,r=table['headers'],table['rows']
        if len(h)!=columns or len(r)!=expected_count or _hash(h)!=header_digest:
            raise ValueError('Chunk header or shape mismatch.')
        if headers is None:
            headers=h;table_budget+=_headers(h)
        elif l14._canonical(headers)!=l14._canonical(h):
            raise ValueError('Header mismatch.')
        for row in r:
            table_budget+=2+sum(len(l14._cell(v))+1 for v in row)
            if table_budget>MAX_TABLE_BYTES:raise ValueError('Aggregate table too large.')
        rows.extend(r)
    table=dict(headers=headers,rows=rows)
    if len(rows)!=total or _table(table)!=full_digest:raise ValueError('Full table digest mismatch.')
    return dict(table=table,manifest_verified=True,table_sha256=full_digest,header_sha256=header_digest)


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE_BYTES+1)
        if len(raw)>MAX_WIRE_BYTES:raise ValueError('Oversize request.')
        req=l14._parse(raw)
        if type(req) is not dict:raise ValueError('Invalid envelope.')
        op=req.get('operation')
        if op=='split':
            _keys(req,{'operation','table','max_chunk_rows'})
            result=split(req['table'],req['max_chunk_rows'])
        elif op=='assemble':
            _keys(req,{'operation','bundle'})
            result=assemble(req['bundle'])
        else:raise ValueError('Unsupported operation.')
        encoded=l14._canonical(result)
        if len(encoded)>MAX_WIRE_BYTES:raise ValueError('Oversize response.')
    except (ValueError,RecursionError,TypeError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L14 chunk transport request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(encoded+b'\n');return 0

if __name__=='__main__':raise SystemExit(main())
