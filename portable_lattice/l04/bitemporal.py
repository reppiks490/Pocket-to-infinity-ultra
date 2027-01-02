"""Bounded offline bitemporal point-in-time selection (Python 3.9+)."""
import datetime as dt
import json
import math
import re
import sys

MAX_INPUT_BYTES = 4 * 1024 * 1024
MAX_ROWS = 10_000
MAX_FIELDS = 64
MAX_KEY = 256
MAX_STRING = 4096
MAX_SAFE_INT = (1 << 53) - 1
STAMP = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')
ROW_KEYS = {'entity_id','revision_id','effective_at','recorded_at','payload'}
REQUEST_KEYS = {'revisions','effective_at','known_at'}


def _timestamp(s):
    if type(s) is not str or len(s) != 20 or STAMP.fullmatch(s) is None:
        raise ValueError('Timestamp must use UTC RFC3339 seconds.')
    try:
        dt.datetime.fromisoformat(s[:-1] + '+00:00')
    except ValueError:
        raise ValueError('Timestamp is not a supported calendar instant.') from None
    return s


def _string(s, maximum, *, nonblank=False):
    if (type(s) is not str or len(s) > maximum or (nonblank and not s.strip())
            or any(0xD800 <= ord(c) <= 0xDFFF for c in s)):
        raise ValueError('Invalid or oversize string.')
    return s


def _scalar(v):
    t = type(v)
    if t is str:
        return _string(v,MAX_STRING)
    if (v is None or t is bool or (t is int and abs(v) <= MAX_SAFE_INT)
            or (t is float and math.isfinite(v))):
        return v
    raise ValueError('Payload requires portable scalar JSON values.')


def retrieve(revisions, effective_at, known_at):
    """Return full selected records and audit counts; invalid requests raise ValueError."""
    effective_at = _timestamp(effective_at)
    known_at = _timestamp(known_at)
    if type(revisions) is not list or len(revisions) > MAX_ROWS:
        raise ValueError('Revisions must be a bounded JSON array.')
    counts = dict(input=len(revisions),selected=0,rejected=0,excluded=0,
                  excluded_effective=0,excluded_recorded=0,excluded_both=0,superseded=0)
    identities, coordinates, best = set(), set(), {}
    for row in revisions:
        if type(row) is not dict or row.keys() != ROW_KEYS:
            raise ValueError('Revision must have exactly the required fields.')
        entity = _string(row['entity_id'],MAX_KEY,nonblank=True)
        identity = _string(row['revision_id'],MAX_KEY,nonblank=True)
        effective, recorded = _timestamp(row['effective_at']), _timestamp(row['recorded_at'])
        payload = row['payload']
        if type(payload) is not dict or len(payload) > MAX_FIELDS:
            raise ValueError('Payload must be a bounded flat object.')
        # Validate every scalar, including in rows outside the two cutoffs.
        payload = {_string(k,MAX_KEY): _scalar(v) for k,v in payload.items()}
        coord = (entity,effective,recorded)
        if identity in identities:
            raise ValueError('Duplicate revision_id.')
        if coord in coordinates:
            raise ValueError('Ambiguous entity/effective/recorded timestamp collision.')
        identities.add(identity)
        coordinates.add(coord)
        ef, rf = effective > effective_at, recorded > known_at
        if ef or rf:
            counts['excluded'] += 1
            counts['excluded_both' if ef and rf else 'excluded_effective' if ef else 'excluded_recorded'] += 1
            continue
        key = (effective,recorded)
        prior = best.get(entity)
        if prior is not None:
            counts['superseded'] += 1
        if prior is None or key > prior[0]:
            best[entity] = (key,{**row,'payload':payload})
    selected = [best[k][1] for k in sorted(best)]
    counts['selected'] = len(selected)
    return dict(effective_at=effective_at,known_at=known_at,selected=selected,counts=counts)


def _strict_object(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError('Duplicate JSON object key.')
        result[k] = v
    return result


def _constant(_):
    raise ValueError('Non-JSON numeric constant.')


def _float(s):
    result = float(s)
    if not math.isfinite(result):
        raise ValueError('Non-finite JSON number.')
    return result


def _integer(s):
    if len(s) > 17:
        raise ValueError('JSON integer exceeds portable value bound.')
    return int(s)


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise ValueError('Input exceeds byte limit.')
        request = json.loads(raw.decode('utf-8'),object_pairs_hook=_strict_object,
                             parse_constant=_constant,parse_float=_float,parse_int=_integer)
        if type(request) is not dict or request.keys() != REQUEST_KEYS:
            raise ValueError('Expected exact retrieval envelope.')
        report = retrieve(**request)
    except (ValueError,RecursionError):
        # Stable machine-readable failure, never reflects source data or paths.
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L04 retrieval request."}}',file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
