"""Deterministic corpus search. Zero-based document and token offsets, half-open spans."""
from collections import Counter, defaultdict
from math import log, log2, sqrt
import re

from lab_core import require, tool


def _words(text):
    return re.findall(r"\w+", text.casefold())


def _terms(text):
    words = _words(text)
    require(0 < len(words) <= 64, "Supply one to 64 query words")
    return words


def _docs(documents):
    require(documents, "Supply documents")
    docs = [_words(s) for s in documents]
    require(sum(map(len, docs)) <= 8192 and any(docs), "Supply one to 8192 corpus words")
    return docs


def _order(scores, k, positive=True):
    require(1 <= k <= 512, "k should be 1 to 512")
    order = sorted((i for i, s in enumerate(scores) if s > 0 or not positive),
                   key=lambda i: (-scores[i], i))
    return {"indices": order[:k], "scores": [scores[i] for i in order[:k]]}


def _cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(t, 0) for t, x in a.items())


def _unit(weights):
    norm = sqrt(sum(x*x for x in weights.values())) or 1
    return {t: x/norm for t, x in weights.items()}


def _vectors(docs):
    counts = Counter(t for d in docs for t in set(d))
    idf = {t: log((1+len(docs))/(1+n))+1 for t, n in counts.items()}

    def vector(tokens):
        return _unit({t: (1+log(n))*idf[t] for t, n in Counter(tokens).items() if t in idf})
    return [vector(d) for d in docs], vector


@tool("retrieve.bm25", "Rank documents by BM25 with positive Robertson IDF and unique query words",
      {"documents": ["ice cream", "ice ice", "sun"], "query": "ice"}, {"indices": [1, 0]})
def bm25(documents: list[str], query: str, k: int = 10, k1: float = 1.2, b: float = .75) -> dict:
    require(0 < k1 <= 10 and 0 <= b <= 1, "Use k1 in (0,10] and b in [0,1]")
    docs = _docs(documents)
    avg = sum(map(len, docs))/len(docs)
    counts = list(map(Counter, docs))
    df = Counter(t for d in counts for t in d)
    terms = sorted(set(_terms(query)))
    scores = []
    for words, freq in zip(docs, counts):
        length = k1 * (1-b+b*len(words)/avg)
        scores.append(sum(log((len(docs)+1)/(df[t]+.5)) * (k1+1)*freq[t]/(freq[t]+length)
                          for t in terms if freq[t]))
    return _order(scores, k)


@tool("retrieve.tfidf", "Cosine rank by sublinear TF and smoothed inverse document frequency",
      {"documents": ["red blue", "red", "green"], "query": "red"}, {"indices": [1, 0]})
def tfidf(documents: list[str], query: str, k: int = 10) -> dict:
    vecs, vector = _vectors(_docs(documents))
    q = vector(_terms(query))
    return _order([_cos(v, q) for v in vecs], k)


@tool("retrieve.postings", "Build a positional inverted index with document frequencies and word positions",
      {"documents": ["A b A", "b"]}, {"postings": {"a": [[0, [0, 2]]], "b": [[0, [1]], [1, [0]]]} })
def postings(documents: list[str]) -> dict:
    out = defaultdict(list)
    for i, doc in enumerate(_docs(documents)):
        positions = defaultdict(list)
        for j, t in enumerate(doc):
            positions[t].append(j)
        for t, offsets in positions.items():
            require(len(offsets) <= 512, "Word occurs over 512 times in one document")
            out[t].append([i, offsets])
    require(len(out) <= 1024, "Vocabulary exceeds 1024 words")
    return {"postings": dict(out), "df": {t: len(entries) for t, entries in out.items()}}


@tool("retrieve.boolean", "Filter corpus by all required words, any alternatives and excluded words",
      {"documents": ["rock jazz", "rock", "folk"], "any_of": "folk rock", "exclude": "jazz"},
      {"indices": [1, 2]})
def boolean(documents: list[str], required: str = "", any_of: str = "", exclude: str = "") -> dict:
    allq, some, banned = (set(_words(q)) for q in (required, any_of, exclude))
    require(allq or some or banned, "Provide a filter")
    return {"indices": [i for i, d in enumerate(map(set, _docs(documents)))
                        if allq <= d and (not some or some & d) and not banned & d]}


@tool("retrieve.phrase", "Locate overlapping exact word phrases and return document and token offsets",
      {"documents": ["be be be", "be? no"], "query": "be be"}, {"matches": [[0, 0], [0, 1]]})
