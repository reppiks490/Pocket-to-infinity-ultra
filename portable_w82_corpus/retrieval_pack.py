"""Bounded lexical search over caller-supplied documents. No file or network access."""
from collections import Counter
import math
import re
import unicodedata

from pocket_executor import Refused
from schema_extended import validate_json


def obj(properties):
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


def array(items, maximum, minimum=0):
    return {"type": "array", "items": items, "minItems": minimum, "maxItems": maximum}


def integer(low, high):
    return {"type": "integer", "minimum": low, "maximum": high}


def string(maximum, minimum=0):
    return {"type": "string", "minLength": minimum, "maxLength": maximum}


ID = string(64, 1)
DOCS = array(obj({"id": ID, "text": string(8000)}), 64, 1)
RANK = array(ID, 128)
LIMIT = integer(1, 64)
QUERY = string(256, 1)
PASSAGE = obj({"id": ID, "start": integer(0, 8000), "end": integer(0, 8000),
               "quote": string(8000, 1)})
CLASSES = {
    "documents": DOCS, "query": QUERY, "limit": LIMIT, "ranking": RANK,
    "rankings": array(RANK, 8, 1), "k": integer(1, 200),
    "judgments": array(obj({"id": ID, "grade": integer(0, 4)}), 128),
    "passages": array(PASSAGE, 64), "budget": integer(1, 8000),
    "window": integer(1, 256), "overlap": integer(0, 255), "radius": integer(0, 32),
    "threshold": {"type": "number", "minimum": 0.01, "maximum": 1},
    "include_all": string(256), "include_any": string(256), "exclude": string(256),
    "seeds": array(ID, 32, 1), "minimum_count": integer(1, 1000),
}
FIELDS = {
    "bm25": "documents query limit", "tfidf_cosine": "documents query limit",
    "boolean_filter": "documents include_all include_any exclude",
    "phrase_concordance": "documents query radius limit",
    "minimum_cover": "documents query limit",
    "sentence_evidence": "documents query ranking limit",
    "verify_excerpts": "documents passages", "context_budget": "documents passages budget",
    "token_windows": "documents window overlap limit",
    "duplicate_clusters": "documents threshold",
    "rank_fusion": "rankings k limit", "evaluate_ranking": "ranking judgments k",
    "collocations": "documents minimum_count limit",
    "feedback_terms": "documents query seeds limit",
    "term_statistics": "documents query",
}


def require(condition, message):
    if not condition:
        raise Refused(message)


def input_schema(route):
    op = route.removeprefix("corpus.")
    require(route.startswith("corpus.") and op in FIELDS, "Unknown corpus operation")
    return obj({key: CLASSES[key] for key in FIELDS[op].split()})


def lex(text):
    """Token triples with normalized terms and half-open Unicode code point offsets."""
    start = None
    for index, character in enumerate(text):
        category = unicodedata.category(character)[0]
        if category in ("L", "N") or (category == "M" and start is not None):
            if start is None:
                start = index
        elif start is not None:
            yield unicodedata.normalize("NFKC", text[start:index]).lower(), start, index
            start = None
    if start is not None:
        yield unicodedata.normalize("NFKC", text[start:]).lower(), start, len(text)


def terms(text):
    return [term for term, start, end in lex(text)]


def unique(values):
    return list(dict.fromkeys(values))


def ensure_ids(ids):
    require(all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}", key) for key in ids),
            "Document IDs must use letters, digits, dots, colons, dashes or underscores")
    require(len(ids) == len(set(ids)), "Duplicate document ID in one list")


def quantize(value):
    return math.floor(value * 1_000_000_000 + 0.5) / 1_000_000_000


def score_rows(values, limit):
    rows = [{"id": key, "score": quantize(value)} for key, value in values.items() if value > 0]
    rows.sort(key=lambda row: (-row["score"], row["id"]))
    return {"ranking": [row["id"] for row in rows[:limit]], "scores": rows[:limit],
            "total_matches": len(rows)}


