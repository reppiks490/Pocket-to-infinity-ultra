"""Local, stateless retrieval over caller-supplied texts. No links are followed.

Citations always use the source name, one-based line, and verbatim text of
that line, excluding its CR, LF or CRLF terminator. Scores rank lexical
evidence only. They do not establish truth or source independence.
"""
from collections import Counter
import math
import re
import unicodedata

from pocket_executor import Refused, Route, fields

DESCRIPTIONS = {
    "docs.search": "Rank supplied passages with BM25 and return line citations, matched terms and query gaps.",
    "docs.digest": "Build a diverse extractive digest with source-aware marginal relevance and exact line citations.",
    "docs.measurements": "Compare labelled numeric statements across sources with exact decimal unit conversions and conflict checks.",
    "docs.duplicates": "Detect near-duplicate sources by token shingle overlap before counting evidence independently.",
    "docs.concordance": "Locate literal case-sensitive phrases in context with line citations and Unicode character offsets.",
    "docs.coverage": "Map research questions to sources with complete or partial term coverage and list evidence gaps.",
    "docs.verify_quotes": "Verify exact quotations against their cited source lines and locate moved passages.",
}
_PARAMS = {
    "docs.search": (("query",), ("limit",)),
    "docs.digest": (("query",), ("limit",)),
    "docs.measurements": (("field",), ()),
    "docs.duplicates": ((), ("threshold",)),
    "docs.concordance": (("query",), ("limit",)),
    "docs.coverage": (("questions",), ()),
    "docs.verify_quotes": (("quotes",), ()),
}
_STOP = set("a an the who what which when where why how is are was were did does do has have in on of at to for and by with".split())
_INVALID = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069\ufeff]")
_LINES = re.compile(r"\r\n?|\n")
_SCOPE = "SUPPLIED_TEXT_ONLY"


def _require(ok, reason):
    if not ok:
        raise Refused(reason)


def _text(s, maximum, multiline=False):
    _require(type(s) is str and 1 <= len(s) <= maximum and s.strip() and not _INVALID.search(s),
             "Expected bounded nonempty plain text")
    _require(multiline or not _LINES.search(s), "Expected a single line")
    return s


def _array(value, low, high):
    _require(type(value) is list and low <= len(value) <= high, "Invalid list length")
    return value


def _integer(value, maximum):
    _require(type(value) in (int, float) and 1 <= value <= maximum and int(value) == value,
             "Expected a positive bounded integer")
    return int(value)


def _tokens(text):
    # Keep combining marks attached to their words, including non-Latin scripts.
    folded = unicodedata.normalize("NFC", text).lower()
    return "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in folded).split()


def _terms(query):
    words = list(dict.fromkeys(_tokens(query)))
    specific = [w for w in words if w not in _STOP]
    return specific or words


def _query(query):
    _text(query, 160)
    _require(1 <= len(_terms(query)) <= 24, "Supply 1 to 24 distinct search terms")
    return query


def normalize(route, args):
    _require(route in _PARAMS, "Unknown document operation")
    required, optional = _PARAMS[route]
    data = fields(args, ("documents", *required), optional)
    names = set()
    documents = []
    total_lines = 0
    for item in _array(data["documents"], 2 if route == "docs.duplicates" else 1, 32):
        fields(item, ("name", "text"))
        name, text = _text(item["name"], 80), _text(item["text"], 16000, True)
        normalized = unicodedata.normalize("NFC", name).lower()
        _require(name.strip() == name and normalized not in names, "Use distinct trimmed source names")
        names.add(normalized)
        lines = _LINES.split(text)
        total_lines += len(lines)
        _require(total_lines <= 1024 and all(len(line) <= 2048 for line in lines),
                 "Split the input into at most 1024 lines of 2048 characters each")
        documents.append({"name": name, "text": text})
    out = {"documents": documents}
    if "query" in required:
        out["query"] = _text(data["query"], 160) if route == "docs.concordance" else _query(data["query"])
    if "limit" in optional:
        out["limit"] = _integer(data.get("limit", 5), 20)
    if "field" in required:
        field = _text(data["field"], 80)
        _require(field.strip() == field and ":" not in field, "Supply a label without a colon")
        out["field"] = field
    if "threshold" in optional:
        threshold = data.get("threshold", 0.8)
        _require(type(threshold) in (int, float) and .1 <= threshold <= 1, "Threshold must be between 0.1 and 1")
        out["threshold"] = threshold
    if "questions" in required:
        out["questions"] = [_query(q) for q in _array(data["questions"], 1, 12)]
    if "quotes" in required:
        out["quotes"] = []
        for quote in _array(data["quotes"], 0, 64):
            fields(quote, ("source", "line", "quote"))
            out["quotes"].append({"source": _text(quote["source"], 80), "line": _integer(quote["line"], 1024),
                                  "quote": _text(quote["quote"], 2048)})
    return out


def _citations(documents):
    return [{"source": doc["name"], "line": line, "quote": quote}
            for doc in documents for line, quote in enumerate(_LINES.split(doc["text"]), 1)
            if quote.strip()]


