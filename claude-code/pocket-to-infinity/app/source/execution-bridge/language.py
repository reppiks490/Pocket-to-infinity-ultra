"""Deterministic bounded text retrieval and document-analysis algorithms."""
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from pocket_executor import Refused

LANGUAGE = json.loads(Path(__file__).with_name("language.json").read_text(encoding="utf-8"))


def _reject(message="Invalid text-analysis input"):
    raise Refused(message)


def _tokens(text):
    result, start, units, start_units = [], None, 0, 0
    for i, char in enumerate(text):
        size = 2 if ord(char) > 0xFFFF else 1
        if unicodedata.category(char)[0] in "LN":
            if start is None:
                start, start_units = i, units
        elif start is not None:
            result.append((text[start:i].lower(), start_units, units))
            start = None
        units += size
    if start is not None:
        result.append((text[start:].lower(), start_units, units))
    return result


def _words(text):
    return [token[0] for token in _tokens(text)]


def _slice16(text, start, end):
    raw = text.encode("utf-16-le")
    return raw[start * 2:end * 2].decode("utf-16-le")


def _sentences(text):
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]


def validate(route, args):
    if route not in LANGUAGE or not isinstance(args, dict) or set(args) != set(LANGUAGE[route][1]):
        _reject("Arguments must match a registered text route.")
    try:
        if len(json.dumps(args, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()) > 32768:
            _reject("Input exceeds 32 KiB.")
    except (TypeError, ValueError, UnicodeError):
        _reject("Input must be finite JSON.")
    for key, value in args.items():
        if key in ("documents", "required", "discouraged", "ranked", "relevant"):
            if not isinstance(value, list) or not value or any(not isinstance(x, str) or not x.strip() for x in value):
                _reject("Expected a nonempty list of strings.")
            if key == "documents" and len(value) > (256 if route in ("search.near_duplicates","search.diversify") else 512):
                _reject("Use at most 512 documents.")
            if key in ("required", "discouraged") and len(value) > 256:
                _reject("Use at most 256 terms per list.")
        elif key == "rankings":
            if not isinstance(value, list) or not value or any(not isinstance(row, list) or not row or any(not isinstance(x, str) or not x for x in row) for row in value):
                _reject("Rankings must be nonempty lists of identifiers.")
        elif key in ("text", "query", "phrase", "word", "reference", "hypothesis"):
            if not isinstance(value, str) or not value.strip():
                _reject("Text inputs must be nonempty strings.")
        elif key in ("count", "width", "minimum"):
            if type(value) is not int or value <= 0:
                _reject("Expected a positive integer.")
        elif key in ("overlap", "radius"):
            if type(value) is not int or value < 0:
                _reject("Expected a nonnegative integer.")
        elif key in ("threshold", "relevance"):
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
                _reject("Expected a finite value from zero through one.")
        else:
            _reject("Unexpected route input.")
    if route == "text.chunks" and (args["overlap"] >= args["width"] or args["width"] > 20000):
        _reject("Chunk overlap and width are incompatible.")
    if route == "search.fuse" and any(len(set(row)) != len(row) for row in args["rankings"]):
        _reject("Identifiers must be unique per ranking.")
    if route == "search.evaluate" and (len(set(args["ranked"])) != len(args["ranked"]) or len(set(args["relevant"])) != len(args["relevant"])):
        _reject("Ranked and relevant identifiers must be unique.")
    required_words = {
        "search.bm25": "query", "search.tfidf": "query", "search.diversify": "query",
        "search.phrase": "phrase", "search.snippet": "query", "text.concordance": "word",
        "text.word_error_rate": "reference", "text.rouge_l": "reference",
    }
    if route in required_words and not _words(args[required_words[route]]):
        _reject("Use at least one searchable word.")
    if route == "text.concordance" and len(_words(args["word"])) != 1:
        _reject("Concordance term must be one word.")
    if route == "text.term_audit" and any(not _words(x) for x in args["required"] + args["discouraged"]):
        _reject("Audit terms must contain at least one word.")
    if route == "search.near_duplicates" and any(not _words(x) for x in args["documents"]):
        _reject("Every document must contain a word.")
    if route in ("search.near_duplicates", "search.diversify") and sum(len(_words(x)) for x in args["documents"]) > 10000:
        _reject("Corpus exceeds its 10,000-token work bound.")
    if route in ("search.bm25", "search.tfidf", "search.phrase") and sum(len(_words(x)) for x in args["documents"]) > 20000:
        _reject("Corpus exceeds its 20,000-token work bound.")
    if route in ("text.word_error_rate","text.rouge_l") and len(_words(args["reference"])) * len(_words(args["hypothesis"])) > 4000000:
        _reject("Split long documents into aligned sections.")
    if route == "text.extractive_summary" and len(_sentences(args["text"])) > 400:
        _reject("Summary is bounded to 400 sentences.")
    if route == "text.chunks":
        n, step = len(_words(args["text"])), args["width"] - args["overlap"]
        if math.ceil(n / step) * min(n, args["width"]) >= 500000:
            _reject("Chunk output exceeds its bounded work budget.")
    return args


def _jaccard(left, right):
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def compute(route, args):
    a = validate(route, args)
    text = a.get("text", "")
    tok = _tokens(text)
    words = [x[0] for x in tok]
    span = lambda i, j: _slice16(text, tok[i][1], tok[j - 1][2])

    if route in ("search.bm25", "search.tfidf"):
        query = Counter(_words(a["query"]))
        corpus = [_words(doc) for doc in a["documents"]]
        n, average = len(corpus), sum(map(len, corpus)) / len(corpus) or 1
        df = Counter(word for doc in corpus for word in set(doc))
        weight = lambda word: math.log((n + 1) / (df[word] + 1)) + 1
        norm = lambda freq: math.sqrt(sum((count * weight(word)) ** 2 for word, count in freq.items()))
        qnorm = norm(query)
        scores = []
        for doc in corpus:
            freq = Counter(doc)
            score = 0.0
            for word, qcount in query.items():
                count = freq.get(word, 0)
                if not count:
                    continue
                if route == "search.bm25":
                    score += math.log((n + 1) / (df[word] + .5)) * count * 2.2 / (count + 1.2 * (.25 + .75 * len(doc) / average))
                else:
                    score += count * qcount * weight(word) ** 2
            scores.append(score if route == "search.bm25" else score / ((norm(freq) or 1) * qnorm))
        return {"ranking": [{"index": i, "score": s} for i, s in sorted(enumerate(scores), key=lambda x: (-x[1], x[0]))]}

    if route == "search.fuse":
        scores = defaultdict(float)
        for ranking in a["rankings"]:
            for rank, key in enumerate(ranking):
                scores[key] += 1 / (61 + rank)
        return {"ranking": [{"key": key, "score": score} for key, score in sorted(scores.items(), key=lambda x: -x[1])]}

    if route == "search.diversify":
        query, docs = set(_words(a["query"])), [set(_words(d)) for d in a["documents"]]
        relevance = [_jaccard(query, row) for row in docs]
        redundancy, remaining, selected = [0.0] * len(docs), set(range(len(docs))), []
        while remaining:
            chosen = max(remaining, key=lambda i: (a["relevance"] * relevance[i] - (1 - a["relevance"]) * redundancy[i], -i))
            selected.append(chosen)
            remaining.remove(chosen)
            for i in remaining:
                redundancy[i] = max(redundancy[i], _jaccard(docs[chosen], docs[i]))
        return {"indices": selected}

    if route == "search.evaluate":
        relevant, found, rr, ap, dcg, ideal = set(a["relevant"]), 0, 0.0, 0.0, 0.0, 0.0
        for i, key in enumerate(a["ranked"]):
            gain = 1 / math.log2(i + 2)
            if i < len(relevant):
                ideal += gain
            if key in relevant:
                found += 1
                rr = rr or 1 / (i + 1)
                ap += found / (i + 1)
                dcg += gain
        return {"precision": found / len(a["ranked"]), "recall": found / len(relevant), "reciprocal_rank": rr,
                "average_precision": ap / len(relevant), "ndcg": dcg / ideal}

    if route == "search.phrase":
        phrase, matches = _words(a["phrase"]), []
        for index, doc in enumerate(a["documents"]):
            row = _words(doc)
            positions = [i for i in range(max(0, len(row) - len(phrase) + 1)) if row[i:i + len(phrase)] == phrase]
            if positions:
                matches.append({"index": index, "positions": positions})
        return {"matches": matches}

    if route == "search.near_duplicates":
        bags = []
        for doc in a["documents"]:
            row = _words(doc)
            bags.append({" ".join(row[i:i + 3]) for i in range(max(0, len(row) - 2))})
        pairs = []
        for i in range(len(bags)):
            for j in range(i + 1, len(bags)):
                score = _jaccard(bags[i], bags[j])
                if score >= a["threshold"]:
                    pairs.append({"left": i, "right": j, "score": score})
        return {"pairs": pairs}

    if route == "search.snippet":
        query, counts, left, best = set(_words(a["query"])), Counter(), 0, None
        for i, (word, _, _) in enumerate(tok):
            if word in query:
                counts[word] += 1
            while len(counts) == len(query):
                if best is None or i - left < best["end"] - best["start"] - 1:
                    best = {"start": left, "end": i + 1}
                old = words[left]
                left += 1
                if old in counts:
                    if counts[old] == 1:
                        del counts[old]
                    else:
                        counts[old] -= 1
        if best:
            best["text"] = span(best["start"], best["end"])
        return {"match": best}

    if route == "text.concordance":
        target, radius = _words(a["word"])[0], a["radius"]
        if radius > 50:
            _reject("Context radius is limited to 50 words.")
        return {"matches": [{"index": i, "context": span(max(0, i - radius), min(len(words), i + radius + 1))}
                            for i, word in enumerate(words) if word == target]}

    if route == "text.collocations":
        left, right = words[:-1], words[1:]
        lf, rf = Counter(left), Counter(right)
        pairs = []
        for pair, count in Counter(x + " " + y for x, y in zip(left, right)).items():
            if count >= a["minimum"]:
                x, y = pair.split(" ")
                pairs.append({"pair": pair, "count": count, "pmi": math.log2(count * len(left) / (lf[x] * rf[y]))})
        return {"pairs": sorted(pairs, key=lambda item: -item["pmi"])}

    if route == "text.vocabulary":
        freq = Counter(words)
        return {"tokens": len(words), "distinct": len(freq), "singletons": sum(value == 1 for value in freq.values()),
                "diversity": len(freq) / (len(words) or 1),
                "frequencies": [{"word": word, "count": count} for word, count in sorted(freq.items(), key=lambda item: -item[1])]}

    if route == "text.term_audit":
        def occurrences(phrase):
            parts = _words(phrase)
            return any(words[i:i + len(parts)] == parts for i in range(max(0, len(words) - len(parts) + 1)))
        return {"missing": [term for term in a["required"] if not occurrences(term)],
                "flagged": [term for term in a["discouraged"] if occurrences(term)]}

    if route == "text.definitions":
        definitions = defaultdict(list)
        for match in re.finditer(r"\(([A-Z]{2,12})\)", text):
            abbr = match.group(1)
            preceding = text[:match.start()].strip().split()[-len(abbr):]
            if "".join(word[0] for word in preceding).upper() == abbr:
                phrase = " ".join(preceding)
                if phrase not in definitions[abbr]:
                    definitions[abbr].append(phrase)
        return {"definitions": [{"key": key, "forms": forms, "ambiguous": len(forms) > 1} for key, forms in definitions.items()]}

    if route == "text.markdown_outline":
        sections, stack, fence = [], [], None
        for line, row in enumerate(text.splitlines(), 1):
            marker = re.match(r"^ {0,3}(`{3,}|~{3,})", row)
            if marker:
                if fence is None:
                    fence = marker.group(1)
                elif marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) and not row[marker.end():].strip():
                    fence = None
                continue
            heading = re.match(r"^ {0,3}(#{1,6})\s+(.+)", row)
            if fence or not heading:
                continue
            level = len(heading.group(1))
            while stack and stack[-1]["level"] >= level:
                stack.pop()
            item = {"level": level, "title": re.sub(r"\s+#+\s*$", "", heading.group(2)).strip(),
                    "line": line, "parent": stack[-1]["line"] if stack else None}
            sections.append(item)
            stack.append(item)
        return {"sections": sections}

    if route in ("text.word_error_rate", "text.rouge_l"):
        left, right = _words(a["reference"]), _words(a["hypothesis"])
        wer = route == "text.word_error_rate"
        row = list(range(len(right) + 1)) if wer else [0] * (len(right) + 1)
        for i, first in enumerate(left):
            prior, row = row, [i + 1 if wer else 0]
            for j, second in enumerate(right):
                if first == second:
                    row.append(prior[j] + (0 if wer else 1))
                elif wer:
                    row.append(1 + min(row[j], prior[j + 1], prior[j]))
                else:
                    row.append(max(row[j], prior[j + 1]))
        score = row[-1]
        if wer:
            return {"edits": score, "rate": score / len(left)}
        return {"lcs": score, "precision": score / (len(right) or 1), "recall": score / len(left),
                "f1": 2 * score / (len(left) + len(right))}

    if route == "text.extractive_summary":
        sentences = _sentences(text)
        sets, n = [set(_words(s)) for s in sentences], len(sentences)
        edges = []
        for i, left in enumerate(sets):
            row = [0 if i == j else _jaccard(left, right) for j, right in enumerate(sets)]
            total = sum(row)
            edges.append([x / total if total else 1 / n for x in row])
        values = [1 / n] * n
        for _ in range(25):
            values = [.15 / n + .85 * sum(edges[k][j] * values[k] for k in range(n)) for j in range(n)]
        indices = sorted(row["index"] for row in [{"index": i, "score": score} for i, score in sorted(enumerate(values), key=lambda x: (-x[1], x[0]))][:a["count"]])
        return {"indices": indices, "summary": " ".join(sentences[i] for i in indices)}

    if route == "text.chunks":
        width, overlap = a["width"], a["overlap"]
        chunks = []
        for start in range(0, len(words), width - overlap):
            end = min(len(words), start + width)
            chunks.append({"start": start, "end": end, "text": span(start, end)})
            if end == len(words):
                break
        return {"chunks": chunks}
    _reject("Unknown text route.")
