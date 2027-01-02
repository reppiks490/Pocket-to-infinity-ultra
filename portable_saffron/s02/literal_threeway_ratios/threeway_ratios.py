"""Named exact conflict proportions for review; not automatic resolution."""
from threeway_review import review,parse,MAX_JSON
from revision_ratios import ratio
import json,sys
def report(d):
    if type(d) is not dict or set(d)!={'review','places','mode'}:raise ValueError('schema')
    p,m=d['places'],d['mode']
    if type(p) is not int or not 0<=p<=40 or m not in ('half-even','half-up'):raise ValueError('display')
    a=review(d['review']);c=a['cell_counts'];r=a['row_counts'];changed=a['common_cells']-c['unchanged']
    values={'conflict_rows_over_union':(a['conflict_rows'],a['union_rows']),'common_rows_over_union':(a['common_rows'],a['union_rows']),'conflicting_common_cells':(c['conflict'],a['common_cells']),'conflict_among_changed_common_cells':(c['conflict'],changed),'same_edit_among_changed_common_cells':(c['same_edit'],changed),'compatible_distinct_rows_over_union':(r['compatible_distinct'],a['union_rows'])}
    return dict(review=a,places=p,mode=m,ratios={k:ratio(x,y,p,m) for k,(x,y) in values.items()},scope='Separate row union, common-cell and changed-common-cell denominators. Undefined at zero. Order review not included in conflict row count; no automatic resolution even when all proportions zero.')
if __name__=='__main__':
    try:print(json.dumps(report(parse(sys.stdin.read(MAX_JSON+1))),sort_keys=True,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
