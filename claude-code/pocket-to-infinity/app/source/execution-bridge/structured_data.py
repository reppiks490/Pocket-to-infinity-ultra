"""P10 bounded, deterministic structured-data operations on scalar JSON rows."""
import math
import re
from collections import defaultdict
from bisect import bisect_right
from pocket_executor import Route, Refused, fields, canonical

DESCRIPTIONS = {
    "data.schema_infer": "Infer observed scalar column types, missing counts and null counts.",
    "data.schema_validate": "Validate scalar rows against explicit required, nullable and type rules; report row-level errors.",
    "data.cast_columns": "Strictly cast decimal and boolean strings to typed columns; reject ambiguous coercions.",
    "data.missing_matrix": "Count pairwise unavailable columns and distinguish missing values from explicit null.",
    "data.reconcile_keys": "Reconcile two unique-key tables, detecting missing keys and changed fields.",
    "data.lookup_join": "Bounded many-to-one lookup join with unique right-side keys and nested collision-free rows.",
    "data.group_robust": "Compute grouped quartiles, median and median absolute deviation.",
    "data.columnarize": "Convert scalar rows into column arrays while preserving absent-vs-null information."
}
REQUIRED = {
    "data.schema_infer": ["rows"], "data.schema_validate": ["rows", "schema", "allow_extra"],
    "data.cast_columns": ["rows", "types"], "data.missing_matrix": ["rows", "columns"],
    "data.reconcile_keys": ["left", "right", "key"], "data.lookup_join": ["left", "right", "key"],
    "data.group_robust": ["rows", "group", "value"], "data.columnarize": ["rows", "columns"]
}
DESCRIPTIONS.update({'data.composite_unique': 'Audit strict typed composite uniqueness; report duplicate index groups and missing/null key rows.', 'data.foreign_key_check': 'Audit composite child/parent referential integrity, including ambiguity and missing parent keys.', 'data.functional_dependency': 'Check observed functional dependency of typed determinant and dependent tuples, returning conflicting row groups.', 'data.schema_compatibility': 'Check whether every value allowed by a scalar writer schema is accepted by a reader schema.', 'data.decolumnarize': 'Reconstruct scalar rows from column arrays without conflating absent cells with explicit null.', 'data.interval_overlap_audit': 'Audit grouped half-open numeric intervals with exact overlapping index pairs; touching boundaries do not overlap.'})
REQUIRED.update({'data.composite_unique': ['rows', 'keys'], 'data.foreign_key_check': ['child', 'parent', 'child_keys', 'parent_keys'], 'data.functional_dependency': ['rows', 'determinants', 'dependents'], 'data.schema_compatibility': ['writer', 'reader', 'writer_allow_extra', 'reader_allow_extra'], 'data.decolumnarize': ['row_count', 'columns'], 'data.interval_overlap_audit': ['rows', 'group_keys', 'start', 'end']})
DESCRIPTIONS.update({
 "data.asof_lookup":"Backward grouped as-of lookup on numeric times; no future matches, exact tolerance and unambiguous right timestamp; returns input indices.",
 "data.group_lag":"Grouped ordered lag on unique numeric order; preserve original row order and distinguish missing prior cells from explicit null.",
 "data.interval_coverage":"Compute grouped union and interior gaps of half-open numeric intervals, merging touching coverage without double counting."})
REQUIRED.update({"data.asof_lookup":["left","right","group_keys","left_time","right_time","tolerance"],"data.group_lag":["rows","group_keys","order","value","offset"],"data.interval_coverage":["rows","group_keys","start","end"]})
DESCRIPTIONS.update({'data.join_cardinality': 'Size composite typed many-to-many joins without materializing rows; missing/null never match; report expansion and pair budget.', 'data.row_delta_apply': 'Apply bounded atomic exact before-image row inserts, updates and deletes to a supplied scalar table; key changes and stale images refused.', 'data.coalesce_columns': 'Coalesce ordered scalar source fields into a new field with provenance and conflict row indices, preserving missing vs null.', 'data.missing_runs': 'Audit consecutive grouped ordered observations of absent vs explicit null values without inferring unobserved times.', 'data.rename_columns': 'Simultaneous one-to-one scalar column rename including swaps; refuse overwriting unmapped fields; preserve absence and explicit null.'})
REQUIRED.update({'data.join_cardinality': ['left', 'right', 'left_keys', 'right_keys', 'pair_budget'], 'data.row_delta_apply': ['rows', 'keys', 'changes'], 'data.coalesce_columns': ['rows', 'source_columns', 'destination'], 'data.missing_runs': ['rows', 'group_keys', 'order', 'value'], 'data.rename_columns': ['rows', 'mapping']})
DESCRIPTIONS.update({'data.multiset_delta': 'Reconcile scalar row multisets without requiring keys; strict typed equality, stable first-match indices, preserve missing vs null.', 'data.group_rank': 'Within strict typed groups, numeric competition and dense ranking with explicit missing/null states, stable input order.', 'data.forward_fill': 'Forward-fill bounded grouped ordered missing observations with source-index provenance and maximum age; optional null filling.', 'data.sessionize': 'Split grouped ordered numeric observations into sessions at gaps above a specified threshold, preserving original index assignments.'})
REQUIRED.update({'data.multiset_delta': ['left', 'right'], 'data.group_rank': ['rows', 'group_keys', 'value', 'descending'], 'data.forward_fill': ['rows', 'group_keys', 'order', 'value', 'max_age', 'fill_null'], 'data.sessionize': ['rows', 'group_keys', 'order', 'max_gap']})
DESCRIPTIONS.update({'data.interval_lookup': 'Effective-dated typed key lookup over nonoverlapping half-open right intervals; exact gaps and input index matches.', 'data.key_partition': 'Partition left keys by right-key membership without multiplicative join; retain invalid missing/null key indices on both sides.', 'data.group_topk': 'Select top-k numeric rows per strict typed group, stable by input index and optional cutoff ties, explicit unavailable indices.', 'data.group_weighted_summary': 'Grouped weighted mean and weighted sums with nonnegative weights, compensated summation, explicit missing/null and zero-weight counts.'})
REQUIRED.update({'data.interval_lookup': ['left', 'right', 'left_keys', 'right_keys', 'left_time', 'start', 'end'], 'data.key_partition': ['left', 'right', 'left_keys', 'right_keys'], 'data.group_topk': ['rows', 'group_keys', 'value', 'descending', 'k', 'include_ties'], 'data.group_weighted_summary': ['rows', 'group_keys', 'value', 'weight']})
DESCRIPTIONS.update({'data.group_transition_counts': 'Count transitions between typed scalar states, absent and explicit null in grouped strict order; stable first-occurrence pairs.', 'data.column_value_counts': 'Profile per-column typed values with bounded top frequencies, exact distinct cardinality and separate absent/null counts.', 'data.stack_tables': 'Vertically stack bounded scalar tables, strict/evolving column union and row source-index lineage; preserve absent vs null.', 'data.rolling_missingness': 'Past-only inclusive numeric time-window grouped missing/null/observed counts and earliest retained input index.'})
REQUIRED.update({'data.group_transition_counts': ['rows', 'group_keys', 'order', 'value'], 'data.column_value_counts': ['rows', 'columns', 'top_limit'], 'data.stack_tables': ['tables', 'strict'], 'data.rolling_missingness': ['rows', 'group_keys', 'order', 'value', 'window']})
DESCRIPTIONS.update({'data.group_distinct_count': 'Count distinct typed composite value tuples per strict group; separate absent, null and observed rows.', 'data.group_cumulative_sum': 'Compute grouped past-only ordered cumulative numeric sum with explicit absent/null states and original row indices.', 'data.bucket_rows': 'Assign numeric scalar rows to ordered half-open bins; preserve missing/null states and original indices.', 'data.row_presence_profile': 'Profile row-level selected-field presence, null and observed counts with stable field-state pattern groups.'})
REQUIRED.update({'data.group_distinct_count': ['rows', 'group_keys', 'value_columns'], 'data.group_cumulative_sum': ['rows', 'group_keys', 'order', 'value'], 'data.bucket_rows': ['rows', 'value', 'boundaries'], 'data.row_presence_profile': ['rows', 'columns']})
DESCRIPTIONS.update({'data.completeness_partition': 'Partition scalar rows by required field presence and explicit null policy, with original row indices and exclusion reasons.', 'data.group_numeric_report': 'Produce flat long-form grouped numeric report rows across multiple measures, with observed/missing/null counts and descriptive totals.', 'data.cross_tab_counts': 'Produce sparse typed two-column contingency counts, preserving missing vs null and stable first-observed cell order.'})
REQUIRED.update({'data.completeness_partition': ['rows', 'columns', 'allow_null'], 'data.group_numeric_report': ['rows', 'group_keys', 'value_columns'], 'data.cross_tab_counts': ['rows', 'row', 'column']})
DESCRIPTIONS.update({'data.row_delta_plan': 'Produce exact before/after row deltas from two unique composite-key scalar tables for later explicit local application.', 'data.key_cell_changes': 'Produce flat before/after selected-field change records for two unique composite-key tables, with missing/null/absent-row states.'})
REQUIRED.update({'data.row_delta_plan': ['left', 'right', 'keys'], 'data.key_cell_changes': ['left', 'right', 'keys', 'columns']})
DESCRIPTIONS.update({'data.recode_values': 'Simultaneously recode explicitly mapped typed scalar values by column; preserve absent cells and unmapped values, report per-rule matches.', 'data.domain_check': 'Check declared finite scalar domains by column; report flat row/field violations, preserve absent and explicit null distinctions.'})
REQUIRED.update({'data.recode_values': ['rows', 'rules'], 'data.domain_check': ['rows', 'domains', 'allow_missing']})
DESCRIPTIONS.update({'data.derive_numeric': 'Derive a new numeric column using a fixed add, subtract, multiply or divide operation on two input fields; distinguish missing, null and zero denominator.', 'data.group_share': 'Add a row share of its typed composite group total for nonnegative numeric inputs; preserve absent/null and flag zero totals.'})
REQUIRED.update({'data.derive_numeric': ['rows', 'left_column', 'right_column', 'operation', 'destination'], 'data.group_share': ['rows', 'group_keys', 'value', 'destination']})
DESCRIPTIONS.update({'data.numeric_bounds_check': 'Audit inclusive scalar numeric bounds with explicit missing and null policies; return accepted rows and flat violations.', 'data.group_total_check': 'Reconcile line-row sums against one declared total per typed composite group, with explicit incomplete, unexpected and missing group states.'})
REQUIRED.update({'data.numeric_bounds_check': ['rows', 'bounds'], 'data.group_total_check': ['rows', 'expected_rows', 'group_keys', 'value', 'expected_value', 'tolerance']})
DESCRIPTIONS.update({'data.normalize_text_columns': 'Normalize selected string columns with explicit ordered ASCII trim, whitespace collapse and case operations; preserve absent and null, report per-column changes.', 'data.dedupe_latest': 'Resolve latest scalar record per strict typed composite key using a unique numeric revision; quarantine missing keys, unresolved ordering and tied newest revisions without guessing.'})
REQUIRED.update({'data.normalize_text_columns': ['rows', 'text_rules'], 'data.dedupe_latest': ['rows', 'keys', 'order']})
DESCRIPTIONS.update({'data.conditional_required': 'Audit required fields when a strict typed selector matches a declared scalar; report unknown selectors and absent/null required fields.', 'data.field_compare': 'Audit numeric row-field relationships using fixed comparison operators and absolute tolerance; distinguish unavailable and wrong-type cells.'})
REQUIRED.update({'data.conditional_required': ['rows', 'selector', 'match', 'columns'], 'data.field_compare': ['rows', 'left_column', 'right_column', 'comparison', 'tolerance']})
DESCRIPTIONS.update({'data.explode_delimited': 'Expand a literal-delimited string field into ordered scalar rows with exact input-row and token positions; preserve empty, absent and null distinctly.', 'data.group_concat_distinct': 'Build a flat grouped distinct string list joined by a literal separator, stable first occurrence with observed/missing/null/duplicate counts.'})
REQUIRED.update({'data.explode_delimited': ['rows', 'value', 'destination', 'delimiter'], 'data.group_concat_distinct': ['rows', 'group_keys', 'value', 'delimiter']})
TYPES = ("boolean", "integer", "number", "string")
NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_. -]{0,99}\Z")
DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?\Z")
INTEGER = re.compile(r"-?(?:0|[1-9][0-9]*)\Z")

