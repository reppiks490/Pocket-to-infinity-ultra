"""Bounded, deterministic evidence retrieval over caller-supplied text only."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
import re
import unicodedata


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _fields(row, names):
    _check(type(row) is dict and row.keys() == set(names.split()), "Expected exact evidence fields")


def _text(value, size):
    _check(type(value) is str and 0 < len(value) <= size and value.strip(), "Invalid text length")
    value.encode("utf-8")
    return value


def _array(items, lo, hi):
    _check(type(items) is list and lo <= len(items) <= hi, "Invalid evidence list size")
    return items


def _int(x, lo, hi):
    _check(type(x) is int and lo <= x <= hi, "Integer outside evidence bounds")
    return x


def _number(x, lo, hi):
    _check(type(x) in (float, int) and lo <= x <= hi, "Number outside evidence bounds")
    return x


def _id(value):
    _check(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", _text(value, 64)), "Invalid document ID")
    return value


def _words(text, *, strict=False):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    words = re.findall(r"\w+", normalized)
    if strict:
        _check(all(len(w) <= 72 for w in words), "Query token too long")
    return [w for w in words if len(w) <= 72]


def _query(text):
    tokens = _words(_text(text, 512), strict=True)
    _check(1 <= len(tokens) <= 32, "Use 1–32 query tokens")
    return tokens


def _docs(items):
    docs = {}
    total = 0
    for item in _array(items, 1, 64):
        _fields(item, "id text")
        name = _id(item["id"])
        _check(name not in docs, "Duplicate document ID")
        text = _text(item["text"], 100_000)
        total += len(text)
        _check(total <= 200_000, "Document budget exceeded")
        docs[name] = (text, sha256(text.encode()).hexdigest())
    return docs


def _spans(text):
    # Sentence boundaries are heuristic. Overlap long sentences at hard cuts.
    start = 0
    for match in re.finditer(r"[\n\r]+|[.!?。！？]+|\Z", text):
        end = match.end()
        if end < len(text) and match[0][-1:] in (".", "!", "?") and not text[end].isspace():
            continue
        lo, hi = start, end
        start = end
        while lo < hi and text[lo].isspace():
            lo += 1
        while hi > lo and text[hi - 1].isspace():
            hi -= 1
        while lo < hi:
            yield lo, min(hi, lo + 720)
            if hi <= lo + 720:
                break
            lo += 624


def _key(hit):
    return hit["id"], hit["start"], hit["end"]


def _hits(items):
    seen = set()
    for h in _array(items, 0, 64):
        _fields(h, "id start end text score sha256")
        _id(h["id"])
        start = _int(h["start"], 0, 99_999)
        _int(h["end"], start + 1, min(start + 720, 100_000))
        _text(h["text"], 720)
        _check(re.fullmatch("[a-f0-9]{64}", _text(h["sha256"], 64)), "Invalid source digest")
        _number(h["score"], 0, 1_000_000)
        _check(_key(h) not in seen, "Duplicate passage")
        seen.add(_key(h))
    return items


def _render(hit):
    row = json.dumps([*_key(hit), hit["text"]], ensure_ascii=False, separators=(",", ":"))
    # Keep every record on one line even for consumers using str.splitlines().
    return row.translate({0x85: "\\u0085", 0x2028: "\\u2028", 0x2029: "\\u2029"}) + "\n"


def search(a):
    _fields(a, "documents query limit")
    docs = _docs(a["documents"])
    query = _query(a["query"])
    limit = _int(a["limit"], 1, 64)
    terms = list(dict.fromkeys(query))
    passages, freq = [], Counter()
    for name, (text, source) in sorted(docs.items()):
        for lo, hi in _spans(text):
            words = _words(text[lo:hi])
            if not words:
                continue
            counts = Counter(words)
            freq.update(counts.keys())
            passages.append((name, lo, hi, source, words, counts))
            _check(len(passages) <= 4096, "Too many passages")
    n = len(passages)
    avg = sum(len(p[4]) for p in passages) / max(1, n)
    hits = []
    for name, lo, hi, source, words, counts in passages:
        norm = 1.2 * (0.25 + 0.75 * len(words) / avg)
        score = sum(math.log((n + 1) / (freq[t] + 0.5)) * counts[t] * 2.2 / (counts[t] + norm)
                    for t in terms if counts[t])
        if score:
            if len(query) > 1 and (" " + " ".join(query) + " ") in (" " + " ".join(words) + " "):
                score *= 1.35
            hits.append(dict(id=name, start=lo, end=hi, text=docs[name][0][lo:hi],
                             sha256=source, score=round(score, 9)))
    hits.sort(key=lambda h: (-h["score"], _key(h)))
    return dict(hits=hits[:limit], terms=terms, candidates=n)


def fuse(a):
    _fields(a, "rankings limit")
    limit = _int(a["limit"], 1, 64)
    pooled, totals, digests = {}, Counter(), {}
    for ranking in _array(a["rankings"], 2, 8):
        for rank, h in enumerate(_hits(ranking), 1):
            key = _key(h)
            _check(digests.setdefault(h["id"], h["sha256"]) == h["sha256"], "Mixed document revisions")
            _check(pooled.setdefault(key, h)["text"] == h["text"], "Inconsistent passage text")
            totals[key] += 1 / (60 + rank)
    keys = sorted(pooled, key=lambda k: (-round(totals[k], 9), k))
    return dict(hits=[dict(pooled[k], score=round(totals[k], 9)) for k in keys[:limit]],
                unique=len(keys))


def diversify(a):
    _fields(a, "hits limit relevance")
    hits = _hits(a["hits"])
    limit = _int(a["limit"], 1, 64)
    weight = _number(a["relevance"], 0, 1)
    peak = max((h["score"] for h in hits), default=0) or 1
    words = [set(_words(h["text"])) for h in hits]
    remaining = set(range(len(hits)))
    selected, similarity = [], [0.0] * len(hits)
    while remaining and len(selected) < limit:
        def order(i):
            gain = weight * hits[i]["score"] / peak - (1 - weight) * similarity[i]
            return -gain, -hits[i]["score"], _key(hits[i])
        best = min(remaining, key=order)
        remaining.remove(best)
        selected.append(hits[best])
        for j in remaining:
            overlap = len(words[j] & words[best]) / max(1, len(words[j] | words[best]))
            similarity[j] = max(similarity[j], overlap)
    return dict(hits=selected, sources=sorted({h["id"] for h in selected}))


def pack(a):
    _fields(a, "hits budget")
    hits = _hits(a["hits"])
    budget = _int(a["budget"], 1, 16_384)
    costs = [len(_render(h)) for h in hits]
    # Objective in nanounits for reproducible ties. Descending capacity ensures 0/1 inclusion.
    states = {0: (0, 0)}
    for i, h in enumerate(hits):
        cost = costs[i]
        gain = round(h["score"] * 1_000_000_000)
        for used in sorted(states, reverse=True):
            if used + cost <= budget:
                score, mask = states[used]
                option = (score + gain, mask | (1 << (63 - i)))
                states[used + cost] = max(option, states.get(used + cost, (-1, 0)))
    used = max(states, key=lambda n: (states[n][0], -n))
    chosen = [h for i, h in enumerate(hits) if states[used][1] & (1 << (63 - i))]
    context = "".join(map(_render, chosen))
    return dict(hits=chosen, context=context, used=used, omitted=len(hits) - len(chosen))


def cover(a):
    _fields(a, "questions hits")
    hits = _hits(a["hits"])
    questions = _array(a["questions"], 1, 10)
    queries = [set(_query(q)) for q in questions]
    matches = [[] for _ in queries]
    states = {0: (0, 0, ())}
    goal = 0
    for i, h in enumerate(hits):
        mask, words = 0, set(_words(h["text"]))
        for j, terms in enumerate(queries):
            if terms <= words:
                matches[j].append(i)
                mask |= 1 << j
        goal |= mask
        cost = len(_render(h))
        for old, (count, size, chosen) in list(states.items()):
            option = (count + 1, size + cost, chosen + (i,))
            combined = old | mask
            if combined not in states or option < states[combined]:
                states[combined] = option
    return dict(hits=[hits[i] for i in states[goal][2]],
                matrix=[dict(question=q, indices=idx) for q, idx in zip(questions, matches)],
                missing=[q for q, idx in zip(questions, matches) if not idx])


def expand(a):
    _fields(a, "query hits limit")
    query = _query(a["query"])
    existing = set(query)
    limit = _int(a["limit"], 1, 8)
    weights, support = Counter(), Counter()
    for rank, h in enumerate(_hits(a["hits"]), 1):
        terms = Counter(_words(h["text"]))
        denom = math.sqrt(sum(terms.values())) * rank
        for t, count in terms.items():
            if t not in existing and len(t) >= 4 and t.isalpha():
                weights[t] += (1 + math.log(count)) / denom
                support[t] += 1
    additions = []
    new = a["query"]
    for t in sorted(weights, key=lambda t: (-support[t], -weights[t], t)):
        if len(additions) >= limit or len(query) + len(additions) >= 32:
            break
        if len(new) + 1 + len(t) <= 512:
            new += " " + t
            additions.append(dict(term=t, passages=support[t], score=round(weights[t], 9)))
    return dict(query=new, additions=additions)


def audit(a):
    _fields(a, "documents hits")
    docs = _docs(a["documents"])
    checks = []
    for h in _hits(a["hits"]):
        issues = []
        if h["id"] not in docs:
            issues.append("source_missing")
        else:
            text, source = docs[h["id"]]
            if h["sha256"] != source:
                issues.append("source_changed")
            if h["end"] > len(text) or h["text"] != text[h["start"]:h["end"]]:
                issues.append("quote_mismatch")
        checks.append(dict(id=h["id"], start=h["start"], end=h["end"], issues=issues))
    return dict(valid=bool(checks) and all(not c["issues"] for c in checks), checks=checks)


def _numbers(text):
    return set(re.findall(r"[+\-−]?\d+(?:[.,]\d+)*%?", text))


def ground(a):
    _fields(a, "documents hits claims")
    checks = audit(dict(documents=a["documents"], hits=a["hits"]))["checks"]
    result = []
    for i, claim in enumerate(_array(a["claims"], 1, 64)):
        _fields(claim, "text cite")
        text = _text(claim["text"], 720)
        indices = [_int(j, 0, len(checks) - 1) for j in _array(claim["cite"], 0, 8)]
        _check(len(set(indices)) == len(indices), "Duplicate citation")
        quotes = [a["hits"][j]["text"] for j in indices if not checks[j]["issues"]]
        body = "\n".join(quotes)
        terms = sorted(set(_words(text)) - set(_words(body)))
        numbers = sorted(_numbers(text) - _numbers(body))
        if not indices:
            status = "uncited"
        elif len(quotes) != len(indices):
            status = "invalid_source"
        elif text in quotes:
            status = "verbatim"
        elif numbers:
            status = "missing_number"
        elif terms:
            status = "missing_terms"
        else:
            status = "review"
        result.append(dict(claim=i, status=status, missing_terms=terms, missing_numbers=numbers))
    exact = sum(r["status"] == "verbatim" for r in result)
    return dict(checks=result, flagged=len(result) - exact, exact=exact)


def conflicts(a):
    _fields(a, "facts")
    grouped = defaultdict(lambda: defaultdict(set))
    for fact in _array(a["facts"], 1, 512):
        _fields(fact, "subject field as_of value unit source")
        key = tuple(" ".join(_text(fact[k], 100).split()) for k in ("subject", "field", "as_of", "unit"))
        value = fact["value"]
        if type(value) is str:
            _text(value, 160)
        else:
            _number(value, -1e15, 1e15)
        grouped[key][value].add(_id(fact["source"]))
    out = dict(conflicts=[], agreements=[], singletons=0)
    for (subject, field, when, unit), values in sorted(grouped.items()):
        rows = [dict(value=v, sources=sorted(s)) for v, s in values.items()]
        if len(rows) == 1 and len(rows[0]["sources"]) == 1:
            out["singletons"] += 1
        else:
            k = "conflicts" if len(rows) > 1 else "agreements"
            out[k].append(dict(subject=subject, field=field, as_of=when, unit=unit, alternatives=rows))
    return out


_DOCS = [dict(id="alpha", text="Solar storage costs fell 12% in 2025. Demand rose 7%."),
         dict(id="beta", text="Storage costs were flat in 2024. Wind output doubled.")]
_SEARCH = dict(documents=_DOCS, query="storage costs", limit=6)
_HITS = search(_SEARCH)["hits"]
_FACT = dict(subject="Plant A", field="capacity", as_of="2025", unit="MW")
_A, _S, _N, _I, _B = "array", "string", "number", "integer", "boolean"


def _route(run, description, inputs, outputs, example):
    return dict(run=run, description=description, inputs=inputs, outputs=outputs, example=example)


ROUTES = {
    "evidence.search": _route(search, "Retrieve ranked multi-document source spans with BM25 and phrase boosting.",
        dict(documents=_A, query=_S, limit=_I), dict(hits=_A, terms=_A, candidates=_I), _SEARCH),
    "evidence.fuse": _route(fuse, "Combine passage rankings across queries via reciprocal rank fusion.",
        dict(rankings=_A, limit=_I), dict(hits=_A, unique=_I),
        dict(rankings=[_HITS, search(dict(_SEARCH, query="wind storage"))["hits"]], limit=5)),
    "evidence.diversify": _route(diversify, "Diversify ranked evidence through maximal marginal relevance.",
        dict(hits=_A, limit=_I, relevance=_N), dict(hits=_A, sources=_A),
        dict(hits=_HITS, limit=2, relevance=0.6)),
    "evidence.pack": _route(pack, "Compress context by maximizing passage score within a strict character budget.",
        dict(hits=_A, budget=_I), dict(hits=_A, context=_S, used=_I, omitted=_I),
        dict(hits=_HITS, budget=85)),
    "evidence.cover": _route(cover, "Cover lexical subqueries with the fewest passages and identify gaps.",
        dict(hits=_A, questions=_A), dict(hits=_A, matrix=_A, missing=_A),
        dict(hits=_HITS, questions=["costs", "storage 2024", "nuclear"])),
    "evidence.expand": _route(expand, "Generate bounded query expansion suggestions from ranked passages.",
        dict(query=_S, hits=_A, limit=_I), dict(query=_S, additions=_A),
        dict(query="costs", hits=_HITS, limit=2)),
    "evidence.audit": _route(audit, "Check every passage against its complete document hash and exact source offsets.",
        dict(documents=_A, hits=_A), dict(valid=_B, checks=_A), dict(documents=_DOCS, hits=_HITS)),
    "evidence.ground": _route(ground, "Audit cited claims for verbatim text, unsupported numbers and missing words.",
        dict(documents=_A, hits=_A, claims=_A), dict(checks=_A, flagged=_I, exact=_I),
        dict(documents=_DOCS, hits=_HITS, claims=[dict(text=_HITS[0]["text"], cite=[0]),
                                                dict(text="Storage costs fell 21%.", cite=[0, 1])])),
    "evidence.conflicts": _route(conflicts, "Compare structured observations across sources by subject, field, time and unit.",
        dict(facts=_A), dict(conflicts=_A, agreements=_A, singletons=_I),
        dict(facts=[dict(_FACT, value=42, source="alpha"), dict(_FACT, value=46, source="beta")]))
}