def _rounded(value):
    return math.floor(value * 1_000_000 + .5) / 1_000_000


def _jaccard(left, right):
    common = len(left & right)
    return common / (len(left) + len(right) - common)


def _rank(a, citations, diverse):
    terms = _terms(a["query"])
    corpus = [(ref, words) for ref in citations if (words := _tokens(ref["quote"]))]
    n = len(corpus)
    average = sum(len(words) for _, words in corpus) / max(1, n)
    frequencies = Counter(t for _, words in corpus for t in set(words))
    idf = {term: math.log(1 + (n - frequencies[term] + .5) / (frequencies[term] + .5))
           for term in terms}
    # BM25 k1=1.2, b=.75. Input order breaks ties in both runtimes.
    candidates = []
    seen = set()
    for ref, words in corpus:
        counts = Counter(words)
        matched = [t for t in terms if counts[t]]
        # Token equality loses signs, punctuation and unit capitalization.
        # Suppress only repeated quotations, never opposing signed values.
        key = unicodedata.normalize("NFC", ref["quote"].strip())
        if not matched or diverse and key in seen:
            continue
        seen.add(key)
        k = 1.2 * (.25 + .75 * len(words) / average)
        score = sum(idf[t] * 2.2 * counts[t] / (counts[t] + k) for t in matched)
        candidates.append((dict(ref, matched=matched, score=_rounded(score)), set(words), ref))
    candidates.sort(key=lambda row: -row[0]["score"])
    hits, quotes, chosen, sources = [], [], [], set()
    while candidates and len(hits) < a["limit"]:
        index = 0
        if diverse and hits:
            # Reward relevant passages from sources not yet seen. Penalize
            # the maximum overlap with any previously selected passage.
            def utility(i):
                row, words, _ = candidates[i]
                overlap = max(_jaccard(words, previous) for previous in chosen)
                return _rounded(.65 * row["score"] / hits[0]["score"]
                                + .1 * (row["source"] not in sources) - .25 * overlap)
            index = max(range(len(candidates)), key=utility)
        row, words, ref = candidates.pop(index)
        hits.append(row)
        quotes.append(ref)
        chosen.append(words)
        sources.add(row["source"])
    result = {"quotes": quotes, "missing_terms": [t for t in terms if not any(t in w for w in chosen)]}
    if diverse:
        result.update(passages=hits, digest="\n".join(f'{q["source"]} (line {q["line"]}) — {q["quote"]}' for q in quotes))
    else:
        result.update(hits=hits)
    return result


def _duplicates(a):
    corpus = []
    pairs = []
    ignored = []
    for doc in a["documents"]:
        words = _tokens(doc["text"])
        if not words:
            ignored.append(doc["name"])
            continue
        shingles = {tuple(words[i:i + 3]) for i in range(max(1, len(words) - 2))}
        for other, prior, other_text in corpus:
            similarity = _jaccard(prior, shingles)
            if similarity >= a["threshold"]:
                pairs.append({"left": other, "right": doc["name"], "similarity": _rounded(similarity),
                              "identical_text": doc["text"] == other_text})
        corpus.append((doc["name"], shingles, doc["text"]))
    return {"pairs": sorted(pairs, key=lambda item: -item["similarity"]), "ignored_sources": ignored,
            "threshold": a["threshold"], "method": "TOKEN_TRIGRAM_JACCARD"}


def _concordance(a, citations):
    matches = []
    count = 0
    query = a["query"]
    for ref in citations:
        offset = 0
        quote = ref["quote"]
        while (pos := quote.find(query, offset)) != -1:
            count += 1
            if len(matches) < a["limit"]:
                matches.append(dict(ref, start=pos, end=pos + len(query)))
            offset = pos + 1  # Count overlapping matches too.
    return {"matches": matches, "total": count, "truncated": count > len(matches),
            "offsets": "ZERO_BASED_UNICODE_CODE_POINTS_END_EXCLUSIVE"}


def _coverage(a, citations):
    corpus = [(ref, set(_tokens(ref["quote"]))) for ref in citations]
    rows, uncovered = [], []
    for question in a["questions"]:
        terms = _terms(question)
        best = {}
        for ref, words in corpus:
            matched = [t for t in terms if t in words]
            if matched and len(matched) > len(best.get(ref["source"], {}).get("matched", [])):
                best[ref["source"]] = {"source": ref["source"], "line": ref["line"], "matched": matched}
        complete = any(len(hit["matched"]) == len(terms) for hit in best.values())
        if not complete:
            uncovered.append(question)
        rows.append({"question": question, "terms": terms, "complete_lexical_match": complete,
                     "evidence": list(best.values())})
    return {"rows": rows, "uncovered": uncovered, "criterion": "ALL_QUERY_TERMS_ON_ONE_LINE"}


def _verify(a):
    texts = {doc["name"]: _LINES.split(doc["text"]) for doc in a["documents"]}
    checks = []
    for q in a["quotes"]:
        lines = texts.get(q["source"])
        matches = [] if lines is None else [i for i, s in enumerate(lines, 1) if s == q["quote"]]
        status = ("UNKNOWN_SOURCE" if lines is None else "MATCH" if q["line"] in matches
                  else "WRONG_LINE" if matches else "QUOTE_ABSENT")
        checks.append({"source": q["source"], "line": q["line"], "status": status,
                       "matching_lines": matches[:10], "match_count": len(matches)})
    return {"checks": checks, "valid": bool(checks) and all(row["status"] == "MATCH" for row in checks)}