def phrase(documents: list[str], query: str) -> dict:
    terms = _terms(query)
    hits = [[i, j] for i, d in enumerate(_docs(documents))
            for j in range(len(d)-len(terms)+1) if d[j:j+len(terms)] == terms]
    require(len(hits) <= 512, "Over 512 matches")
    return {"matches": hits}


@tool("retrieve.minimum_window", "Find shortest unordered passage covering all query terms including repeats",
      {"documents": ["a b b a", "a b x a b a"], "query": "a a b"},
      {"spans": [[0, 0, 4], [1, 3, 6]]})
def minimum_window(documents: list[str], query: str) -> dict:
    q = _terms(query)
    out = []
    for i, d in enumerate(_docs(documents)):
        need, start, missing = Counter(q), 0, len(q)
        best = None
        for end, t in enumerate(d, 1):
            if need[t] > 0:
                missing -= 1
            need[t] -= 1
            while not missing:
                if best is None or end-start < best[1]-best[0]:
                    best = [start, end]
                need[d[start]] += 1
                if need[d[start]] > 0:
                    missing += 1
                start += 1
        if best:
            out.append([i, *best])
    return {"spans": out}


@tool("retrieve.concordance", "Show keyword in context with left and right word windows in occurrence order",
      {"text": "A rose is a rose", "word": "rose", "width": 1},
      {"contexts": [["a", "rose", "is"], ["a", "rose", ""]]})
def concordance(text: str, word: str, width: int = 5) -> dict:
    terms = _terms(word)
    require(len(terms) == 1 and 0 <= width <= 32, "Use one word and context width 0 to 32")
    d = _docs([text])[0]
    hits = [i for i, t in enumerate(d) if t == terms[0]]
    require(len(hits) <= 512, "Over 512 matches")
    return {"positions": hits, "contexts": [[" ".join(d[max(0, i-width):i]), d[i],
                                             " ".join(d[i+1:i+1+width])] for i in hits]}


@tool("retrieve.collocations", "Score adjacent word pairs by pointwise mutual information using pair marginals",
      {"text": "red fox red fox", "minimum": 2}, {"pairs": [["red", "fox", 2, 0.5849625007211562]]})
def collocations(text: str, minimum: int = 2, k: int = 20) -> dict:
    require(1 <= minimum and 1 <= k <= 100, "Use positive frequency and k up to 100")
    d = _docs([text])[0]
    pairs = Counter(zip(d, d[1:]))
    left, right = Counter(d[:-1]), Counter(d[1:])
    rows = [[a, b, n, log2(n*(len(d)-1)/(left[a]*right[b]))] for (a, b), n in pairs.items()
            if n >= minimum]
    return {"pairs": sorted(rows, key=lambda r: (-r[3], -r[2], r[0], r[1]))[:k]}


@tool("retrieve.prefix_suggest", "Complete a word prefix by corpus frequency with alphabetical tie breaks",
      {"documents": ["coat coal coat", "coat cow"], "prefix": "co"},
      {"suggestions": [["coat", 3], ["coal", 1], ["cow", 1]]})
def prefix_suggest(documents: list[str], prefix: str, k: int = 8) -> dict:
    require(1 <= k <= 100 and re.fullmatch(r"\w+", prefix), "Use a word prefix and k up to 100")
    freq = Counter(t for d in _docs(documents) for t in d if t.startswith(prefix.casefold()))
    return {"suggestions": [[w, freq[w]] for w in sorted(freq, key=lambda w: (-freq[w], w))[:k]]}


@tool("retrieve.keyphrases", "Extract RAKE keyphrases between supplied stopwords and punctuation",
      {"text": "Red maple and oak.", "stopwords": ["and"]}, {"phrases": [["red maple", 4], ["oak", 1]]})
def keyphrases(text: str, stopwords: list[str], k: int = 10, max_words: int = 6) -> dict:
    require(1 <= k <= 100 and 1 <= max_words <= 20, "Use k up to 100 and length 1 to 20")
    stop = set(_words(" ".join(stopwords)))
    phrases, current = [], []
    freq, degree = Counter(), Counter()
    for tok in re.findall(r"\w+|[^\w\s]", text.casefold()) + ["."]:
        if tok in stop or not re.match(r"\w", tok):
            if 1 <= len(current) <= max_words:
                phrases.append(current)
                freq.update(current)
                for t in current:
                    degree[t] += len(current)
            current = []
        else:
            current.append(tok)
    scores = {" ".join(p): sum(degree[t]/freq[t] for t in p) for p in phrases}
    return {"phrases": [[p, scores[p]] for p in sorted(scores, key=lambda p: (-scores[p], p))[:k]]}


