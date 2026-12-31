"""Single validated model for the brief, workbook, CI checks and diagrams."""
from decimal import Decimal, InvalidOperation
import csv
import io
import re

import paired
import roadmap
from study_evidence import audit, fields, require, text


def read_run(raw):
    require(type(raw) is str and len(raw) <= 100_000 and raw.count('\n') <= 1002,
            'Each run must be CSV text of at most 100000 characters')
    out = {}
    try:
        rows = csv.reader(io.StringIO(raw.removeprefix('\ufeff'), newline=''), strict=True)
        require(next(rows, None) == ['id', 'value'], 'Expected CSV header id,value')
        for row in rows:
            require(len(row) == 2 and len(out) < 500, 'Each CSV must have up to 500 id,value pairs')
            key, value = row
            require(key == key.strip() and key not in out, 'Use unique CSV IDs without padding')
            text(key, 64)
            require(len(value) <= 48 and re.fullmatch(
                r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?', value),
                'Use decimal numbers in CSV value cells')
            number = float(value)
            try:
                require(Decimal(value) == Decimal(str(number)), 'CSV number loses precision')
            except InvalidOperation:
                raise ValueError('Unsupported CSV exponent') from None
            out[key] = number
    except csv.Error:
        raise ValueError('Malformed CSV') from None
    return out


def match_runs(runs):
    fields(runs, ('before','after'))
    before, after = (read_run(runs[k]) for k in ('before','after'))
    require(before.keys() == after.keys(),
            f"IDs differ. Missing from after: {len(before.keys()-after.keys())}. "
            f"Missing from before: {len(after.keys()-before.keys())}.")
    return [dict(id=k, before=v, after=after[k]) for k, v in before.items()]


def evaluate(rows, stats, objective):
    fields(objective, ('better','min_gain','max_regression'))
    better = objective['better']
    require(better in ('higher','lower'), 'better must be higher or lower')
    for k in ('min_gain','max_regression'):
        x = objective[k]
        require(type(x) in (int, float) and 0 <= x <= 2e9,
                f'{k} must be a finite nonnegative threshold up to 2e9')
    sign = 1 if better == 'higher' else -1
    low, high = sorted(sign*x for x in stats['ci95'])
    exceptions = [r['id'] for r in rows
                  if paired.change(r['before'],r['after'])*sign < -objective['max_regression']]
    if exceptions:
        verdict = 'regression'
    elif low >= objective['min_gain']:
        verdict = 'meets_target'
    elif high < objective['min_gain']:
        verdict = 'misses_target'
    else:
        verdict = 'inconclusive'
    return dict(verdict=verdict, exceptions=exceptions, gain_interval=[low,high],
                mean_gain=sign*stats['mean_delta'], **objective)


def assess(spec):
    fields(spec, ('title','question','metric','unit'),
           ('rows','runs','sources','claims','plan','objective'))
    head = {k:text(spec[k],n) for k,n in [('title',100),('question',400),('metric',50),('unit',18)]}
    require(('rows' in spec) != ('runs' in spec), 'Supply either rows or runs')
    rows = spec['rows'] if 'rows' in spec else match_runs(spec['runs'])
    stats = paired.analyze(rows)
    evidence = audit(spec.get('sources',[]), spec.get('claims',[]))
    review = [e['id'] for e in evidence if e['status'] not in ('exact','normalized')
              or e['rate_status'] in ('mismatch','unresolved')]
    decision = (evaluate(rows, stats, spec['objective']) if 'objective' in spec
                else dict(verdict='descriptive',exceptions=[]))
    plan = roadmap.schedule(spec['plan']) if 'plan' in spec else None
    if plan:
        require('1970' <= plan['start'][:4] and plan['finish'][:4] <= '2100',
                'For a study, use project dates in 1970 through 2100')
    flags = []
    if stats['sd_delta'] == 0:
        flags.append('Constant observed changes give a point interval. Population uncertainty is unknown.')
    if stats['n'] < 10:
        flags.append('Small sample. Check the distribution of differences and collect additional pairs.')
    if not evidence:
        flags.append('No external claims were checked.')
    return dict(**head, rows=rows, stats=stats, evidence=evidence, plan=plan, decision=decision,
                evidence_review=review, needs_review=bool(review or flags or decision['verdict']!='meets_target'),
                caveats=flags)
