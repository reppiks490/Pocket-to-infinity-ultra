"""Deterministic English discovery for trusted Pocket descriptors.

The index is ephemeral. Queries are never persisted. Results are candidates for
inspection, not a dispatch decision. No examples or values are manufactured.
"""
from collections import Counter
from math import log
import re
import unicodedata

# Entries common to almost every Pocket descriptor should never win on their own.
_NOISE = frozenset("""
a about an and any are as at be by can could do does for from get give has have
i if in into is it its let local me my need of on one or out our please
should supplied that the their then these this to tool tools use using want
what when where which with would you your us how help like take tell find
pocket native ultra return without bounded explicit literal caller exact available
installed supported small data basic some latest two three four look up also each
""".split())
_ACTION = frozenset("""
read convert make write create produce generate compare open calculate build show compute count inspect
extract parse render print validate check list verify report estimate run summarize
export analyze design view audit file value output input text table plot
""".split())
# Family-level aliases, deliberately independent of any route ID.
_LEXICON = """
spreadsheet excel xlsx workbook
powerpoint pptx presentation slides
docx word
mailing address labels
vcard contacts vcf
pptx slide deck
excel sheet
deck flashcard cards
delimited tsv csv
structured schema
jsonl ndjson
subtitle caption srt
extract read import parse decode open
make build create export generate write produce render
verify validate audit check
flashcards flashcard
weekly recurrence recurring
timezone zones
workday business
shift offset
availability free windows gaps
summarize summary grouped aggregate
join lookup
missing null
similarity matching
translation gettext xliff
bibtex citation bibliography
quotation quotes quote
paragraph passage
verification verify
heading outline
python module
forecast prediction predictive
metric accuracy error
mae rmse wape point
calibrated calibration reliability
average mean
probability calibration reliability
validation evaluate scoring
fairness fair
ranking rank
uncertainty interval
matrix matrices
heterogeneity pooled pooling synthesis
derivative differentiation
integral quadrature integrate
stationary extrema turning
solver root solve
path trajectory
supplier vendor
warehouse stock inventory
route fleet vehicle
cost price
draw drawing
picture image png
graph chart plot
difference compare diff
"""
_PHRASES = {
    "root mean square": "rmse",
    "mean squared error": "rmse",
    "mean absolute error": "mae",
    "time zone": "timezone",
    "working days": "workday",
    "critical path": "critical_path",
    "line by line": "diff",
    "open slots": "free windows",
    "spare time": "free windows",
    "wide to long": "unpivot",
    "pivot table": "pivot",
    "confidence interval": "interval",
    "standard error": "se",
    "rate of change": "derivative",
    "area under": "integrate",
    "change point": "segments",
    "best fit": "regression",
    "plain text": "text",
    "change log": "diff",
    "key value": "object",
    "source code": "code",
    "fill in the blank": "cloze",
    "line separated": "jsonl",
    "comma separated": "csv",
    "tab separated": "tsv",
    "per day": "daily",
    "calendar invite": "ics event",
    "standard deviation": "variance",
    "days after": "offset",
    "days later": "offset",
    "days earlier": "offset",
    "days before": "offset",
    "open tasks": "task",
    "time slots": "windows",
    "line plot": "chart",
    "slide show": "slides",
    "pixel differences": "png compare",
    "lossless audio": "pcm",
    "color scheme": "palette",
    "colour scheme": "palette",
}
_ACTION_READ = frozenset("read extract import parse decode open inspect load".split())
_ACTION_MAKE = frozenset("make build create export generate write produce render".split())
# Use directional cues for reading vs producing a format. These are hints,
# never permission checks or a substitute for host-side capability gating.
_EXTERNAL = re.compile(
    r"^(?:please )?(?:book (?:me|a|the|an|my) |call |email |send |upload |"
    r"transfer money |pay |renew |buy |publish |delete |post to |place an order )"
)
_CAMEL = re.compile(r"(?<=[a-z])(?=[A-Z])")
_SPLIT = re.compile(r"[^\W_]+", re.UNICODE)


def _terms(text):
    s = _CAMEL.sub(" ", unicodedata.normalize("NFKC", text))
    return [t for t in _SPLIT.findall(s.casefold()) if len(t) >= 2 and len(t) <= 64
            and not t.isdecimal()]


def _stem(t):
    if len(t) > 4 and t.endswith("ies"):
        return t[:-3]+"y"
    if len(t) > 3 and t.endswith("s") and not t.endswith(("ss","us","is")):
        return t[:-1]
    return t


def _keys(s):
    return {_stem(t) for t in _terms(s) if t not in _NOISE}


_ALIASES = {}
for _line in _LEXICON.splitlines():
    _family = {_stem(t) for t in _line.split()}
    for _token in _family:
        _ALIASES.setdefault(_token, set()).update(_family-{_token})


