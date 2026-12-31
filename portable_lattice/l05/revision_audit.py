"""Offline immutable revision sequence audit, no external dependencies."""
import collections
import json
import re
import sys

MAX_ROWS=10_000
MAX_INPUT_BYTES=4*1024*1024
MAX_SEQUENCE=(1<<53)-1
MAX_ID=256
DIGEST=re.compile(r'[0-9a-f]{64}')
EVENT_KEYS={'entity_id','sequence','revision_id','payload_sha256'}
WINDOW_KEYS={'entity_id','start','end'}


def _id(value):
    if (type(value) is not str or not value.strip() or len(value)>MAX_ID
        or any(0xD800<=ord(c)<=0xDFFF for c in value)):
        raise ValueError('Invalid identifier.')
    return value


def _number(value):
    if type(value) is not int or not 1<=value<=MAX_SEQUENCE:
        raise ValueError('Sequence must be a portable positive integer.')
    return value


def _event(t):
    entity,seq,rid,digest=t
    return dict(entity_id=entity,sequence=seq,revision_id=rid,payload_sha256=digest)


def audit(events,windows=None):
    """Audit observations; conflicts are retained and break continuity."""
    if type(events) is not list or len(events)>MAX_ROWS:
        raise ValueError('Invalid event array.')
    counts=collections.Counter()
    for row in events:
        if type(row) is not dict or row.keys()!=EVENT_KEYS:
            raise ValueError('Invalid event object.')
        entity=_id(row['entity_id'])
        seq=_number(row['sequence'])
        rid=_id(row['revision_id'])
        digest=row['payload_sha256']
        if type(digest) is not str or DIGEST.fullmatch(digest) is None:
            raise ValueError('Expected lowercase SHA-256 hex.')
        counts[entity,seq,rid,digest]+=1

    by_coordinate=collections.defaultdict(list)
    by_rid=collections.defaultdict(list)
    observed_max={}
    for t in sorted(counts):
        entity,seq,rid,digest=t
        by_coordinate[entity,seq].append(t)
        by_rid[rid].append(t)
        observed_max[entity]=max(seq,observed_max.get(entity,0))

    if windows is None:
        bounds={entity:(1,end) for entity,end in observed_max.items()}
        mode='observed_end'
    else:
        if type(windows) is not list or len(windows)>MAX_ROWS:
            raise ValueError('Invalid window array.')
        bounds={}
        mode='explicit'
        for w in windows:
            if type(w) is not dict or w.keys()!=WINDOW_KEYS:
                raise ValueError('Invalid window object.')
            entity=_id(w['entity_id'])
            start,end=_number(w['start']),_number(w['end'])
            if entity in bounds or start>end:
                raise ValueError('Duplicate or inverted window.')
            bounds[entity]=start,end
        for entity,seq in by_coordinate:
            if entity not in bounds or not bounds[entity][0]<=seq<=bounds[entity][1]:
                raise ValueError('Observed event outside its declared window.')

    id_conflicts={rid for rid,rows in by_rid.items() if len(rows)>1}
    revision_id_conflicts=[dict(revision_id=rid,events=[_event(t) for t in by_rid[rid]])
                           for rid in sorted(id_conflicts)]
    duplicate_events=[dict(event=_event(t),extra_count=counts[t]-1)
                      for t in sorted(counts) if counts[t]>1]
    coordinates_by_entity=collections.defaultdict(list)
    for key in sorted(by_coordinate):
        coordinates_by_entity[key[0]].append(key[1])

    reports=[]
    for entity,(start,end) in sorted(bounds.items()):
        gaps,conflicts,repeats,reversions=[],[],[],[]
        seq_conflicts=[]
        cursor=start
        previous_seq,previous_digest=None,None
        segment={}
        for seq in coordinates_by_entity[entity]:
            if seq>cursor:
                gaps.append([cursor,seq-1])
            cursor=seq+1
            rows=by_coordinate[entity,seq]
            causes=[]
            if len(rows)>1:
                causes.append('SEQUENCE_CONFLICT')
            if any(t[2] in id_conflicts for t in rows):
                causes.append('REVISION_ID_CONFLICT')
            if causes:
                conflicts.append(seq)
                seq_conflicts.append(dict(sequence=seq,causes=causes,events=[_event(t) for t in rows]))
                previous_seq,previous_digest=None,None
                segment={}
                continue
            if previous_seq is None or seq!=previous_seq+1:
                segment={}
                previous_digest=None
            digest=rows[0][3]
            if digest==previous_digest:
                repeats.append(seq)
            elif digest in segment:
                reversions.append(dict(sequence=seq,prior_sequence=segment[digest],payload_sha256=digest))
            segment[digest]=seq
            previous_seq,previous_digest=seq,digest
        if cursor<=end:
            gaps.append([cursor,end])
        reports.append(dict(entity_id=entity,start=start,end=end,missing_ranges=gaps,
                            conflicted_sequences=conflicts,conflict_evidence=seq_conflicts,
                            repeated_digest_sequences=repeats,reversions=reversions))
    return dict(window_mode=mode,entities=reports,revision_id_conflicts=revision_id_conflicts,
                duplicate_events=duplicate_events,
                counts=dict(input=len(events),distinct_events=len(counts),
                            identical_duplicates=len(events)-len(counts),
                            observed_coordinates=len(by_coordinate),
                            conflicted_coordinates=sum(len(r['conflicted_sequences']) for r in reports),
                            repeated_digest=sum(len(r['repeated_digest_sequences']) for r in reports),
                            reversions=sum(len(r['reversions']) for r in reports)))


def _object(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            raise ValueError('Duplicate JSON key.')
        d[k]=v
    return d


def _forbidden(_):
    raise ValueError('Unexpected number.')


def _int(s):
    if len(s)>17:
        raise ValueError('Integer exceeds limit.')
    return int(s)


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:
            raise ValueError('Input exceeds limit.')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=_object,parse_int=_int,
                       parse_float=_forbidden,parse_constant=_forbidden)
        if type(req) is not dict or req.keys() not in ({'events'},{'events','windows'}):
            raise ValueError('Expected envelope.')
        if 'windows' in req and req['windows'] is None:
            raise ValueError('Explicit window must be an array.')
        report=audit(**req)
    except (ValueError,RecursionError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L05 sequence audit request."}}',file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