def rank_docs(op, docs, query, limit):
    counts = {key: Counter(terms(text)) for key, text in docs.items()}
    n = len(docs)
    df = Counter(term for counter in counts.values() for term in counter)
    qcount = Counter(query)
    avg = sum(sum(counter.values()) for counter in counts.values()) / n
    scores = {}
    if op == "bm25":
        for key, counter in counts.items():
            length = sum(counter.values())
            scores[key] = sum(math.log1p((n - df[t] + 0.5) / (df[t] + 0.5))
                              * counter[t] * 2.2 / (counter[t] + 1.2 * (0.25 + 0.75 * length / avg))
                              for t in qcount if counter[t])
    else:
        def weight(term, count):
            return (1 + math.log(count)) * (1 + math.log((n + 1) / (df[term] + 1)))
        qweights = {t: weight(t, v) for t, v in qcount.items()}
        qnorm = math.sqrt(sum(v*v for v in qweights.values()))
        for key, counter in counts.items():
            weights = {t: weight(t, v) for t, v in counter.items()}
            norm = math.sqrt(sum(v*v for v in weights.values()))
            scores[key] = (sum(v * qweights.get(t, 0) for t, v in weights.items()) /
                           (norm * qnorm)) if norm else 0
    return score_rows(scores, limit)


def phrase_hits(docs, query, radius, limit):
    hits = []
    count = 0
    for key, text in sorted(docs.items()):
        tokens = list(lex(text))
        words = [token[0] for token in tokens]
        for i in range(len(tokens) - len(query) + 1):
            if words[i:i+len(query)] != query:
                continue
            count += 1
            if len(hits) < limit:
                j = i + len(query) - 1
                start, end = tokens[i][1], tokens[j][2]
                hits.append({"id": key, "start": start, "end": end, "quote": text[start:end],
                             "left": text[tokens[max(0, i-radius)][1]:start],
                             "right": text[end:tokens[min(len(tokens)-1, j+radius)][2]]})
    return {"hits": hits, "total_hits": count}


def shortest_spans(docs, query, limit):
    needed = Counter(query)
    rows = []
    for key, text in docs.items():
        tokens = list(lex(text))
        active = Counter()
        found = left = 0
        best = None
        for right, (term, _, end) in enumerate(tokens):
            if term in needed:
                active[term] += 1
                if active[term] <= needed[term]:
                    found += 1
            while found == len(query):
                start = tokens[left][1]
                candidate = (right-left+1, start, end)
                if best is None or candidate < best:
                    best = candidate
                old = tokens[left][0]
                if old in needed:
                    active[old] -= 1
                    if active[old] < needed[old]:
                        found -= 1
                left += 1
        if best:
            width, start, end = best
            rows.append({"id": key, "start": start, "end": end, "quote": text[start:end], "tokens": width})
    rows.sort(key=lambda row: (row["tokens"], row["id"]))
    return {"spans": rows[:limit], "matching_documents": len(rows)}


def sentence_evidence(docs, query, ranking, limit):
    ensure_ids(ranking)
    require(set(ranking) <= docs.keys(), "Ranking references an unknown document")
    rows = []
    qset = set(query)
    for position, key in enumerate(ranking):
        text = docs[key]
        for sentence in re.finditer(r"[^.!?\r\n]+[.!?]*", text):
            start, end = sentence.span()
            while start < end and text[start] in " \t\v\f":
                start += 1
            while start < end and text[end-1] in " \t\v\f":
                end -= 1
            quote = text[start:end]
            matched = len(qset.intersection(terms(quote)))
            if matched:
                rows.append((-matched, position, start, {"id": key, "start": start,
                                                         "end": end, "quote": quote}))
    rows.sort(key=lambda row: row[:3])
    return {"passages": [r[3] for r in rows[:limit]], "total_candidates": len(rows)}