@tool("retrieve.near_duplicates", "Find near duplicate document pairs by word shingle Jaccard overlap",
      {"documents": ["Lake Erie", "lake erie!", "lake"], "size": 2}, {"pairs": [[0, 1, 1]]})
def near_duplicates(documents: list[str], size: int = 3, threshold: float = .8) -> dict:
    require(0 < threshold <= 1 and 1 <= size <= 10 and len(documents) <= 128,
            "Use up to 128 documents, size 1 to 10 and threshold (0,1]")
    sets = [{tuple(d[i:i+size]) for i in range(len(d)-size+1)} for d in _docs(documents)]
    matches = []
    for i, a in enumerate(sets):
        for j in range(i+1, len(sets)):
            b = sets[j]
            overlap = len(a & b)
            if overlap and overlap/(len(a)+len(b)-overlap) >= threshold:
                matches.append([i, j, overlap/(len(a)+len(b)-overlap)])
                require(len(matches) <= 512, "Over 512 duplicate pairs")
    return {"pairs": matches, "tooShort": [i for i, s in enumerate(sets) if not s]}


@tool("retrieve.diversify", "Maximal marginal relevance balances TF-IDF query similarity against redundancy",
      {"documents": ["red", "red", "red blue"], "query": "red", "weight": .3, "k": 2},
      {"indices": [0, 2]})
def diversify(documents: list[str], query: str, k: int = 5, weight: float = .6) -> dict:
    require(0 <= weight <= 1 and 1 <= k <= 64, "Use weight 0 to 1 and k 1 to 64")
    vectors, vector = _vectors(_docs(documents))
    q = vector(_terms(query))
    rel = [_cos(v, q) for v in vectors]
    remaining = [i for i, x in enumerate(rel) if x > 0]
    out, redundancy = [], [0.] * len(vectors)
    while remaining and len(out) < k:
        best = max(remaining, key=lambda i: rel[i] if not out else
                   weight*rel[i]-(1-weight)*redundancy[i])
        remaining.remove(best)
        out.append(best)
        for i in remaining:
            redundancy[i] = max(redundancy[i], _cos(vectors[best], vectors[i]))
    return {"indices": out, "similarity": [rel[i] for i in out]}


def _ranking(ids):
    require(type(ids) is list and len(ids) == len(set(x for x in ids if type(x) is str and x)),
            "Supply unique nonempty string IDs in each ranking")
    return ids


@tool("retrieve.rank_fusion", "Reciprocal rank fusion combines ordered result ID lists without score calibration",
      {"rankings": [["a", "b"], ["b", "c"]], "offset": 1}, {"ids": ["b", "a", "c"]})
def rank_fusion(rankings: list, offset: int = 60, k: int = 10) -> dict:
    require(rankings and 0 <= offset <= 10000 and 1 <= k <= 512, "Invalid ranking parameters")
    scores = Counter()
    for ids in rankings:
        for rank, item in enumerate(_ranking(ids), 1):
            scores[item] += 1/(offset+rank)
    order = sorted(scores, key=lambda x: (-scores[x], x))[:k]
    return {"ids": order, "scores": [scores[x] for x in order]}


@tool("retrieve.ranking_quality", "Evaluate graded ranking with exponential gain NDCG, precision, recall and reciprocal rank at k",
      {"ranking": ["a", "c", "b"], "grades": {"a": 0, "b": 1, "c": 2}, "k": 2},
      {"precision": .5, "recall": .5, "reciprocalRank": .5})
def ranking_quality(ranking: list[str], grades: dict, k: int) -> dict:
    require(1 <= k <= 512 and grades and all(type(v) is int and 0 <= v <= 20 for v in grades.values()),
            "Use k 1 to 512 and integer relevance grades 0 to 20")
    observed = [grades.get(t, 0) for t in _ranking(ranking)[:k]]
    ideal = sorted(grades.values(), reverse=True)[:k]
    hits = [i for i, x in enumerate(observed, 1) if x]
    total = sum(v > 0 for v in grades.values())

    def dcg(values):
        return sum((2**v-1)/log2(i+2) for i, v in enumerate(values))
    return {"ndcg": dcg(observed)/dcg(ideal) if total else 0, "precision": len(hits)/k,
            "recall": len(hits)/total if total else 0, "reciprocalRank": 1/hits[0] if hits else 0}


@tool("retrieve.rank_overlap", "Extrapolated rank-biased overlap for equal depth result lists with top weighting",
      {"left": ["b", "a"], "right": ["a", "b"], "p": .8}, {"overlap": .8})