def require(ok, message="Invalid structured-data arguments"):
    if not ok:
        raise Refused(message)

def name(k):
    require(isinstance(k, str) and NAME.fullmatch(k) is not None and k not in {"__proto__", "prototype", "constructor"}, "Invalid column name")
    return k

def kind(x):
    if x is None: return "null"
    if type(x) is bool: return "boolean"
    if type(x) in (int, float):
        require(math.isfinite(x) and abs(x) <= 1e12, "Numeric value out of range")
        return "integer" if int(x) == x else "number"
    if type(x) is str:
        require(len(x) <= 4000 and not any(0xD800<=ord(c)<=0xDFFF for c in x), "Cell text invalid or exceeds bound")
        return "string"
    raise Refused("Only scalar JSON cells are allowed")

def rows(x):
    require(isinstance(x, list) and len(x) <= 1000, "Row count exceeds bound")
    for row in x:
        require(isinstance(row, dict) and len(row) <= 64, "Row width exceeds bound")
        for k, v in row.items(): name(k); kind(v)
    return x

def cols(x):
    require(isinstance(x, list) and 1 <= len(x) <= 64, "Column count exceeds bound")
    for k in x: name(k)
    require(len(set(x)) == len(x), "Duplicate column")
    return x

def typed_key(v):
    t = kind(v)
    require(t != "null", "Null key refused")
    return ("number" if t in ("integer", "number") else t, v)

def equal(a,b):
    if a is None or b is None: return a is None and b is None
    return typed_key(a) == typed_key(b)

def key_for(row,k):
    require(k in row, "Missing key")
    return typed_key(row[k])

def index(table,k):
    result={}
    for row in table:
        key=key_for(row,k)
        require(key not in result, "Duplicate unique key")
        result[key]=row
    return result

def conforms(value,t):
    k=kind(value)
    return k==t or (t=="number" and k=="integer")

def cast(value,t):
    if value is None or conforms(value,t): return value
    require(type(value) is str, "Only explicit string casts are supported")
    if t=="boolean":
        require(value in ("true","false"), "Ambiguous boolean")
        return value=="true"
    if t in ("integer","number"):
        require(len(value)<=64 and (INTEGER if t=="integer" else DECIMAL).fullmatch(value), "Invalid numeric text")
        try: n = int(value) if t=="integer" else float(value)
        except (ValueError,OverflowError): raise Refused("Invalid numeric text") from None
        kind(n)
        # Refuse underflow of nonzero mantissas rather than silently lose a value.
        mantissa=value.lower().split("e")[0]
        require(n != 0 or not any(c in "123456789" for c in mantissa), "Numeric cast underflow")
        return n
    raise Refused("Unsupported cast")

def quantile(v,f):
    x=(len(v)-1)*f
    i=int(x); j=min(i+1,len(v)-1)
    return v[i]+(x-i)*(v[j]-v[i])