def excerpt_results(op, docs, passages, budget):
    checks, selected, skipped, seen = [], [], [], set()
    used = 0
    for i, passage in enumerate(passages):
        key, start, end, quote = (passage[k] for k in ("id", "start", "end", "quote"))
        ensure_ids([key])
        valid = key in docs and 0 <= start < end <= len(docs[key]) and docs[key][start:end] == quote
        checks.append({"index": i, "valid": valid})
        if op == "context_budget":
            require(valid, "Passage does not match its source and offsets")
            signature = key, start, end
            if signature in seen or used + len(quote) > budget:
                skipped.append(i)
            else:
                selected.append(passage)
                used += len(quote)
                seen.add(signature)
    if op == "verify_excerpts":
        return {"checks": checks, "all_valid": bool(checks) and all(c["valid"] for c in checks),
                "count": len(checks)}
    return {"passages": selected, "used_characters": used, "remaining": budget-used, "skipped_indices": skipped}


def chunk_windows(docs, window, overlap, limit):
    require(overlap < window, "Overlap must be smaller than the token window")
    rows, total = [], 0
    for key, text in sorted(docs.items()):
        tokens = list(lex(text))
        for i in range(0, len(tokens), window-overlap):
            total += 1
            j = min(i+window, len(tokens))
            if len(rows) < limit:
                a, b = tokens[i][1], tokens[j-1][2]
                rows.append({"id": key, "start": a, "end": b, "quote": text[a:b]})
            if j == len(tokens):
                break
    return {"passages": rows, "total_windows": total}


def duplicate_clusters(docs, threshold):
    keys = sorted(docs)
    shingles = {}
    for key in keys:
        words = terms(docs[key])
        width = min(3, len(words))
        shingles[key] = {tuple(words[i:i+width]) for i in range(len(words)-width+1)} if width else set()
    graph = {k: set() for k in keys}
    edges = []
    for i, a in enumerate(keys):
        for b in keys[i+1:]:
            left, right = shingles[a], shingles[b]
            union = len(left | right)
            if union and len(left & right) / union >= threshold:
                graph[a].add(b)
                graph[b].add(a)
                edges.append({"left": a, "right": b, "similarity": quantize(len(left & right)/union)})
    groups, visited = [], set()
    for key in keys:
        if key in visited:
            continue
        group, todo = [], [key]
        while todo:
            item = todo.pop()
            if item not in visited:
                group.append(item)
                visited.add(item)
                todo.extend(graph[item] - visited)
        groups.append(sorted(group))
    return {"groups": groups, "links": edges}


def metrics(ranking, judgments, k):
    ensure_ids(ranking)
    ensure_ids([j["id"] for j in judgments])
    grades = {j["id"]: j["grade"] for j in judgments}
    cutoff = ranking[:k]
    positives = sum(v > 0 for v in grades.values())
    hit_positions = [i for i, key in enumerate(cutoff, 1) if grades.get(key, 0) > 0]

    def dcg(values):
        return sum((2**grade-1) / math.log2(i+2) for i, grade in enumerate(values))
    ideal = dcg(sorted(grades.values(), reverse=True)[:k])
    return {"precision_at_k": quantize(len(hit_positions)/k),
            "recall_at_k": quantize(len(hit_positions)/positives) if positives else None,
            "reciprocal_rank_at_k": quantize(1/hit_positions[0]) if hit_positions else 0,
            "ndcg_at_k": quantize(dcg(grades.get(key, 0) for key in cutoff)/ideal) if ideal else None,
            "unjudged": [key for key in cutoff if key not in grades]}