def rank_overlap(left: list[str], right: list[str], p: float = .9) -> dict:
    require(0 < p < 1 and left and len(_ranking(left)) == len(_ranking(right)), "Use equal depth and p in (0,1)")
    ratios = [len(set(left[:i]) & set(right[:i]))/i for i in range(1, len(left)+1)]
    return {"agreement": ratios,
            "overlap": (1-p)*sum(p**i*r for i, r in enumerate(ratios))+p**len(left)*ratios[-1]}


@tool("retrieve.feedback", "Refine a TF-IDF search by Rocchio positive and negative document feedback",
      {"documents": ["deep ocean", "deep learning", "ocean", "learning"], "query": "deep",
       "relevant": [0], "irrelevant": [1]}, {"indices": [2]})
def feedback(documents: list[str], query: str, relevant: list[int], irrelevant: list[int], k: int = 10) -> dict:
    vecs, vector = _vectors(_docs(documents))
    seen = set(relevant + irrelevant)
    require(seen and len(seen) == len(relevant)+len(irrelevant) and 0 <= min(seen) <= max(seen) < len(vecs),
            "Mark distinct valid document indices")
    weights = Counter(vector(_terms(query)))
    for group, factor in [(relevant, .75), (irrelevant, -.25)]:
        for i in group:
            for t, x in vecs[i].items():
                weights[t] += factor*x/len(group)
    updated = _unit(+weights)
    return _order([0 if i in seen else _cos(v, updated) for i, v in enumerate(vecs)], k)


@tool("retrieve.distinctive_terms", "Compare two corpora by Laplace-smoothed log word probability ratio",
      {"focus": "oak oak pine", "reference": "pine pine", "k": 1}, {"terms": ["oak"]})
def distinctive_terms(focus: str, reference: str, k: int = 10) -> dict:
    a, b = map(Counter, _docs([focus, reference]))
    require(a and b and 1 <= k <= 100, "Supply two nonempty corpora and k up to 100")
    v = len(a.keys() | b.keys())
    ratio = (sum(b.values())+v)/(sum(a.values())+v)
    scores = {t: log((a[t]+1)/(b[t]+1)*ratio) for t in a}
    terms = sorted(a, key=lambda t: (-scores[t], t))[:k]
    return {"terms": terms, "logRatios": [scores[t] for t in terms]}


@tool("retrieve.chunk", "Produce overlapping word-aligned chunks with original Unicode character offsets",
      {"text": "One, two three four", "size": 3, "overlap": 1}, {"chunks": ["One, two three", "three four"]})
def chunk(text: str, size: int = 128, overlap: int = 0) -> dict:
    require(0 <= overlap < size <= 1024 and overlap <= size*.9, "Use size up to 1024 and overlap up to 90%")
    words = list(re.finditer(r"\S+", text))
    spans = []
    for i in range(0, len(words), size-overlap):
        spans.append([words[i].start(), words[min(i+size, len(words))-1].end()])
        require(len(spans) <= 512, "Over 512 chunks")
        if i+size >= len(words):
            break
    return {"spans": spans, "chunks": [text[a:b] for a, b in spans]}


@tool("retrieve.summarize", "Select representative sentences by TF-IDF centroid similarity in original order",
      {"sentences": ["cat slept", "cat slept softly", "rain"], "k": 2}, {"indices": [0, 1]})
def summarize(sentences: list[str], k: int = 3) -> dict:
    vecs, _ = _vectors(_docs(sentences))
    centroid = Counter()
    for v in vecs:
        centroid.update(v)
    center = _unit(centroid)
    indices = sorted(_order([_cos(center, v) for v in vecs], k)["indices"])
    return {"indices": indices, "summary": " ".join(sentences[i] for i in indices)}


@tool("retrieve.topic_breaks", "Detect topic boundaries by adjacent block vocabulary cosine drops",
      {"blocks": ["apple fruit", "apple pie", "snow", "snow ice"], "threshold": .25}, {"breakBefore": [2]})
def topic_breaks(blocks: list[str], threshold: float = .25) -> dict:
    require(len(blocks) >= 2 and 0 <= threshold <= 1, "Supply two or more blocks and threshold 0 to 1")
    vecs = [_unit(Counter(d)) for d in _docs(blocks)]
    require(all(vecs), "Each block needs words")
    values = [_cos(a, b) for a, b in zip(vecs, vecs[1:])]
    return {"similarity": values, "breakBefore": [i for i, x in enumerate(values, 1) if x < threshold]}