def compute(route,args):
    a=fields(args, REQUIRED[route])
    if route=="data.schema_infer":
        rr=rows(a["rows"]); names=sorted(set(k for r in rr for k in r))
        require(len(names)<=64,"Combined width exceeds bound")
        return {"row_count":len(rr),"columns":[{"name":k,"types":sorted({kind(r[k]) for r in rr if k in r and r[k] is not None}),"missing":sum(k not in r for r in rr),"nulls":sum(k in r and r[k] is None for r in rr)} for k in names]}
    if route=="data.schema_validate":
        rr=rows(a["rows"]); spec=a["schema"]
        require(isinstance(spec,dict) and 1<=len(spec)<=64 and type(a["allow_extra"]) is bool)
        for k,s in spec.items():
            name(k); require(isinstance(s,dict) and set(s)=={"type","required","nullable"} and s["type"] in TYPES and type(s["required"]) is bool and type(s["nullable"]) is bool,"Invalid schema")
        errors=[]
        def add(i,k,code):
            require(len(errors)<2000,"Validation error output exceeds bound")
            errors.append({"row":i,"field":k,"code":code})
        for i,r in enumerate(rr):
            for k,s in sorted(spec.items()):
                if k not in r:
                    if s["required"]: add(i,k,"MISSING")
                elif r[k] is None:
                    if not s["nullable"]: add(i,k,"NULL")
                elif not conforms(r[k],s["type"]): add(i,k,"TYPE")
            if not a["allow_extra"]:
                for k in sorted(set(r)-set(spec)): add(i,k,"EXTRA")
        return {"valid":not errors,"row_count":len(rr),"error_count":len(errors),"errors":errors}
    if route=="data.cast_columns":
        rr=rows(a["rows"]); spec=a["types"]
        require(isinstance(spec,dict) and 1<=len(spec)<=64)
        for k,t in spec.items(): name(k);require(t in TYPES,"Invalid cast type")
        out=[]; count=0
        for r in rr:
            q=dict(r)
            for k,t in spec.items():
                if k in q:
                    v=cast(q[k],t)
                    count+=not equal(v,q[k]);q[k]=v
            out.append(q)
        return {"rows":out,"cast_count":count}
    if route in ("data.missing_matrix","data.columnarize"):
        rr=rows(a["rows"]); kk=cols(a["columns"])
        missing=[[i for i,r in enumerate(rr) if k not in r] for k in kk]
        if route=="data.columnarize":
            return {"row_count":len(rr),"columns":[{"name":k,"values":[r.get(k) for r in rr],"missing_indices":m} for k,m in zip(kk,missing)]}
        nulls=[[i for i,r in enumerate(rr) if k in r and r[k] is None] for k in kk]
        unavailable=[set(m)|set(n) for m,n in zip(missing,nulls)]
        return {"rows":len(rr),"columns":kk,"missing":missing,"nulls":nulls,"pair_unavailable":[[len(u&v) for v in unavailable] for u in unavailable],"complete_rows":len(rr)-len(set().union(*unavailable))}
    if route in ("data.reconcile_keys","data.lookup_join"):
        left,right,k=rows(a["left"]),rows(a["right"]),name(a["key"])
        R=index(right,k)
        if route=="data.lookup_join":
            result=[];matched=0;size=32
            for r in left:
                q=R.get(key_for(r,k))
                matched+=q is not None
                entry={"left":r,"right":q}
                size+=len(canonical(entry))+1
                require(size<=999900,"Lookup join result exceeds bound")
                result.append(entry)
            return {"rows":result,"matched":matched,"unmatched":len(left)-matched}
        L=index(left,k);changed=[];same=0
        for key,r in L.items():
            if key in R:
                q=R[key]
                diff=[f for f in sorted(set(r)|set(q)) if f not in r or f not in q or not equal(r[f],q[f])]
                if diff: changed.append({"key":r[k],"fields":diff})
                else: same+=1
        return {"left_only":[r[k] for key,r in L.items() if key not in R],"right_only":[r[k] for key,r in R.items() if key not in L],"unchanged":same,"changed":changed}
    if route=="data.group_robust":
        rr=rows(a["rows"]);g,k=name(a["group"]),name(a["value"]); groups={}
        for r in rr:
            group=key_for(r,g);require(k in r and kind(r[k]) in ("integer","number"),"Numeric group value required")
            groups.setdefault(group,[r[g],[]])[1].append(r[k])
        result=[]
        for key,v in groups.values():
            v.sort();m=quantile(v,.5)
            result.append({"key":key,"count":len(v),"median":m,"q1":quantile(v,.25),"q3":quantile(v,.75),"mad":quantile(sorted(abs(x-m) for x in v),.5)})
        return {"groups":result}
    def tuplekey(row, columns):
        if any(k not in row for k in columns): return None,"MISSING"
        if any(row[k] is None for k in columns): return None,"NULL"
        return tuple(typed_key(row[k]) for k in columns),None
    def unavailable(i,code):return {"row":i,"code":code}
    def temporal_group(row,g):
        k,err=tuplekey(row,g);require(err is None,"Invalid temporal group key");return k
    def numeric(row,k):
        require(k in row and kind(row[k]) in ("integer","number"),"Numeric temporal key required");return row[k]
    def ordered_groups(table,g,t):
        groups={}
        for i,r in enumerate(table):groups.setdefault(temporal_group(r,g),[]).append((numeric(r,t),i))
        for seq in groups.values():
            seq.sort();require(all(seq[i][0]!=seq[i-1][0] for i in range(1,len(seq))),"Duplicate order timestamp")
        return groups
    if route=="data.asof_lookup":
        left,right=rows(a["left"]),rows(a["right"]);g=cols(a["group_keys"]);lt,rt=name(a["left_time"]),name(a["right_time"]);tol=a["tolerance"]
        require(lt not in g and rt not in g and kind(tol) in ("integer","number") and tol>=0,"Invalid as-of fields or tolerance")
        groups=ordered_groups(right,g,rt);times={k:[t for t,_ in seq] for k,seq in groups.items()};matches=[];matched=0
        for i,r in enumerate(left):
            k=temporal_group(r,g);t=numeric(r,lt);pos=bisect_right(times.get(k,[]),t)-1;j=d=None
            if pos>=0:
                time,right_index=groups[k][pos];distance=t-time
                if distance<=tol:j=right_index;d=distance;matched+=1
            matches.append({"left_index":i,"right_index":j,"distance":d})
        return {"matches":matches,"matched":matched,"unmatched":len(left)-matched}
    if route=="data.group_lag":
        table=rows(a["rows"]);g=cols(a["group_keys"]);t,v=name(a["order"]),name(a["value"]);n=a["offset"]
        require(t not in g and v not in g and t!=v and kind(n)=="integer" and 1<=n<=1000,"Invalid lag fields or offset");n=int(n)
        groups=ordered_groups(table,g,t);out=[None]*len(table)
        for seq in groups.values():
            for pos,(_,i) in enumerate(seq):
                j=seq[pos-n][1] if pos>=n else None;missing=j is None or v not in table[j]
                out[i]={"row":i,"prior_index":j,"prior_value":None if missing else table[j][v],"prior_missing":missing}
        return {"rows":out}
    if route=="data.interval_coverage":
        table=rows(a["rows"]);g=cols(a["group_keys"]);s,e=name(a["start"]),name(a["end"])
        require(s!=e and s not in g and e not in g,"Interval fields overlap");groups={}
        for r in table:
            k=temporal_group(r,g);lo,hi=numeric(r,s),numeric(r,e);require(lo<hi,"Invalid half-open interval")
            groups.setdefault(k,([r[x] for x in g],[]))[1].append((lo,hi))
        out=[]
        for group,seq in groups.values():
            covered=[]
            for lo,hi in sorted(seq):
                if covered and lo<=covered[-1][1]:covered[-1][1]=max(covered[-1][1],hi)
                else:covered.append([lo,hi])
            gaps=[[x[1],y[0]] for x,y in zip(covered,covered[1:])]
            def duration(intervals):
                total=0
                for lo,hi in intervals:total+=hi-lo
                return total
            out.append({"group":group,"covered":covered,"gaps":gaps,"covered_duration":duration(covered),"gap_duration":duration(gaps)})
        return {"groups":out,"boundary":"half_open"}
    if route=="data.composite_unique":
        table=rows(a["rows"]); keys=cols(a["keys"]); groups={}; invalid=[]
        for i,r in enumerate(table):
            k,err=tuplekey(r,keys)
            if err:invalid.append(unavailable(i,err))
            else:groups.setdefault(k,[]).append(i)
        dup=[g for g in groups.values() if len(g)>1]
        return {"valid":not(dup or invalid),"duplicate_groups":dup,"invalid_rows":invalid,"distinct_valid_keys":len(groups)}
    if route=="data.foreign_key_check":
        left,right=rows(a["child"]),rows(a["parent"]); ck,pk=cols(a["child_keys"]),cols(a["parent_keys"])
        require(len(ck)==len(pk),"Key arities differ"); target={}; invalid_parent=[]
        for i,r in enumerate(right):
            k,err=tuplekey(r,pk)
            if err:invalid_parent.append(unavailable(i,err))
            else:target.setdefault(k,[]).append(i)
        dup=[g for g in target.values() if len(g)>1]; matched=[]; orphan=[]; ambiguous=[]; invalid=[]
        for i,r in enumerate(left):
            k,err=tuplekey(r,ck)
            if err:invalid.append(unavailable(i,err))
            elif k not in target:orphan.append(i)
            elif len(target[k])!=1:ambiguous.append(i)
            else:matched.append([i,target[k][0]])
        return {"valid":not(dup or invalid_parent or orphan or ambiguous or invalid),"matches":matched,"orphan_rows":orphan,"ambiguous_rows":ambiguous,"invalid_child":invalid,"invalid_parent":invalid_parent,"duplicate_parent_groups":dup}
    if route=="data.functional_dependency":
        table=rows(a["rows"]); det,dep=cols(a["determinants"]),cols(a["dependents"]);require(not set(det)&set(dep),"Determinant and dependent columns overlap")
        groups={};invalid=[]
        for i,r in enumerate(table):
            k,err=tuplekey(r,det);v,err2=tuplekey(r,dep)
            if err or err2:invalid.append(unavailable(i,err or err2))
            else:groups.setdefault(k,{}).setdefault(v,[]).append(i)
        conflicts=[list(g.values()) for g in groups.values() if len(g)>1]
        return {"holds":not(conflicts or invalid),"conflicting_groups":conflicts,"invalid_rows":invalid,"distinct_determinants":len(groups)}
    if route=="data.schema_compatibility":
        def schema(x):
            require(isinstance(x,dict) and 1<=len(x)<=64,"Invalid schema")
            for k,s in x.items():
                name(k);require(isinstance(s,dict) and set(s)=={"type","required","nullable"} and s["type"] in TYPES and type(s["required"]) is bool and type(s["nullable"]) is bool,"Invalid schema")
            return x
        w,r=schema(a["writer"]),schema(a["reader"]);wa,ra=a["writer_allow_extra"],a["reader_allow_extra"]
        require(type(wa) is bool and type(ra) is bool,"Invalid extra-column policy")
        reasons=[]
        for k,s in sorted(r.items()):
            t=w.get(k)
            if t is None:
                if s["required"]:reasons.append({"field":k,"code":"REQUIRED_NOT_GUARANTEED"})
                if wa:reasons.append({"field":k,"code":"UNCONSTRAINED_WRITER_FIELD"})
                continue
            if s["required"] and not t["required"]:reasons.append({"field":k,"code":"REQUIRED_NOT_GUARANTEED"})
            if t["nullable"] and not s["nullable"]:reasons.append({"field":k,"code":"NULL_NOT_ACCEPTED"})
            if t["type"]!=s["type"] and not(t["type"]=="integer" and s["type"]=="number"):reasons.append({"field":k,"code":"TYPE_NOT_ACCEPTED"})
        if not ra:
            for k in sorted(set(w)-set(r)):reasons.append({"field":k,"code":"WRITER_FIELD_NOT_ACCEPTED"})
            if wa:reasons.append({"field":None,"code":"UNCONSTRAINED_WRITER_EXTRAS"})
        return {"compatible":not reasons,"direction":"writer_to_reader","reasons":reasons}
    if route=="data.decolumnarize":
        n=a["row_count"];c=a["columns"]
        require(type(n) is int and 0<=n<=1000 and isinstance(c,list) and 1<=len(c)<=64,"Invalid column table")
        names=[];out=[{} for _ in range(n)]
        for col in c:
            require(isinstance(col,dict) and set(col)=={"name","values","missing_indices"},"Invalid column descriptor")
            k=name(col["name"]);require(k not in names,"Duplicate column");names.append(k)
            v,m=col["values"],col["missing_indices"]
            require(isinstance(v,list) and len(v)==n and isinstance(m,list) and len(m)<=n,"Invalid column length")
            require(all(type(i) is int and 0<=i<n for i in m) and len(set(m))==len(m),"Invalid missing indices");m=set(m)
            for i,x in enumerate(v):
                kind(x)
                if i in m:require(x is None,"Missing index has non-null value")
                else:out[i][k]=x
        return {"rows":out}
    if route=="data.interval_overlap_audit":
        table=rows(a["rows"]);g=cols(a["group_keys"]);s,e=name(a["start"]),name(a["end"])
        require(s!=e and s not in g and e not in g,"Interval fields overlap")
        groups={}
        for i,r in enumerate(table):
            k,err=tuplekey(r,g);require(err is None,"Invalid interval group key")
            require(s in r and e in r and kind(r[s]) in ("number","integer") and kind(r[e]) in ("number","integer") and r[s]<r[e],"Invalid half-open interval")
            groups.setdefault(k,[]).append((r[s],r[e],i))
        pairs=[]
        for seq in groups.values():
            active=[]
            for start,end,i in sorted(seq):
                active=[(y,j) for y,j in active if y>start]
                for y,j in active:
                    require(len(pairs)<5000,"Too many overlapping interval pairs")
                    pairs.append([min(i,j),max(i,j)])
                active.append((end,i))
        return {"valid":not pairs,"overlapping_pairs":sorted(pairs),"interval_count":len(table),"boundary":"half_open"}
    if route=="data.join_cardinality":
        left,right=rows(a["left"]),rows(a["right"]);lk,rk=cols(a["left_keys"]),cols(a["right_keys"]);budget=a["pair_budget"]
        require(len(lk)==len(rk) and type(budget) is int and 0<=budget<=2000000,"Invalid join arity or pair budget")
        def keycounts(table,keys):
            groups={};bad=[]
            for i,r in enumerate(table):
                k,err=tuplekey(r,keys)
                if err:bad.append(unavailable(i,err))
                else:
                    if k not in groups:groups[k]=([r[x] for x in keys],0)
                    label,n=groups[k];groups[k]=(label,n+1)
            return groups,bad
        l,lb=keycounts(left,lk);r,rb=keycounts(right,rk)
        inner=0;ln=0;rn=0;multi=[]
        for key,(label,n) in l.items():
            m=r.get(key,(None,0))[1]
            inner+=n*m
            if m==0:ln+=n
            if n>1 and m>1:multi.append({"key":label,"left_count":n,"right_count":m,"pairs":n*m})
        rn=sum(n for key,(_,n) in r.items() if key not in l)
        ln+=len(lb);rn+=len(rb);full=inner+ln+rn
        return {"inner_pairs":inner,"left_pairs":inner+ln,"right_pairs":inner+rn,"full_pairs":full,"left_unmatched":ln,"right_unmatched":rn,"many_to_many":multi,"invalid_left":lb,"invalid_right":rb,"full_within_budget":full<=budget}
    if route=="data.row_delta_apply":
        original=rows(a["rows"]);ks=cols(a["keys"]);changes=a["changes"]
        require(isinstance(changes,list) and len(changes)<=256,"Invalid change set")
        def strict_key(r):
            k,err=tuplekey(r,ks);require(err is None,"Missing or null change key");return k
        current={}
        for r in original:
            k=strict_key(r);require(k not in current,"Duplicate starting key");current[k]=r
        plan={};new=[];counts={"inserted":0,"updated":0,"deleted":0}
        def same(a,b):return a.keys()==b.keys() and all(equal(v,b[k]) for k,v in a.items())
        # Validate entirely against original state; never mutate incrementally.
        for change in changes:
            require(isinstance(change,dict) and set(change)=={"before","after"},"Invalid change descriptor")
            b,c=change["before"],change["after"];require(b is not None or c is not None,"Empty change")
            if b is not None:rows([b])
            if c is not None:rows([c])
            k=strict_key(b if b is not None else c)
            require(k not in plan,"Duplicate change key")
            if b is None:
                require(k not in current,"Insert key already exists");new.append(c);counts["inserted"]+=1
            else:
                require(k in current and same(current[k],b),"Stale or mismatched before image")
                if c is not None:
                    require(strict_key(c)==k and not same(b,c),"Update must change row without changing key");counts["updated"]+=1
                else:counts["deleted"]+=1
            plan[k]=c
        out=[]
        for k,r in current.items():
            q=plan.get(k,r)
            if q is not None:out.append(q)
        out.extend(new);require(len(out)<=1000,"Output row cap")
        return {"rows":out,**counts}
    if route=="data.coalesce_columns":
        table=rows(a["rows"]);source=cols(a["source_columns"]);dest=name(a["destination"])
        require(dest not in source and all(dest not in r for r in table),"Destination column already exists")
        output=[];selected=[];conflicts=[]
        for i,r in enumerate(table):
            require(len(r)<64 or not any(k in r for k in source),"Output width exceeds bound")
            q=dict(r);present=[k for k in source if k in r];nn=[k for k in present if r[k] is not None]
            if nn:
                k=nn[0];q[dest]=r[k];selected.append(k)
                if any(not equal(r[x],r[k]) for x in nn[1:]):conflicts.append(i)
            elif present:q[dest]=None;selected.append(present[0])
            else:selected.append(None)
            output.append(q)
        return {"rows":output,"selected_sources":selected,"conflict_rows":conflicts}
    if route=="data.missing_runs":
        table=rows(a["rows"]);g=cols(a["group_keys"]);t,v=name(a["order"]),name(a["value"])
        require(t not in g and v not in g and t!=v,"Invalid observation fields")
        groups=ordered_groups(table,g,t);out=[]
        for seq in groups.values():
            current=None
            for time,i in seq:
                r=table[i];status="MISSING" if v not in r else "NULL" if r[v] is None else None
                if status is None:current=None;continue
                if current is None or current["status"]!=status:
                    current={"group":[r[k] for k in g],"status":status,"first_order":time,"last_order":time,"row_indices":[]};out.append(current)
                current["last_order"]=time;current["row_indices"].append(i)
        return {"runs":out,"missing_rows":sum(len(x["row_indices"]) for x in out if x["status"]=="MISSING"),"null_rows":sum(len(x["row_indices"]) for x in out if x["status"]=="NULL")}
    if route=="data.rename_columns":
        table=rows(a["rows"]);mapping=a["mapping"]
        require(isinstance(mapping,dict) and 1<=len(mapping)<=64,"Invalid rename map")
        for k,v in mapping.items():name(k);name(v)
        require(len(set(mapping.values()))==len(mapping),"Duplicate rename destination")
        result=[];total=0
        for r in table:
            q={}
            for k,v in r.items():
                target=mapping.get(k,k)
                require(target not in q,"Rename would overwrite unmapped field")
                q[target]=v;total+=target!=k
            result.append(q)
        return {"rows":result,"renamed_cells":total}
    if route=="data.multiset_delta":
        left,right=rows(a["left"]),rows(a["right"])
        def sig(row):
            return tuple((k,("null",None) if v is None else typed_key(v)) for k,v in sorted(row.items()))
        from collections import defaultdict,deque
        queues=defaultdict(deque)
        for j,r in enumerate(right):queues[sig(r)].append(j)
        pairs=[];unmatched_left=[];used=set()
        for i,r in enumerate(left):
            q=queues[sig(r)]
            if q:
                j=q.popleft();pairs.append([i,j]);used.add(j)
            else:unmatched_left.append(i)
        return {"pairs":pairs,"left_only":unmatched_left,"right_only":[j for j in range(len(right)) if j not in used]}
    if route=="data.group_rank":
        table=rows(a["rows"]);g=cols(a["group_keys"]);v=name(a["value"]);descending=a["descending"]
        require(v not in g and type(descending) is bool,"Invalid rank arguments")
        groups={};out=[None]*len(table)
        for i,r in enumerate(table):
            k=temporal_group(r,g)
            if v not in r or r[v] is None:
                out[i]={"row":i,"status":"MISSING" if v not in r else "NULL","rank":None,"dense_rank":None}
            else:groups.setdefault(k,[]).append((numeric(r,v),i))
        for seq in groups.values():
            seq.sort(key=lambda x:(-x[0] if descending else x[0],x[1]));last=None;dense=0;rank=0
            for pos,(value,i) in enumerate(seq):
                if last is None or last!=value:dense+=1;rank=pos+1;last=value
                out[i]={"row":i,"status":"RANKED","rank":rank,"dense_rank":dense}
        return {"rows":out}
    if route=="data.forward_fill":
        table=rows(a["rows"]);g=cols(a["group_keys"]);t,v=name(a["order"]),name(a["value"]);age=a["max_age"];fill=a["fill_null"]
        require(t not in g and v not in g and t!=v and kind(age) in ("integer","number") and age>=0 and type(fill) is bool,"Invalid fill arguments")
        out=[dict(r) for r in table];provenance=[];groups=ordered_groups(table,g,t)
        for seq in groups.values():
            source=None
            for time,i in seq:
                r=table[i];status="MISSING" if v not in r else "NULL" if r[v] is None else "OBSERVED"
                if status=="OBSERVED":source=(time,i);continue
                if status=="NULL" and not fill:source=None;continue
                if source is not None and time-source[0]<=age:
                    require(status!="MISSING" or len(r)<64,"Output width exceeds bound")
                    out[i][v]=table[source[1]][v];provenance.append({"row":i,"source_index":source[1],"age":time-source[0],"original_status":status})
        return {"rows":out,"fills":sorted(provenance,key=lambda x:x["row"])}
    if route=="data.sessionize":
        table=rows(a["rows"]);g=cols(a["group_keys"]);t=name(a["order"]);gap=a["max_gap"]
        require(t not in g and kind(gap) in ("integer","number") and gap>=0,"Invalid session arguments")
        assignments=[None]*len(table);sessions=[]
        for seq in ordered_groups(table,g,t).values():
            current=None
            for time,i in seq:
                if current is None or time-current["end"]>gap:
                    current={"id":len(sessions),"group":[table[i][k] for k in g],"start":time,"end":time,"row_indices":[]}
                    sessions.append(current)
                current["end"]=time;current["row_indices"].append(i);assignments[i]=current["id"]
        return {"assignments":assignments,"sessions":sessions}
    if route=="data.interval_lookup":
        left,right=rows(a["left"]),rows(a["right"]);lk,rk=cols(a["left_keys"]),cols(a["right_keys"]);t,s,e=name(a["left_time"]),name(a["start"]),name(a["end"])
        require(len(lk)==len(rk) and t not in lk and s not in rk and e not in rk and s!=e,"Invalid interval lookup fields")
        groups={}
        for j,r in enumerate(right):
            k=temporal_group(r,rk);start,end=numeric(r,s),numeric(r,e);require(start<end,"Invalid half-open interval")
            groups.setdefault(k,[]).append((start,end,j))
        for seq in groups.values():
            seq.sort();require(all(seq[i-1][1]<=seq[i][0] for i in range(1,len(seq))),"Ambiguous overlapping effective intervals")
        starts={k:[x[0] for x in seq] for k,seq in groups.items()};out=[]
        for i,r in enumerate(left):
            k,err=tuplekey(r,lk);j=None
            if err:status=err+"_KEY"
            elif t not in r:status="MISSING_TIME"
            elif r[t] is None:status="NULL_TIME"
            else:
                time=numeric(r,t);seq=groups.get(k,[]);pos=bisect_right(starts.get(k,[]),time)-1
                if pos>=0 and time<seq[pos][1]:j=seq[pos][2]
                status="MATCHED" if j is not None else "NO_INTERVAL"
            out.append({"left_index":i,"right_index":j,"status":status})
        return {"matches":out,"matched":sum(x["status"]=="MATCHED" for x in out),"boundary":"half_open"}
    if route=="data.key_partition":
        left,right=rows(a["left"]),rows(a["right"]);lk,rk=cols(a["left_keys"]),cols(a["right_keys"]);require(len(lk)==len(rk),"Key arity mismatch")
        right_set=set();invalid_right=[]
        for j,r in enumerate(right):
            k,err=tuplekey(r,rk)
            if err:invalid_right.append(unavailable(j,err))
            else:right_set.add(k)
        present=[];absent=[];invalid_left=[]
        for i,r in enumerate(left):
            k,err=tuplekey(r,lk)
            if err:invalid_left.append(unavailable(i,err))
            elif k in right_set:present.append(i)
            else:absent.append(i)
        return {"present":present,"absent":absent,"invalid_left":invalid_left,"invalid_right":invalid_right,"distinct_right_keys":len(right_set)}
    if route=="data.group_topk":
        table=rows(a["rows"]);g=cols(a["group_keys"]);v=name(a["value"]);desc=a["descending"];limit=a["k"];ties=a["include_ties"]
        require(v not in g and type(desc) is bool and type(ties) is bool and type(limit) is int and 1<=limit<=100,"Invalid top-k arguments")
        groups={}
        for i,r in enumerate(table):
            k=temporal_group(r,g);entry=groups.setdefault(k,{"group":[r[x] for x in g],"items":[],"missing":[],"nulls":[]})
            if v not in r:entry["missing"].append(i)
            elif r[v] is None:entry["nulls"].append(i)
            else:entry["items"].append((numeric(r,v),i))
        result=[]
        for z in groups.values():
            seq=sorted(z["items"],key=lambda x:(-x[0] if desc else x[0],x[1]));chosen=seq[:limit]
            if ties and chosen:
                cutoff=chosen[-1][0];chosen.extend(x for x in seq[limit:] if x[0]==cutoff)
            result.append({"group":z["group"],"selected_indices":[i for _,i in chosen],"missing":z["missing"],"nulls":z["nulls"]})
        return {"groups":result}
    if route=="data.group_weighted_summary":
        table=rows(a["rows"]);g=cols(a["group_keys"]);v,w=name(a["value"]),name(a["weight"]);require(v!=w and v not in g and w not in g,"Invalid weighted summary fields")
        groups={}
        def compensated(vals):
            total=0.0;correction=0.0
            for x in vals:
                t=total+x
                correction+=(total-t)+x if abs(total)>=abs(x) else (x-t)+total
                total=t
            return total+correction
        for i,r in enumerate(table):
            k=temporal_group(r,g);z=groups.setdefault(k,{"group":[r[x] for x in g],"weights":[],"products":[],"missing":[],"nulls":[],"zero_weight":0,"used":0})
            # Invalid present cells are refused even if counterpart is missing.
            if v in r and r[v] is not None:numeric(r,v)
            if w in r and r[w] is not None:require(numeric(r,w)>=0,"Negative weight")
            if v not in r or w not in r:z["missing"].append(i)
            elif r[v] is None or r[w] is None:z["nulls"].append(i)
            elif r[w]==0:z["zero_weight"]+=1
            else:
                z["used"]+=1;z["weights"].append(r[w]);z["products"].append(r[w]*r[v])
        result=[]
        for z in groups.values():
            weighted=compensated(z["products"]);weight=compensated(z["weights"])
            result.append({"group":z["group"],"used":z["used"],"zero_weight":z["zero_weight"],"missing":z["missing"],"nulls":z["nulls"],"weight_sum":weight,"weighted_sum":weighted,"weighted_mean":weighted/weight if weight else None})
        return {"groups":result}
    if route=="data.group_transition_counts":
        table=rows(a["rows"]);g=cols(a["group_keys"]);t,v=name(a["order"]),name(a["value"])
        require(t not in g and v not in g and t!=v,"Invalid transition fields")
        def state(r):
            if v not in r:return ("MISSING",None),{"status":"MISSING"}
            if r[v] is None:return ("NULL",None),{"status":"NULL"}
            return ("VALUE",typed_key(r[v])),{"status":"VALUE","value":r[v]}
        result=[]
        for seq in ordered_groups(table,g,t).values():
            trans={};previous=None
            for _,i in seq:
                key,label=state(table[i])
                if previous is not None:
                    pk,pl=previous;k=(pk,key)
                    if k not in trans:trans[k]={"from":pl,"to":label,"count":0}
                    trans[k]["count"]+=1
                previous=(key,label)
            result.append({"group":[table[seq[0][1]][k] for k in g],"transitions":list(trans.values()),"observation_count":len(seq)})
        return {"groups":result}
    if route=="data.column_value_counts":
        table=rows(a["rows"]);columns=cols(a["columns"]);limit=a["top_limit"]
        require(type(limit) is int and 1<=limit<=20,"Invalid top-limit")
        output=[]
        for c in columns:
            missing=nulls=0;counts={}
            for i,r in enumerate(table):
                if c not in r:missing+=1
                elif r[c] is None:nulls+=1
                else:
                    k=typed_key(r[c])
                    if k not in counts:counts[k]={"value":r[c],"count":0,"first_index":i}
                    counts[k]["count"]+=1
            top=sorted(counts.values(),key=lambda x:(-x["count"],x["first_index"]))[:limit]
            output.append({"column":c,"missing":missing,"nulls":nulls,"distinct":len(counts),"top":top,"other_observed_count":len(table)-missing-nulls-sum(x["count"] for x in top)})
        return {"row_count":len(table),"columns":output}
    if route=="data.stack_tables":
        tables=a["tables"];strict=a["strict"];require(isinstance(tables,list) and 1<=len(tables)<=16 and type(strict) is bool,"Invalid stack arguments")
        output=[];lineage=[];union=set();baseline=None
        for i,table in enumerate(tables):
            rr=rows(table);current=set(k for r in rr for k in r)
            if rr:
                if strict and baseline is not None:require(current==baseline,"Strict stack schema mismatch")
                if baseline is None:baseline=current
            union.update(current);require(len(union)<=64 and len(output)+len(rr)<=1000,"Stack bound exceeded")
            for j,r in enumerate(rr):output.append(dict(r));lineage.append([i,j])
        return {"rows":output,"columns":sorted(union),"source_indices":lineage}
    if route=="data.rolling_missingness":
        table=rows(a["rows"]);g=cols(a["group_keys"]);t,v=name(a["order"]),name(a["value"]);window=a["window"]
        require(t not in g and v not in g and t!=v and kind(window) in ("integer","number") and window>=0,"Invalid rolling window")
        out=[None]*len(table)
        def state(i):return "missing" if v not in table[i] else "nulls" if table[i][v] is None else "observed"
        for seq in ordered_groups(table,g,t).values():
            start=0;counts={"missing":0,"nulls":0,"observed":0}
            for end,(time,i) in enumerate(seq):
                counts[state(i)]+=1
                while time-seq[start][0]>window:
                    counts[state(seq[start][1])]-=1;start+=1
                out[i]={"row":i,"earliest_index":seq[start][1],"count":end-start+1,**counts}
        return {"rows":out,"boundary":"inclusive_past"}
    if route=="data.group_distinct_count":
        table=rows(a["rows"]);g=cols(a["group_keys"]);v=cols(a["value_columns"])
        require(not set(g)&set(v),"Group and value fields overlap")
        groups={}
        for i,r in enumerate(table):
            k=temporal_group(r,g)
            z=groups.setdefault(k,{"group":[r[c] for c in g],"seen":set(),"observed":0,"missing":[],"nulls":[]})
            if any(c not in r for c in v):z["missing"].append(i)
            elif any(r[c] is None for c in v):z["nulls"].append(i)
            else:z["observed"]+=1;z["seen"].add(tuple(typed_key(r[c]) for c in v))
        return {"groups":[{"group":z["group"],"observed":z["observed"],"distinct":len(z["seen"]),"duplicates":z["observed"]-len(z["seen"]),"missing":z["missing"],"nulls":z["nulls"]} for z in groups.values()]}
    if route=="data.group_cumulative_sum":
        table=rows(a["rows"]);g=cols(a["group_keys"]);t,v=name(a["order"]),name(a["value"])
        require(t!=v and t not in g and v not in g,"Invalid ordered sum fields")
        out=[None]*len(table)
        for seq in ordered_groups(table,g,t).values():
            total=0;used=0
            for _,i in seq:
                r=table[i]
                if v not in r:state="MISSING"
                elif r[v] is None:state="NULL"
                else:
                    state="VALUE";total+=numeric(r,v);used+=1
                out[i]={"row":i,"status":state,"observed_count":used,"cumulative_sum":total if used else None}
        return {"rows":out,"boundary":"inclusive_past"}
    if route=="data.bucket_rows":
        table=rows(a["rows"]);v=name(a["value"]);b=a["boundaries"]
        require(isinstance(b,list) and 1<=len(b)<=64,"Invalid bucket boundaries")
        require(all(kind(x) in ("integer","number") for x in b) and all(x<y for x,y in zip(b,b[1:])),"Boundaries must be strictly increasing numeric values")
        bins=[{"index":i,"lower":b[i-1] if i else None,"upper":b[i] if i<len(b) else None,"indices":[]} for i in range(len(b)+1)]
        missing=[];nulls=[]
        for i,r in enumerate(table):
            if v not in r:missing.append(i)
            elif r[v] is None:nulls.append(i)
            else:bins[bisect_right(b,numeric(r,v))]["indices"].append(i)
        return {"bins":bins,"missing":missing,"nulls":nulls,"boundary":"lower_inclusive_upper_exclusive"}
    if route=="data.row_presence_profile":
        table=rows(a["rows"]);columns=cols(a["columns"]);patterns={};out=[]
        for i,r in enumerate(table):
            state=tuple("M" if c not in r else "N" if r[c] is None else "V" for c in columns)
            out.append({"row":i,"missing":state.count("M"),"nulls":state.count("N"),"observed":state.count("V")})
            patterns.setdefault(state,[]).append(i)
        return {"columns":columns,"rows":out,"patterns":[{"states":"".join(k),"indices":v} for k,v in patterns.items()],"legend":{"M":"missing","N":"null","V":"observed"}}
    if route=="data.completeness_partition":
        table=rows(a["rows"]);columns=cols(a["columns"]);allow=a["allow_null"]
        require(type(allow) is bool,"Invalid null policy")
        accepted=[];indices=[];excluded=[]
        for i,r in enumerate(table):
            missing=[c for c in columns if c not in r];nulls=[c for c in columns if c in r and r[c] is None]
            if missing or nulls and not allow:excluded.append({"row":i,"missing":missing,"nulls":nulls})
            else:accepted.append(dict(r));indices.append(i)
        return {"accepted_rows":accepted,"accepted_indices":indices,"excluded":excluded,"row_count":len(table)}
    if route=="data.group_numeric_report":
        table=rows(a["rows"]);g=cols(a["group_keys"]);v=cols(a["value_columns"])
        require(len(g)<=16 and len(v)<=16 and not set(g)&set(v),"Invalid report fields")
        groups={}
        for r in table:
            key=temporal_group(r,g)
            z=groups.setdefault(key,{"group":[r[c] for c in g],"measure":[{"values":[],"missing":0,"nulls":0} for c in v]})
            require(len(groups)*len(v)<=1000,"Report row bound exceeded")
            for c,q in zip(v,z["measure"]):
                if c not in r:q["missing"]+=1
                elif r[c] is None:q["nulls"]+=1
                else:q["values"].append(numeric(r,c))
        group_columns=["group_"+str(i+1) for i in range(len(g))]
        output=[]
        for z in groups.values():
            for c,q in zip(v,z["measure"]):
                x=q["values"];total=0
                for value in x:total+=value
                output.append({**dict(zip(group_columns,z["group"])),"measure":c,"observed":len(x),"missing":q["missing"],"nulls":q["nulls"],"sum":total if x else None,"min":min(x) if x else None,"max":max(x) if x else None,"mean":total/len(x) if x else None})
        return {"group_columns":dict(zip(group_columns,g)),"rows":output}
    if route=="data.cross_tab_counts":
        table=rows(a["rows"]);rk,ck=name(a["row"]),name(a["column"]);require(rk!=ck,"Contingency fields must differ")
        def state(r,c):
            if c not in r:return ("MISSING",None),None
            if r[c] is None:return ("NULL",None),None
            return ("VALUE",typed_key(r[c])),r[c]
        cells={}
        for r in table:
            akey,av=state(r,rk);bkey,bv=state(r,ck);key=(akey,bkey)
            z=cells.setdefault(key,{"row_state":akey[0],"row_value":av,"column_state":bkey[0],"column_value":bv,"count":0})
            z["count"]+=1
        return {"row_column":rk,"column_column":ck,"rows":list(cells.values()),"row_count":len(table)}
    if route in ("data.row_delta_plan","data.key_cell_changes"):
        left,right=rows(a["left"]),rows(a["right"]);ks=cols(a["keys"])
        def unique(table):
            d={}
            for i,r in enumerate(table):
                k,err=tuplekey(r,ks);require(err is None and k not in d,"Missing, null or duplicate reconciliation key")
                d[k]=(i,r)
            return d
        L,R=unique(left),unique(right)
        if route=="data.row_delta_plan":
            changes=[];counts={"inserted":0,"updated":0,"deleted":0}
            def same(x,y):return x.keys()==y.keys() and all(equal(v,y[k]) for k,v in x.items())
            for key,(_,r) in L.items():
                q=R[key][1] if key in R else None
                if q is None:changes.append({"before":r,"after":None});counts["deleted"]+=1
                elif not same(r,q):changes.append({"before":r,"after":q});counts["updated"]+=1
                require(len(changes)<=256,"Delta plan exceeds apply-compatible change bound")
            for key,(_,r) in R.items():
                if key not in L:changes.append({"before":None,"after":r});counts["inserted"]+=1
                require(len(changes)<=256,"Delta plan exceeds apply-compatible change bound")
            return {"changes":changes,**counts}
        columns=cols(a["columns"]);require(len(ks)<=16 and len(columns)<=16 and not set(ks)&set(columns),"Invalid reconciliation report fields")
        names=["key_"+str(i+1) for i in range(len(ks))];out=[]
        def state(r,c):
            if r is None:return "ABSENT_ROW",None
            if c not in r:return "MISSING",None
            if r[c] is None:return "NULL",None
            return "VALUE",r[c]
        for key in list(L)+[k for k in R if k not in L]:
            li,l=L.get(key,(None,None));ri,r=R.get(key,(None,None));kvals=[(l if l is not None else r)[k] for k in ks]
            if l is None or r is None:
                out.append({**dict(zip(names,kvals)),"field":None,"left_index":li,"right_index":ri,"left_state":"ABSENT_ROW" if l is None else "PRESENT_ROW","right_state":"ABSENT_ROW" if r is None else "PRESENT_ROW","left_value":None,"right_value":None})
            else:
                for c in columns:
                    ls,lv=state(l,c);rs,rv=state(r,c)
                    if ls!=rs or not equal(lv,rv):
                        out.append({**dict(zip(names,kvals)),"field":c,"left_index":li,"right_index":ri,"left_state":ls,"right_state":rs,"left_value":lv,"right_value":rv})
                    require(len(out)<=1000,"Cell-change report exceeds bound")
            require(len(out)<=1000,"Cell-change report exceeds bound")
        return {"key_columns":dict(zip(names,ks)),"rows":out}
    if route in ("data.recode_values","data.domain_check"):
        rr=rows(a["rows"])
        def key(v):
            return ("null",None) if kind(v)=="null" else typed_key(v)
        if route=="data.recode_values":
            rules=a["rules"];require(isinstance(rules,list) and 1<=len(rules)<=256,"Invalid recode rules")
            lookup={};matched=[0]*len(rules);changed=[0]*len(rules)
            for i,r in enumerate(rules):
                require(isinstance(r,dict) and set(r)=={"column","from","to"},"Invalid recode rule")
                c=name(r["column"]);k=(c,key(r["from"]));kind(r["to"])
                require(k not in lookup,"Duplicate recode rule");lookup[k]=(i,r["to"])
            out=[]
            for r in rr:
                q=dict(r)
                for c,v in r.items():
                    hit=lookup.get((c,key(v)))
                    if hit is not None:
                        i,w=hit;matched[i]+=1;changed[i]+=not equal(v,w);q[c]=w
                out.append(q)
            return {"rows":out,"rules":[{"rule":i,"matched":m,"changed":changed[i]} for i,m in enumerate(matched)]}
        domains=a["domains"];allow=a["allow_missing"]
        require(isinstance(domains,dict) and 1<=len(domains)<=64 and type(allow) is bool,"Invalid domains")
        accepted={}
        for c,values in domains.items():
            name(c);require(isinstance(values,list) and 1<=len(values)<=256,"Invalid domain")
            keys=[key(v) for v in values];require(len(set(keys))==len(keys),"Duplicate domain value");accepted[c]=set(keys)
        violations=[];counts=[];valid_indices=[]
        for c,keys in sorted(accepted.items()):
            missing=nulls=outside=0
            for i,r in enumerate(rr):
                reason=None
                if c not in r:
                    missing+=1
                    if not allow:reason="MISSING"
                else:
                    v=r[c];nulls+=v is None
                    if key(v) not in keys:outside+=1;reason="OUTSIDE_DOMAIN"
                if reason:
                    violations.append({"row":i,"column":c,"reason":reason,"value":r.get(c)})
                    require(len(violations)<=1000,"Domain report exceeds bound")
            counts.append({"column":c,"missing":missing,"nulls":nulls,"outside":outside})
        invalid={v["row"] for v in violations}
        valid_indices=[i for i in range(len(rr)) if i not in invalid]
        return {"valid":not violations,"row_count":len(rr),"columns":counts,"violations":violations,"accepted_indices":valid_indices,"accepted_rows":[rr[i] for i in valid_indices]}
    if route in ("data.derive_numeric","data.group_share"):
        rr=rows(a["rows"]);dest=name(a["destination"])
        require(all(dest not in r and len(r)<64 for r in rr),"Destination collision or row width")
        out=[dict(r) for r in rr];states=[]
        if route=="data.derive_numeric":
            l,r,op=name(a["left_column"]),name(a["right_column"]),a["operation"]
            require(dest not in (l,r) and op in ("add","subtract","multiply","divide"),"Invalid derivation")
            for i,q in enumerate(rr):
                require(all(c not in q or q[c] is None or kind(q[c]) in ("integer","number") for c in (l,r)),"Non-numeric input")
                if l not in q or r not in q:state="MISSING"
                elif q[l] is None or q[r] is None:state="NULL";out[i][dest]=None
                elif op=="divide" and q[r]==0:state="ZERO_DENOMINATOR";out[i][dest]=None
                else:
                    x,y=float(q[l]),float(q[r])
                    v=x+y if op=="add" else x-y if op=="subtract" else x*y if op=="multiply" else x/y
                    t=kind(v);out[i][dest]=int(v) if t=="integer" else v;state="VALUE"
                states.append(state)
            return {"rows":out,"states":states}
        g=cols(a["group_keys"]);v=name(a["value"]);require(v not in g and dest not in g and dest!=v,"Invalid share fields")
        groups={};group_index=[]
        for q in rr:
            k=temporal_group(q,g);group_index.append(k)
            if k not in groups:groups[k]={"group":[q[c] for c in g],"total":0,"observed":0,"missing":0,"nulls":0}
            z=groups[k]
            if v not in q:z["missing"]+=1
            elif q[v] is None:z["nulls"]+=1
            else:
                x=numeric(q,v);require(x>=0,"Negative share input");z["total"]+=float(x);z["observed"]+=1
        for i,q in enumerate(rr):
            z=groups[group_index[i]]
            if v not in q:state="MISSING"
            elif q[v] is None:state="NULL";out[i][dest]=None
            elif z["total"]==0:state="ZERO_TOTAL";out[i][dest]=None
            else:
                state="VALUE";fraction=q[v]/z["total"];out[i][dest]=int(fraction) if fraction.is_integer() else fraction
            states.append(state)
        return {"rows":out,"states":states,"groups":list(groups.values())}
    if route=="data.numeric_bounds_check":
        table=rows(a["rows"]);bounds=a["bounds"]
        require(isinstance(bounds,dict) and 1<=len(bounds)<=64,"Invalid bounds")
        for c,spec in bounds.items():
            name(c);require(isinstance(spec,dict) and set(spec)=={"min","max","allow_missing","allow_null"},"Invalid bound rule")
            require(kind(spec["min"]) in ("number","integer") and kind(spec["max"]) in ("number","integer") and spec["min"]<=spec["max"] and type(spec["allow_missing"]) is bool and type(spec["allow_null"]) is bool,"Invalid numeric bounds")
        violations=[];accepted_indices=[];bad_indices=set()
        for c,spec in sorted(bounds.items()):
            for i,r in enumerate(table):
                reason=None
                if c not in r:
                    if not spec["allow_missing"]:reason="MISSING"
                elif r[c] is None:
                    if not spec["allow_null"]:reason="NULL"
                elif kind(r[c]) not in ("number","integer"):reason="TYPE"
                elif r[c]<spec["min"]:reason="BELOW_MIN"
                elif r[c]>spec["max"]:reason="ABOVE_MAX"
                if reason:
                    violations.append({"row":i,"column":c,"reason":reason,"value":r.get(c)})
                    require(len(violations)<=1000,"Bounds report exceeds limit");bad_indices.add(i)
        accepted_indices=[i for i in range(len(table)) if i not in bad_indices]
        return {"valid":not violations,"row_count":len(table),"accepted_indices":accepted_indices,"accepted_rows":[table[i] for i in accepted_indices],"violations":violations}
    if route=="data.group_total_check":
        table=rows(a["rows"]);targets=rows(a["expected_rows"]);g=cols(a["group_keys"]);v=name(a["value"]);ev=name(a["expected_value"]);tol=a["tolerance"]
        require(len(g)<=16 and v not in g and ev not in g and kind(tol) in ("number","integer") and tol>=0,"Invalid total check fields")
        by_group={}
        for r in table:
            k=temporal_group(r,g)
            if k not in by_group:by_group[k]={"group":[r[c] for c in g],"sum":0.0,"row_count":0,"observed":0,"missing":0,"nulls":0,"expected":None}
            z=by_group[k];z["row_count"]+=1
            if v not in r:z["missing"]+=1
            elif r[v] is None:z["nulls"]+=1
            else:z["sum"]+=float(numeric(r,v));z["observed"]+=1
        for r in targets:
            k=temporal_group(r,g)
            if k not in by_group:by_group[k]={"group":[r[c] for c in g],"sum":0.0,"row_count":0,"observed":0,"missing":0,"nulls":0,"expected":None}
            z=by_group[k];require(z["expected"] is None,"Duplicate expected group");z["expected"]=numeric(r,ev)
        require(len(by_group)<=1000,"Total report exceeds bound")
        def norm(n):return int(n) if kind(n)=="integer" else n
        names=["group_"+str(i+1) for i in range(len(g))];out=[]
        for z in by_group.values():
            total=norm(z["sum"]) if z["observed"] else None;exp=norm(z["expected"]) if z["expected"] is not None else None;delta=None
            if exp is None:state="UNEXPECTED_GROUP"
            elif z["row_count"]==0:state="NO_ROWS"
            elif z["missing"] or z["nulls"]:state="INCOMPLETE"
            else:
                delta=norm(total-exp);state="BALANCED" if abs(delta)<=tol else "MISMATCH"
            out.append({**dict(zip(names,z["group"])),"row_count":z["row_count"],"observed":z["observed"],"missing":z["missing"],"nulls":z["nulls"],"observed_sum":total,"expected":exp,"delta":delta,"status":state})
        return {"balanced":bool(out) and all(r["status"]=="BALANCED" for r in out),"group_columns":dict(zip(names,g)),"rows":out}
    if route=="data.normalize_text_columns":
        table=rows(a["rows"]);rulebook=a["text_rules"]
        require(isinstance(rulebook,dict) and 1<=len(rulebook)<=64,"Invalid text rules")
        allowed=("trim_ascii","collapse_ascii_whitespace","lower_ascii","upper_ascii")
        for c,ops in rulebook.items():
            name(c);require(isinstance(ops,list) and 1<=len(ops)<=4 and all(type(x) is str and x in allowed for x in ops) and len(set(ops))==len(ops) and not ("lower_ascii" in ops and "upper_ascii" in ops),"Invalid ordered text rule")
        out=[dict(r) for r in table];stats=[]
        for c,ops in sorted(rulebook.items()):
            observed=missing=nulls=changed=0
            for i,r in enumerate(table):
                if c not in r:missing+=1;continue
                if r[c] is None:nulls+=1;continue
                require(type(r[c]) is str,"Text normalization does not cast nonstrings")
                old=r[c];v=old;observed+=1
                for op in ops:
                    if op=="trim_ascii":v=v.strip(" \t\r\n\v\f")
                    elif op=="collapse_ascii_whitespace":v=re.sub(r"[ \t\r\n\v\f]+"," ",v)
                    elif op=="lower_ascii":v=v.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ","abcdefghijklmnopqrstuvwxyz"))
                    else:v=v.translate(str.maketrans("abcdefghijklmnopqrstuvwxyz","ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
                changed+=v!=old;out[i][c]=v
            stats.append({"column":c,"observed":observed,"missing":missing,"nulls":nulls,"changed":changed})
        return {"rows":out,"columns":stats}
    if route=="data.dedupe_latest":
        table=rows(a["rows"]);keys=cols(a["keys"]);revision=name(a["order"])
        require(revision not in keys,"Revision overlaps key")
        by_group={};issues=[];accepted_indices=[];superseded=[]
        for i,r in enumerate(table):
            k,err=tuplekey(r,keys)
            if err:issues.append({"row":i,"reason":"KEY_"+err});continue
            by_group.setdefault(k,[]).append(i)
        for ids in by_group.values():
            if any(revision not in table[i] or table[i][revision] is None or kind(table[i][revision]) not in ("integer","number") for i in ids):
                issues.extend({"row":i,"reason":"ORDER_UNDEFINED"} for i in ids);continue
            m=max(table[i][revision] for i in ids);winners=[i for i in ids if table[i][revision]==m]
            if len(winners)!=1:issues.extend({"row":i,"reason":"AMBIGUOUS_LATEST"} for i in ids);continue
            winner=winners[0];accepted_indices.append(winner);superseded.extend(i for i in ids if i!=winner)
        accepted_indices.sort();superseded.sort();issues.sort(key=lambda q:q["row"])
        return {"rows":[table[i] for i in accepted_indices],"accepted_indices":accepted_indices,"superseded_indices":superseded,"issues":issues,"row_count":len(table),"resolved_count":len(accepted_indices)}
    if route=="data.conditional_required":
        table=rows(a["rows"]);selector=name(a["selector"]);target=a["match"];kind(target);required=cols(a["columns"])
        require(selector not in required,"Selector overlaps required fields")
        issues=[];accepted=[];matched=[];skipped=[]
        for i,r in enumerate(table):
            if selector not in r:
                issues.append({"row":i,"column":selector,"reason":"SELECTOR_MISSING"});require(len(issues)<=2000,"Conditional report exceeds limit");continue
            if not equal(r[selector],target):
                skipped.append(i);accepted.append(i);continue
            matched.append(i);bad=False
            for c in required:
                reason="MISSING" if c not in r else "NULL" if r[c] is None else None
                if reason:
                    issues.append({"row":i,"column":c,"reason":reason});bad=True
                    require(len(issues)<=2000,"Conditional report exceeds limit")
            if not bad:accepted.append(i)
        return {"valid":not issues,"row_count":len(table),"matched_indices":matched,"skipped_indices":skipped,"accepted_rows":[table[i] for i in accepted],"accepted_indices":accepted,"issues":issues}
    if route=="data.field_compare":
        table=rows(a["rows"]);left=name(a["left_column"]);right=name(a["right_column"]);op=a["comparison"];tol=a["tolerance"]
        require(left!=right and op in ("equal","less_equal","greater_equal") and kind(tol) in ("integer","number") and tol>=0,"Invalid comparison")
        issues=[];accepted=[]
        for i,r in enumerate(table):
            bad=False
            for c in (left,right):
                reason="MISSING" if c not in r else "NULL" if r[c] is None else "TYPE" if kind(r[c]) not in ("integer","number") else None
                if reason:issues.append({"row":i,"column":c,"reason":reason});bad=True
            if bad:continue
            x,y=r[left],r[right]
            ok=abs(x-y)<=tol if op=="equal" else x-y<=tol if op=="less_equal" else y-x<=tol
            if not ok:issues.append({"row":i,"column":left,"reason":"COMPARISON_FAILED"})
            else:accepted.append(i)
        return {"valid":not issues,"row_count":len(table),"accepted_indices":accepted,"accepted_rows":[table[i] for i in accepted],"issues":issues}
    if route=="data.explode_delimited":
        table=rows(a["rows"]);v=name(a["value"]);dest=name(a["destination"]);sep=a["delimiter"]
        require(type(sep) is str and 1<=len(sep)<=8 and kind(sep)=="string","Invalid literal delimiter")
        require(v!=dest and all(dest not in r for r in table),"Destination field already exists")
        out=[];lineage=[];missing=nulls=empty=0
        for i,r in enumerate(table):
            if v not in r:
                missing+=1;out.append(dict(r));lineage.append({"row":i,"token":None,"state":"MISSING"})
            elif r[v] is None:
                nulls+=1;out.append({**r,dest:None});lineage.append({"row":i,"token":None,"state":"NULL"})
            else:
                require(type(r[v]) is str,"Delimited value must be string")
                parts=r[v].split(sep)
                require(len(out)+len(parts)<=1000,"Delimited expansion exceeds row limit")
                for j,t in enumerate(parts):
                    empty+=t=="";out.append({**r,dest:t});lineage.append({"row":i,"token":j,"state":"VALUE"})
            require(len(out)<=1000,"Delimited expansion exceeds row limit")
        rows(out)
        return {"rows":out,"lineage":lineage,"input_rows":len(table),"output_rows":len(out),"missing_rows":missing,"null_rows":nulls,"empty_tokens":empty}
    if route=="data.group_concat_distinct":
        table=rows(a["rows"]);g=cols(a["group_keys"]);v=name(a["value"]);sep=a["delimiter"]
        require(type(sep) is str and 1<=len(sep)<=8 and kind(sep)=="string","Invalid literal delimiter")
        require(len(g)<=16 and v not in g,"Invalid grouped concatenation columns")
        groups={}
        for r in table:
            k=temporal_group(r,g)
            if k not in groups:groups[k]={"group":[r[c] for c in g],"seen":{},"observed":0,"missing":0,"nulls":0}
            z=groups[k]
            if v not in r:z["missing"]+=1
            elif r[v] is None:z["nulls"]+=1
            else:
                t=r[v]
                require(type(t) is str and sep not in t,"Value must be string without delimiter")
                z["observed"]+=1
                z["seen"].setdefault(t,None)
        names=["group_"+str(i+1) for i in range(len(g))];out=[]
        for z in groups.values():
            text=sep.join(z["seen"]) if z["seen"] else None
            if text is not None:kind(text)
            n=len(z["seen"]);out.append({**dict(zip(names,z["group"])),"text":text,"distinct":n,"observed":z["observed"],"duplicates":z["observed"]-n,"missing":z["missing"],"nulls":z["nulls"]})
        return {"group_columns":dict(zip(names,g)),"rows":out}
    raise Refused("Unknown structured-data route")

def routes():
    scalar={"type":["null","boolean","number","string"]}
    array={"type":"array","maxItems":1000,"items":{"type":"object","maxProperties":64,"additionalProperties":scalar}}
    column={"type":"string","minLength":1,"maxLength":100}
    props={"rows":array,"left":array,"right":array,"key":column,"columns":{"type":"array","minItems":1,"maxItems":64,"uniqueItems":True,"items":column},"group":column,"value":column,"allow_extra":{"type":"boolean"},
           "types":{"type":"object","minProperties":1,"maxProperties":64,"additionalProperties":{"enum":list(TYPES)}},"schema":{"type":"object","minProperties":1,"maxProperties":64,"additionalProperties":{"type":"object","properties":{"type":{"enum":list(TYPES)},"required":{"type":"boolean"},"nullable":{"type":"boolean"}},"required":["type","required","nullable"],"additionalProperties":False}}}
    for k in ("keys","child_keys","parent_keys","determinants","dependents","group_keys"):props[k]=props["columns"]
    for k in ("child","parent"):props[k]=array
    for k in ("writer","reader"):props[k]=props["schema"]
    for k in ("writer_allow_extra","reader_allow_extra"):props[k]={"type":"boolean"}
    for k in ("start","end","left_time","right_time","order"):props[k]=column
    props["tolerance"]={"type":"number","minimum":0,"maximum":1e12}
    props["offset"]={"type":"integer","minimum":1,"maximum":1000}
    props["row_count"]={"type":"integer","minimum":0,"maximum":1000}
    column_table={"type":"array","minItems":1,"maxItems":64,"items":{"type":"object","properties":{"name":column,"values":{"type":"array","maxItems":1000,"items":scalar},"missing_indices":{"type":"array","maxItems":1000,"uniqueItems":True,"items":{"type":"integer","minimum":0,"maximum":999}}},"required":["name","values","missing_indices"],"additionalProperties":False}}
    for k in ("source_columns","left_keys","right_keys"):props[k]=props["columns"]
    props["descending"]={"type":"boolean"};props["fill_null"]={"type":"boolean"}
    props["max_age"]=props["tolerance"];props["max_gap"]=props["tolerance"]
    props["weight"]=column;props["k"]={"type":"integer","minimum":1,"maximum":100};props["include_ties"]={"type":"boolean"}
    props["tables"]={"type":"array","minItems":1,"maxItems":16,"items":array};props["strict"]={"type":"boolean"}
    props["top_limit"]={"type":"integer","minimum":1,"maximum":20};props["window"]=props["tolerance"]
    props["value_columns"]=props["columns"];props["boundaries"]={"type":"array","minItems":1,"maxItems":64,"items":{"type":"number","minimum":-1e12,"maximum":1e12}}
    props["row"]=column;props["column"]=column;props["allow_null"]={"type":"boolean"}
    props["destination"]=column
    props["pair_budget"]={"type":"integer","minimum":0,"maximum":2000000}
    props["mapping"]={"type":"object","minProperties":1,"maxProperties":64,"additionalProperties":column}
    row_nullable={"anyOf":[array["items"],{"type":"null"}]}
    props["changes"]={"type":"array","maxItems":256,"items":{"type":"object","properties":{"before":row_nullable,"after":row_nullable},"additionalProperties":False,"required":["before","after"]}}
    props["rules"]={"type":"array","minItems":1,"maxItems":256,"items":{"type":"object","properties":{"column":column,"from":scalar,"to":scalar},"required":["column","from","to"],"additionalProperties":False}}
    props["domains"]={"type":"object","minProperties":1,"maxProperties":64,"additionalProperties":{"type":"array","minItems":1,"maxItems":256,"items":scalar}}
    props["allow_missing"]={"type":"boolean"}
    props["left_column"]=column;props["right_column"]=column
    props["operation"]={"enum":["add","subtract","multiply","divide"]}
    props["expected_rows"]=array;props["expected_value"]=column
    props["bounds"]={"type":"object","minProperties":1,"maxProperties":64,"additionalProperties":{"type":"object","properties":{"min":{"type":"number"},"max":{"type":"number"},"allow_missing":{"type":"boolean"},"allow_null":{"type":"boolean"}},"required":["min","max","allow_missing","allow_null"],"additionalProperties":False}}
    props["text_rules"]={"type":"object","minProperties":1,"maxProperties":64,"additionalProperties":{"type":"array","minItems":1,"maxItems":4,"uniqueItems":True,"items":{"enum":["trim_ascii","collapse_ascii_whitespace","lower_ascii","upper_ascii"]}}}
    props["selector"]=column;props["match"]=scalar;props["comparison"]={"enum":["equal","less_equal","greater_equal"]}
    props["delimiter"]={"type":"string","minLength":1,"maxLength":8}
    def validate(a,r):
        result=compute(r,a)
        require(len(canonical(result))<=1000000,"Result exceeds bound")
        return a
    return {r:Route(d,"local Python standard library","local_compute",lambda a,http,r=r:compute(r,a),lambda a,r=r:validate(a,r),input_schema={"type":"object","properties":{k:(column_table if r=="data.decolumnarize" and k=="columns" else props[k]) for k in REQUIRED[r]},"required":REQUIRED[r],"additionalProperties":False}) for r,d in DESCRIPTIONS.items()}