def vocabulary(op, docs, query, args):
    words = {key: terms(text) for key, text in docs.items()}
    freq = Counter(t for tokens in words.values() for t in tokens)
    df = Counter(t for tokens in words.values() for t in set(tokens))
    if op == "term_statistics":
        return {"documents": len(docs), "total_tokens": sum(freq.values()),
                "terms": [{"term": t, "occurrences": freq[t], "documents": df[t]} for t in unique(query)]}
    if op == "feedback_terms":
        seeds = args["seeds"]
        ensure_ids(seeds)
        require(set(seeds) <= docs.keys(), "Feedback references an unknown document")
        counts = Counter(term for key in seeds for term in words[key] if term not in query)
        rows = [{"term": term, "score": quantize(count * math.log((1+len(docs))/(1+df[term])))}
                for term, count in counts.items() if df[term] < len(docs)]
        rows.sort(key=lambda r: (-r["score"], r["term"]))
        return {"suggestions": rows[:args["limit"]]}
    pairs = Counter(pair for tokens in words.values() for pair in zip(tokens, tokens[1:]))
    left = Counter()
    right = Counter()
    total = sum(pairs.values())
    for (a, b), count in pairs.items():
        left[a] += count
        right[b] += count
    rows = [{"first": a, "second": b, "count": count,
             "pmi_bits": quantize(math.log2(count * total / (left[a] * right[b])))}
            for (a, b), count in pairs.items() if count >= args["minimum_count"]]
    rows.sort(key=lambda r: (-r["pmi_bits"], -r["count"], r["first"], r["second"]))
    return {"pairs": rows[:args["limit"]], "adjacencies": total}


def compute(route, args):
    schema = input_schema(route)
    # JSON integers include numerically integral floats in both hosts.
    if isinstance(args, dict):
        args = {key: int(value) if type(value) is float and value.is_integer()
                and CLASSES.get(key, {}).get("type") == "integer" else value for key, value in args.items()}
        if isinstance(args.get("judgments"), list):
            args["judgments"] = [
                {**j, "grade": int(j["grade"])}
                if isinstance(j, dict) and type(j.get("grade")) is float and j["grade"].is_integer()
                else j for j in args["judgments"]]
        if isinstance(args.get("passages"), list):
            args["passages"] = [{key: int(v) if key in ("start", "end") and type(v) is float
                                 and v.is_integer() else v for key, v in p.items()}
                                if isinstance(p, dict) else p for p in args["passages"]]
    try:
        validate_json(args, schema)
    except UnicodeEncodeError as error:
        raise Refused("Invalid Unicode input") from error
    op = route.split(".")[1]
    records = args.get("documents", [])
    ensure_ids([doc["id"] for doc in records])
    docs = {doc["id"]: doc["text"] for doc in records}
    query = terms(args["query"]) if "query" in args else []
    require("query" not in args or 1 <= len(query) <= 48, "Query needs 1 to 48 lexical terms")
    limit = args.get("limit", 0)
    if op in ("bm25", "tfidf_cosine"):
        return rank_docs(op, docs, query, limit)
    if op == "boolean_filter":
        required, any_of, excluded = [set(terms(args[k])) for k in ("include_all", "include_any", "exclude")]
        require(required or any_of or excluded, "Specify at least one filter term")
        hits = sorted(key for key, text in docs.items() if
                      required <= (vocab := set(terms(text))) and
                      (not any_of or any_of & vocab) and not excluded & vocab)
        return {"ranking": hits}
    if op == "phrase_concordance":
        return phrase_hits(docs, query, args["radius"], limit)
    if op == "minimum_cover":
        return shortest_spans(docs, query, limit)
    if op == "sentence_evidence":
        return sentence_evidence(docs, query, args["ranking"], limit)
    if op in ("verify_excerpts", "context_budget"):
        return excerpt_results(op, docs, args["passages"], args.get("budget", 0))
    if op == "token_windows":
        return chunk_windows(docs, args["window"], args["overlap"], limit)
    if op == "duplicate_clusters":
        return duplicate_clusters(docs, args["threshold"])
    if op == "rank_fusion":
        scores = Counter()
        for ranking in args["rankings"]:
            ensure_ids(ranking)
            for i, key in enumerate(ranking, 1):
                scores[key] += 1 / (args["k"] + i)
        return score_rows(scores, limit)
    if op == "evaluate_ranking":
        return metrics(args["ranking"], args["judgments"], args["k"])
    return vocabulary(op, docs, query, args)