# Each (unit, multiplier) maps to an exact count of millionths of a base unit.
# Case-sensitive SI symbols avoid conflating milliseconds with megaseconds.
_UNITS = {
    "": ("", 1_000_000), "%": ("%", 1_000_000),
    "um": ("m", 1), "µm": ("m", 1), "mm": ("m", 1000), "cm": ("m", 10000),
    "m": ("m", 1_000_000), "km": ("m", 1_000_000_000),
    "mg": ("kg", 1), "g": ("kg", 1000), "kg": ("kg", 1_000_000),
    "us": ("s", 1), "µs": ("s", 1), "ms": ("s", 1000), "s": ("s", 1_000_000),
    "min": ("s", 60_000_000), "h": ("s", 3_600_000_000),
    "mL": ("L", 1000), "L": ("L", 1_000_000),
    "W": ("W", 1_000_000), "kW": ("W", 1_000_000_000),
    "Wh": ("Wh", 1_000_000), "kWh": ("Wh", 1_000_000_000),
    "Pa": ("Pa", 1_000_000), "kPa": ("Pa", 1_000_000_000),
}
_DECIMAL = re.compile(r"([+-]?)([0-9]{1,15})(?:\.([0-9]{1,9}))?[ \t]*([a-zA-Zµ%]{0,10})")


def _converted(value):
    parsed = _DECIMAL.fullmatch(value)
    if not parsed or parsed[4] not in _UNITS:
        return None
    unit, multiplier = _UNITS[parsed[4]]
    fraction = parsed[3] or ""
    magnitude = int(parsed[2] + fraction) * multiplier
    places = 6 + len(fraction)
    digits = str(magnitude).zfill(places + 1)
    number = (digits[:-places] + "." + digits[-places:]).rstrip("0").rstrip(".")
    return {"value": ("-" if parsed[1] == "-" and magnitude else "") + number, "unit": unit}


def _measurements(a, citations):
    observations, seen, groups = [], set(), {}
    unparsed = False
    for ref in citations:
        name, separator, value = ref["quote"].partition(":")
        if not separator or name.strip().lower() != a["field"].lower():
            continue
        seen.add(ref["source"])
        normalized = _converted(value.strip())
        if normalized is None:
            unparsed = True
        else:
            groups.setdefault(normalized["unit"], set()).add(normalized["value"])
        observations.append(dict(ref, normalized=normalized))
    missing = [doc["name"] for doc in a["documents"] if doc["name"] not in seen]
    if any(len(values) > 1 for values in groups.values()):
        status = "CONFLICT"
    elif unparsed or len(groups) > 1:
        status = "INCOMPARABLE"
    elif len(seen) < 2 or missing:
        status = "INSUFFICIENT"
    else:
        status = "AGREEMENT"
    return {"field": a["field"], "status": status, "observations": observations,
            "missing_sources": missing, "unparsed": unparsed, "mixed_units": len(groups) > 1}


def compute(route, a):
    if route == "docs.verify_quotes":
        result = _verify(a)
    elif route == "docs.duplicates":
        result = _duplicates(a)
    elif route == "docs.measurements":
        result = _measurements(a, _citations(a["documents"]))
    elif route == "docs.concordance":
        result = _concordance(a, _citations(a["documents"]))
    elif route == "docs.coverage":
        result = _coverage(a, _citations(a["documents"]))
    else:
        result = _rank(a, _citations(a["documents"]), route == "docs.digest")
    return {"scope": _SCOPE, **result}


def schema(route):
    def string(n):
        return {"type": "string", "minLength": 1, "maxLength": n}

    def array(item, low, high):
        return {"type": "array", "items": item, "minItems": low, "maxItems": high}

    def obj(props, required=None):
        return {"type": "object", "properties": props, "additionalProperties": False,
                "required": list(props) if required is None else required}

    quote = obj({"source": string(80), "line": {"type": "integer", "minimum": 1, "maximum": 1024},
                 "quote": string(2048)})
    options = {"query": string(160), "field": string(80), "questions": array(string(160), 1, 12),
               "quotes": array(quote, 0, 64), "threshold": {"type": "number", "minimum": .1, "maximum": 1},
               "limit": {"type": "integer", "minimum": 1, "maximum": 20}}
    required, optional = _PARAMS[route]
    properties = {"documents": array(obj({"name": string(80), "text": string(16000)}),
                                     2 if route == "docs.duplicates" else 1, 32)}
    properties.update({key: options[key] for key in (*required, *optional)})
    return obj(properties, ["documents", *required])


def routes():
    return {name: Route(description, "Pocket local document analysis", "local_compute",
                        lambda a, _http, route=name: compute(route, a),
                        lambda a, route=name: normalize(route, a), input_schema=schema(name))
            for name, description in DESCRIPTIONS.items()}