def _near(short, long):
    """One character edit including adjacent transposition."""
    if abs(len(short)-len(long)) > 1:
        return False
    if len(short)>len(long):
        short,long = long,short
    for i,(a,b) in enumerate(zip(short,long)):
        if a!=b:
            if len(short)!=len(long):
                return short[i:]==long[i+1:]
            if short[i+1:]==long[i+1:]:
                return True
            return short[i:i+2][::-1]==long[i:i+2] and short[i+2:]==long[i+2:]
    return len(short)!=len(long)


def _index(entries):
    docs, df = [], Counter()
    for item in entries:
        route = item["route"]
        name = _keys(route)
        body = _keys(item["description"][:1024])
        fields = _keys(" ".join(item.get("inputs") or {})[:1024])
        result = _keys(" ".join(item.get("outputs") or {})[:1024])
        terms = name | body | fields | result
        df.update(terms)
        docs.append((item, name, fields, terms))
    return docs, df


def _query(query, df):
    text = ' '.join(_terms(query))
    primary = _keys(query)
    hints = set()
    for phrase, hint in _PHRASES.items():
        if ' '+phrase+' ' in ' '+text+' ':
            hints.update(_keys(hint))
    # Unambiguous corrections only. Disable expansion on unknown short tokens.
    corrections = {}
    for word in sorted(primary - df.keys())[:12]:
        if 5 <= len(word) <= 30 and word.isascii() and word.isalpha():
            candidates = []
            for term in df:
                if _near(word,term):
                    candidates.append(term)
                    if len(candidates)>1:
                        break
            if len(candidates)==1:
                corrections[word]=candidates[0]
    return primary, hints, corrections


def search(entries, query, limit=8):
    """Find candidate routes. Do not auto-execute even the first match.

    Exact identifiers override ranking. Partial intent returns candidate(s)
    with a compact contract. Blank or malformed requests fail closed. Unknown
    subjects and generic requests such as 'please do it' return no matches.
    """
    if type(query) is not str or not query.strip() or len(query)>512 or any(
            0xD800<=ord(c)<=0xDFFF for c in query):
        raise ValueError("expected a nonempty query up to 512 characters")
    if type(limit) is not int or not 1<=limit<=30:
        raise ValueError("limit must be 1 to 30")
    if len(entries)>5000:
        raise ValueError("too many entries")
    query = query.strip()
    if _EXTERNAL.match(query.casefold()) and not any(
            e["route"].casefold()==query.casefold() for e in entries):
        return []
    verb=next((word for word in _terms(query) if word in _ACTION_MAKE|_ACTION_READ),None)
    docs, df = _index(entries)
    primary,hints,corrections = _query(query,df)
    weights = {key: 1+log((1+len(docs))/(1+n)) for key,n in df.items()}
    by_query = {}
    for key in sorted(primary):
        options = {t:0.46 for t in _ALIASES.get(key,()) if t in df}
        if key in corrections:
            options[corrections[key]]=0.79
        if key in df:
            options[key]=1.
        if options:
            by_query[key]=options
    results = []
    for item,name,fields,terms in docs:
        route = item["route"]
        score = 0.
        exact = route.casefold()==query.casefold()
        reasons = []
        anchors = set()
        if exact:
            score=100000.
            reasons.append((score,"exact identifier"))
        else:
            used = set()
            for key,options in by_query.items():
                matches = terms.intersection(options)
                if not matches:
                    continue
                def rank(word):
                    field = 1.8 if word in name else 1.25 if word in fields else 1.
                    return (options[word]*weights[word]*field,word)
                val,hit = max(map(rank,matches))
                if hit in used:
                    continue
                used.add(hit)
                if key in _ACTION:
                    val*=0.60
                elif hit not in _ACTION and (hit in primary or hit in name or
                                             hit in fields or key in corrections):
                    anchors.add(key)
                score+=val
                comment = hit if key==hit else f"{key}→{hit}"
                reasons.append((val,comment))
            for hit in sorted(hints & terms):
                boost=weights[hit]*(1.5 if hit in name else .9)
                score+=boost
                reasons.append((boost,"phrase→"+hit))
                if hit not in _ACTION:
                    anchors.add(hit)
            if not anchors:
                continue
            # Route names and initial verbs convey more reliable direction
            # than incidental mentions elsewhere, e.g. in a list of warnings.
            actions=name|set(_terms(item["description"][:96])[:2])
            reads=bool(actions&_ACTION_READ)
            makes=bool(actions&_ACTION_MAKE)
            if reads!=makes and verb:
                agrees=(verb in _ACTION_READ)==reads
                score*=1.18 if agrees else .40
                if agrees:
                    reasons.append((.1,"direction:read" if reads else "direction:create"))
            score*=1+0.12*min(5,max(0,len(used)-1))
            if not item["available"]:
                score*=0.8
        why = ", ".join(reason for _,reason in sorted(reasons,reverse=True)[:4])
        if not item["available"]:
            why+=" (unavailable)"
        result=dict(route=route,score=round(score,4),explanation=why,
                    available=item["available"],inputs=dict(item.get("inputs") or {}),
                    outputs=dict(item.get("outputs") or {}))
        results.append(result)
    return sorted(results,key=lambda r:(-r["score"],r["route"]))[:limit]