@tool("retrieve.query_expansion", "Suggest related words by document co-occurrence lift within seed matches",
      {"documents": ["lake swim", "lake swim", "tree", "tree swim"], "seed": "lake"}, {"terms": ["swim"]})
def query_expansion(documents: list[str], seed: str, min_support: int = 2, k: int = 10) -> dict:
    require(1 <= min_support and 1 <= k <= 100, "Use positive support and k up to 100")
    sets = list(map(set, _docs(documents)))
    query = set(_terms(seed))
    matches = [s for s in sets if query <= s]
    joint = Counter(t for d in matches for t in d-query)
    df = Counter(t for d in sets for t in d)
    lift = {t: n*len(sets)/(df[t]*len(matches)) for t, n in joint.items() if n >= min_support}
    terms = sorted(lift, key=lambda t: (-lift[t], -joint[t], t))[:k]
    return {"terms": terms, "lift": [lift[t] for t in terms], "matched": len(matches)}


@tool("retrieve.coverage_select", "Greedy document selection maximizing newly covered query words within a count budget",
      {"documents": ["a b", "a", "b c"], "query": "a b c d", "budget": 2},
      {"indices": [0, 2], "uncovered": ["d"]})
def coverage_select(documents: list[str], query: str, budget: int) -> dict:
    require(1 <= budget <= 512, "Use a positive budget up to 512")
    sets, remaining = list(map(set, _docs(documents))), set(_terms(query))
    order, gains = [], []
    while remaining and len(order) < budget:
        i = max(range(len(sets)), key=lambda j: len(sets[j] & remaining))
        if not remaining & sets[i]:
            break
        order.append(i)
        gains.append(sorted(remaining & sets[i]))
        remaining -= sets[i]
    return {"indices": order, "gains": gains, "uncovered": sorted(remaining)}


@tool("retrieve.alignment", "Align two ordered passage lists by dynamic programming with cosine matches and free skips",
      {"left": ["cat", "dog"], "right": ["bird", "cat", "dog"]}, {"matches": [[0, 1], [1, 2]]})
def alignment(left: list[str], right: list[str], threshold: float = .5) -> dict:
    require(0 < threshold <= 1 and 1 <= len(left) <= 128 and 1 <= len(right) <= 128,
            "Use 1 to 128 passages per side and threshold in (0,1]")
    vecs, _ = _vectors(_docs(left+right))
    n, m = len(left), len(right)
    scores = [[0.]*(m+1) for _ in range(n+1)]
    take = set()
    for i in range(n):
        for j in range(m):
            s = min(1., _cos(vecs[i], vecs[n+j]))
            skip = max(scores[i][j+1], scores[i+1][j])
            if s+1e-12 >= threshold and s > 0 and scores[i][j]+s > skip:
                take.add((i+1, j+1))
                skip = scores[i][j]+s
            scores[i+1][j+1] = skip
    pairs, i, j = [], n, m
    while i and j:
        if (i, j) in take:
            pairs.append([i-1, j-1])
            i -= 1
            j -= 1
        elif scores[i-1][j] >= scores[i][j-1]:
            i -= 1
        else:
            j -= 1
    return {"matches": pairs[::-1], "score": scores[n][m]}


@tool("retrieve.spelling", "Suggest dictionary corrections by bounded Damerau adjacent transposition edit distance",
      {"word": "brigde", "vocabulary": ["bridge", "bird", "bride"]}, {"suggestions": [["bride", 1], ["bridge", 1]]})
def spelling(word: str, vocabulary: list[str], max_edits: int = 2) -> dict:
    src = word.casefold()
    require(1 <= len(src) <= 48 and 1 <= max_edits <= 4, "Use 1 to 48 characters and 1 to 4 edits")
    hits = []
    for item in sorted(set(vocabulary)):
        dst = item.casefold()
        if not dst or abs(len(src)-len(dst)) > max_edits:
            continue
        costs = [list(range(len(dst)+1))]
        for i, a in enumerate(src, 1):
            row = [i]
            for j, b in enumerate(dst, 1):
                c = min(row[-1]+1, costs[-1][j]+1, costs[-1][j-1]+(a != b))
                if i > 1 and j > 1 and src[i-2] == b and dst[j-2] == a:
                    c = min(c, costs[-2][j-2]+1)
                row.append(c)
            costs.append(row)
        if costs[-1][-1] <= max_edits:
            hits.append([item, costs[-1][-1]])
    return {"suggestions": sorted(hits, key=lambda x: (x[1], x[0]))}
