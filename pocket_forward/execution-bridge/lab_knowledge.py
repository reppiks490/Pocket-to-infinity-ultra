"""Offline, extractive reading tools. Offsets are zero-based Python Unicode
code points, with the end excluded. The text in every citation is verbatim.

Algorithm references in portable/REA/upstream/miso-belica/sumy at
12b4cf578bff03b44a1d9e9877bd68fb8137c6ce include text_rank.py, lex_rank.py
and luhn.py. These are independent implementations with their own contracts,
tokenization and scoring conventions. They neither run nor require sumy.
Sentence boundaries are heuristic. Newlines always separate sentences and
the stop list targets English. None of the scores measures factual accuracy.
"""
from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from math import fsum, log, log1p, sqrt
import re
from unicodedata import category, normalize

from lab_core import require, tool


_STOP = frozenset("""
a an and are as at be been being but by can could did do does for from had has
have he her hers him his how i if in into is it its may me my of on or our
ours she so that the their theirs them then there these they this those to
us was we were what when where which who will with would you your yours
""".split())
_BREAK = re.compile(r"""[\r\n]+|[.!?…。！？]+["'”’»)\]}」』]*""")
_TITLE = re.compile(r"(?<!\w)(?:dr|mr|mrs|ms|prof|sr|jr|e\.g|i\.e|[A-Z](?:\.[A-Z])+)\.$", re.I)


@dataclass(frozen=True)
class _Word:
    term: str
    start: int
    end: int


@dataclass(frozen=True)
class _Sentence:
    source: int
    start: int
    end: int
    words: tuple
    content: tuple


def _tokens(text, start=0, end=None):
    """Keep source offsets through Unicode normalization and case expansion."""
    end = len(text) if end is None else end
    pos = start
    while pos < end:
        if not text[pos].isalnum():
            pos += 1
            continue
        left = pos
        pos += 1
        while pos < end:
            char = text[pos]
            if char.isalnum() or category(char).startswith("M"):
                pos += 1
            elif pos+1 < end and (
                char in "'’" and text[pos+1].isalnum() or
                char == "." and text[pos-1].isdigit() and text[pos+1].isdigit()
            ):
                pos += 1
            else:
                break
        term = normalize("NFKC", text[left:pos]).casefold().replace("’", "'")
        yield _Word(term, left, pos)


def _bounds(text):
    left = 0
    for match in _BREAK.finditer(text):
        end = match.end()
        mark = match.group()
        if mark[0] not in "\r\n。！？" and end < len(text):
            if not text[end].isspace():
                continue
            if mark == "." and _TITLE.search(text[max(left, end-16):end]):
                continue
        yield left, end
        left = end
    if left < len(text):
        yield left, len(text)


def _read(documents):
    require(1 <= len(documents) <= 32, "Supply 1 to 32 source texts")
    sentences = []
    total = 0
    for source, text in enumerate(documents):
        require(type(text) is str, "Sources must be strings")
        previous = len(sentences)
        for left, end in _bounds(text):
            while left < end and text[left].isspace():
                left += 1
            while end > left and text[end-1].isspace():
                end -= 1
            words = tuple(_tokens(text, left, end))
            if not words:
                continue
            total += len(words)
            require(total <= 8192 and len(sentences) < 256,
                    "Use up to 8192 words and 256 sentences across sources")
            content = tuple(w.term for w in words if w.term not in _STOP)
            sentences.append(_Sentence(source, left, end, words, content))
        require(len(sentences) > previous, "Each source needs at least one word")
    return sentences


def _cite(documents, source, start, end):
    return dict(source=source, start=start, end=end, text=documents[source][start:end])


def _extract(documents, sentences, chosen):
    indices = sorted(chosen)
    quotes = [_cite(documents, s.source, s.start, s.end) for s in (sentences[i] for i in indices)]
    return dict(summary=" ".join(q["text"] for q in quotes), citations=quotes,
                indices=indices, sentence_count=len(sentences),
                word_count=sum(len(sentences[i].words) for i in indices),
                source_words=sum(len(s.words) for s in sentences))


def _walk(graph):
    """Stationary probability of a weighted random walk with uniform restarts.

    Isolated vertices redistribute all their mass uniformly. Edges are
    inserted in source order and every iteration conserves probability.
    """
    n = len(graph)
    rank = [1/n] * n
    sums = [fsum(row.values()) for row in graph]
    for iteration in range(1, 181):
        share = [(0.85*r/w if w else 0.0) for r, w in zip(rank, sums)]
        jump = (0.15 + 0.85*fsum(r for r, w in zip(rank, sums) if not w)) / n
        nxt = [jump + fsum(weight*share[j] for j, weight in row.items()) for row in graph]
        delta = fsum(abs(x-y) for x, y in zip(nxt, rank))
        rank = nxt
        if delta < 1e-11:
            break
    return rank, dict(iterations=iteration, converged=delta < 1e-11,
                      edges=sum(map(len, graph))//2, isolated=sums.count(0))


def _vectors(sentences):
    counts = [Counter(s.content) for s in sentences]
    frequency = Counter(t for row in counts for t in row)
    idf = {t: 1+log((1+len(sentences))/(1+count)) for t, count in frequency.items()}
    vectors = []
    for row in counts:
        weights = {t: (1+log(n))*idf[t] for t, n in row.items()}
        norm = sqrt(fsum(v*v for v in weights.values())) or 1.0
        vectors.append({t: v/norm for t, v in weights.items()})
    return vectors, idf


def _cosine(a, b):
    if len(a) > len(b):
        a, b = b, a
    return min(1.0, fsum(v*b.get(t, 0.0) for t, v in a.items()))


def _sentence_rank(sentences, threshold=None):
    """TextRank uses distinct overlap. LexRank uses a threshold graph.
    Both omit self-links. Smoothing keeps ubiquitous words finite.
    """
    graph = [{} for s in sentences]
    if threshold is None:
        terms = [set(s.content) for s in sentences]
        lengths = [log1p(len(s.content)) for s in sentences]
    else:
        vectors, _ = _vectors(sentences)
    for i, j in combinations(range(len(sentences)), 2):
        if threshold is None:
            common = len(terms[i] & terms[j])
            weight = common/(lengths[i]+lengths[j]) if common else 0
        else:
            weight = int(_cosine(vectors[i], vectors[j]) > threshold)
        if weight:
            graph[i][j] = graph[j][i] = weight
    return _walk(graph)


def _unique(sentences):
    seen = set()
    for i, s in enumerate(sentences):
        key = tuple(w.term for w in s.words)
        if key not in seen:
            seen.add(key)
            yield i


def _ranked(text, k, threshold=None):
    require(1 <= k <= 256, "Select 1 to 256 sentences")
    sentences = _read([text])
    scores, stats = _sentence_rank(sentences, threshold)
    order = sorted(_unique(sentences), key=lambda i: (-round(scores[i], 12), i))
    return dict(_extract([text], sentences, order[:k]), scores=scores, graph=stats)


@tool("knowledge.textrank",
      "Summarize a text with weighted TextRank on shared content words, with verbatim citations and sentence scores",
      {"text": "Oak roots spread. Oak and pine grow. Pine thrives.", "k": 1},
      {"summary": "Oak and pine grow.", "indices": [1], "graph": {"edges": 2, "converged": True}})
def textrank(text: str, k: int = 3):
    return _ranked(text, k)


@tool("knowledge.lexrank",
      "Extract cited central sentences with LexRank using binary links above a smoothed TF-IDF cosine threshold",
      {"text": "Ice melts. Ice melts rapidly. Ice forms rapidly. Sun shines.", "k": 1, "threshold": .4},
      {"summary": "Ice melts rapidly.", "indices": [1], "graph": {"edges": 2, "isolated": 1}})
def lexrank(text: str, k: int = 3, threshold: float = .15):
    require(0 <= threshold <= 1, "Cosine threshold must be between 0 and 1")
    return _ranked(text, k, threshold)


@tool("knowledge.luhn_passages",
      "Locate dense runs of recurring content words with Luhn significance squared over span length and exact quotations",
      {"text": "Storm winds hit the coast. Winds follow the storm.", "k": 1},
      {"citations": [{"source": 0, "start": 0, "end": 11, "text": "Storm winds"}], "scores": [2]})
def luhn_passages(text: str, k: int = 5, min_frequency: int = 2, max_gap: int = 3):
    require(1 <= k <= 128 and 2 <= min_frequency <= 8192 and 0 <= max_gap <= 20,
            "Use 1–128 passages, frequency 2–8192 and 0–20 intervening words")
    sentences = _read([text])
    counts = Counter(t for s in sentences for t in s.content)
    runs = []
    for index, sentence in enumerate(sentences):
        words = sentence.words
        hits = [i for i, w in enumerate(words) if counts[w.term] >= min_frequency]
        left = 0
        for end in range(1, len(hits)+1):
            if end < len(hits) and hits[end]-hits[end-1]-1 <= max_gap:
                continue
            size = end-left
            if size >= 2:
                a, b = hits[left], hits[end-1]
                runs.append((size**2/(b-a+1), words[a].start, words[b].end, index, size))
            left = end
    top = sorted(runs, key=lambda row: (-row[0], row[1]))[:k]
    return dict(citations=[_cite([text], 0, row[1], row[2]) for row in top],
                scores=[row[0] for row in top], indices=[row[3] for row in top],
                significant_counts=[row[4] for row in top], candidates=len(runs))


@tool("knowledge.compress",
      "Fit whole, distinct sentences to a word budget by exact knapsack optimization of TextRank mass and retain source spans",
      {"text": "Rivers flow. Rivers feed lakes. Lakes freeze.", "budget": 4},
      {"summary": "Rivers flow. Lakes freeze.", "indices": [0, 2], "word_count": 4, "source_words": 7})
def compress(text: str, budget: int):
    """Optimize mass in trillionths. Prefer fewer words and earlier sentences on ties."""
    require(1 <= budget <= 8192, "Use a budget between 1 and 8192 words")
    sentences = _read([text])
    scores, _ = _sentence_rank(sentences)
    n = len(sentences)
    limit = min(budget, sum(len(s.words) for s in sentences))
    # Each state stores the highest attainable mass at this exact cost.
    # Earlier sentences have the highest bits, making ties deterministic.
    states = [None] * (limit+1)
    states[0] = (0, 0)
    for i in _unique(sentences):
        cost = len(sentences[i].words)
        value = round(scores[i]*10**12)
        bit = 1 << (n-1-i)
        for target in range(limit, cost-1, -1):
            prev = states[target-cost]
            if prev is not None:
                candidate = (prev[0]+value, prev[1] | bit)
                if states[target] is None or candidate > states[target]:
                    states[target] = candidate
    mass, _, mask = max((state[0], -cost, state[1]) for cost, state in enumerate(states) if state)
    result = _extract([text], sentences, [i for i in range(n) if mask & (1 << (n-1-i))])
    return dict(result, unused_words=budget-result["word_count"], retained_mass=mass/10**12,
                word_fraction=result["word_count"]/result["source_words"])


@tool("knowledge.focused_digest",
      "Select diverse query-matching sentences across sources within a word budget and report missing terms and exact citations",
      {"documents": ["Dams store water. Rivers carry water.", "Solar panels supply energy."],
       "query": "water energy wind", "budget": 7},
      {"summary": "Dams store water. Solar panels supply energy.", "uncovered": ["wind"], "sources": [0, 1]})
def focused_digest(documents: list[str], query: str, budget: int = 100, k: int = 8):
    require(1 <= k <= 64 and 1 <= budget <= 8192, "Use 1–64 sentences and a 1–8192 word budget")
    sentences = _read(documents)
    terms = list(dict.fromkeys(w.term for w in _tokens(query) if w.term not in _STOP))
    require(1 <= len(terms) <= 64, "Supply 1–64 unique query terms beyond English stop words")
    vectors, idf = _vectors(sentences)
    matches = [[t for t in terms if t in v] for v in vectors]
    pool = [i for i in _unique(sentences) if matches[i]]
    selected, covered, sources = [], set(), set()
    redundancy = [0.] * len(sentences)
    remaining = budget

    def priority(i):
        # Cover new query concepts first. Then reward specificity, independent
        # source coverage and dissimilar wording. Prefer short, early ties.
        new = fsum(idf[t] for t in matches[i] if t not in covered)
        relevance = fsum(vectors[i][t] for t in matches[i])/sqrt(len(terms))
        source_gain = float(sentences[i].source not in sources)
        utility = .5*relevance + .2*source_gain - .3*redundancy[i]
        return (round(new, 12), round(utility, 12), -len(sentences[i].words), -i)

    while len(selected) < k:
        pool = [i for i in pool if len(sentences[i].words) <= remaining]
        if not pool:
            break
        best = max(pool, key=priority)
        selected.append(best)
        pool.remove(best)
        covered.update(matches[best])
        sources.add(sentences[best].source)
        remaining -= len(sentences[best].words)
        for i in pool:
            redundancy[i] = max(redundancy[i], _cosine(vectors[best], vectors[i]))
    return dict(_extract(documents, sentences, selected), sources=sorted(sources),
                matched_terms=[matches[i] for i in sorted(selected)], selection_order=selected,
                uncovered=[t for t in terms if t not in covered], absent=[t for t in terms if t not in idf],
                unused_words=remaining)


@tool("knowledge.keyword_graph",
      "Rank keywords on a sentence-bounded co-occurrence graph with inverse word-distance weights and first-mention citations",
      {"text": "Silk road. Silk thread. Silk road.", "window": 1, "k": 3},
      {"keywords": ["silk", "road", "thread"], "edges": [[0, 1, 2, 2], [0, 2, 1, 1]]})
def keyword_graph(text: str, window: int = 4, k: int = 12):
    """Edges have [keyword index, keyword index, pair count, weight].
    Rank the 512 most frequent terms at most. Window counts original words.
    """
    require(1 <= window <= 12 and 1 <= k <= 32, "Use word distance 1–12 and 1–32 keywords")
    sentences = _read([text])
    counts = Counter(t for s in sentences for t in s.content)
    require(counts, "The text needs content words beyond English stop words")
    terms = [t for t, n in counts.most_common(512)]
    ids = {term: i for i, term in enumerate(terms)}
    seen = {}
    graph = [{} for _ in ids]
    pairs = Counter()
    for sentence in sentences:
        for pos, word in enumerate(sentence.words):
            if word.term not in ids:
                continue
            i = ids[word.term]
            seen.setdefault(i, word)
            for prev in range(max(0, pos-window), pos):
                j = ids.get(sentence.words[prev].term)
                if j is None or i == j:
                    continue
                pairs[min(i, j), max(i, j)] += 1
                graph[i][j] = graph[j][i] = graph[i].get(j, 0.0)+1/(pos-prev)
    scores, stats = _walk(graph)
    order = sorted(range(len(terms)), key=lambda i: (-round(scores[i], 12), -counts[terms[i]], i))[:k]
    edges = []
    for a, b in combinations(range(len(order)), 2):
        i, j = order[a], order[b]
        if j in graph[i]:
            edges.append([a, b, pairs[min(i, j), max(i, j)], graph[i][j]])
    return dict(keywords=[terms[i] for i in order], scores=[scores[i] for i in order],
                counts=[counts[terms[i]] for i in order], edges=edges, graph=stats,
                edge_fields=["from", "to", "occurrences", "weight"], ranked_terms=len(terms),
                omitted_terms=len(counts)-len(terms),
                citations=[_cite([text], 0, seen[i].start, seen[i].end) for i in order])


@tool("knowledge.entity_links",
      "Match named entities and supplied aliases by longest token sequence and link pairs sharing a sentence with cited mentions",
      {"documents": ["Ada met Charles Babbage. Lovelace wrote notes."],
       "entities": {"Ada Lovelace": ["Ada", "Lovelace"], "Charles Babbage": []}},
      {"entities": ["Ada Lovelace", "Charles Babbage"], "counts": [2, 1], "links": [[0, 1, 1, 0]]})
def entity_links(documents: list[str], entities: dict):
    """Canonical names are included as aliases. Matching ignores punctuation
    between tokens, with greedily chosen, non-overlapping spans.
    """
    require(1 <= len(entities) <= 24, "Supply 1 to 24 names and lists of aliases")
    names = sorted(entities)
    trie = {}
    for i, name in enumerate(names):
        aliases = entities[name]
        require(type(aliases) is list and len(aliases) <= 32, "Use at most 32 aliases per name")
        for phrase in [name, *aliases]:
            require(type(phrase) is str, "Use strings as aliases")
            terms = list(_tokens(phrase))
            require(1 <= len(terms) <= 12, "Names and aliases need 1 to 12 words")
            node = trie
            for word in terms:
                node = node.setdefault(word.term, {})
            require(node.setdefault(None, i) == i, "A token sequence names two entities")
    sentences = _read(documents)
    counts = [0] * len(names)
    mentions, quotes = [], []
    links = {}
    for index, sentence in enumerate(sentences):
        words = sentence.words
        found = set()
        pos = 0
        while pos < len(words):
            node = trie
            match = None
            for j in range(pos, len(words)):
                node = node.get(words[j].term)
                if node is None:
                    break
                if None in node:
                    match = node[None], j+1
            if match is None:
                pos += 1
                continue
            entity, end = match
            require(len(mentions) < 512, "Over 512 mentions. Use fewer sources or aliases.")
            mentions.append([entity, index])
            quotes.append(_cite(documents, sentence.source, words[pos].start, words[end-1].end))
            counts[entity] += 1
            found.add(entity)
            pos = end
        for a, b in combinations(sorted(found), 2):
            links.setdefault((a, b), [0, index])[0] += 1
    return dict(entities=names, counts=counts, mentions=mentions, citations=quotes,
                mention_fields=["entity", "sentence"], links=[[a, b, *v] for (a, b), v in sorted(links.items())],
                link_fields=["entity_a", "entity_b", "shared_sentences", "first_sentence"])


@tool("knowledge.verify_citations",
      "Check exact zero-based Unicode source spans and distinguish moved quotations, ambiguous repeats and missing text",
      {"documents": ["A fresh copy."], "citations": [{"source": 0, "start": 0, "end": 5, "text": "fresh"}]},
      {"all_exact": False, "checks": [{"status": "moved", "span": [2, 7]}]})
def verify_citations(documents: list[str], citations: list[dict]):
    require(1 <= len(documents) <= 32 and 1 <= len(citations) <= 512, "Use 1–32 sources and 1–512 citations")
    checks = []
    for item in citations:
        require(type(item) is dict and set(item) == {"source", "start", "end", "text"},
                "Each citation needs source, start, end and text")
        source, start, end, quote = (item[k] for k in ("source", "start", "end", "text"))
        require(all(type(i) is int and i >= 0 for i in (source, start, end)) and start < end
                and type(quote) is str and quote, "Use nonnegative integer spans and nonempty text")
        if source >= len(documents):
            checks.append(dict(status="unknown_source"))
            continue
        text = documents[source]
        if end <= len(text) and text[start:end] == quote:
            checks.append(dict(status="exact", span=[start, end]))
            continue
        at = text.find(quote)
        if at < 0:
            checks.append(dict(status="missing"))
        elif text.find(quote, at+1) >= 0:
            checks.append(dict(status="ambiguous"))
        else:
            checks.append(dict(status="moved", span=[at, at+len(quote)]))
    exact = sum(item["status"] == "exact" for item in checks)
    return dict(all_exact=exact == len(checks), exact=exact, checks=checks)


def _metrics(matches, candidate, reference):
    return dict(matches=matches, precision=matches/candidate if candidate else 0.0,
                recall=matches/reference if reference else 0.0,
                f1=2*matches/(candidate+reference) if candidate+reference else 0.0)


@tool("knowledge.rouge",
      "Score extractive summaries against a reference using clipped unigram and bigram ROUGE plus token-sequence ROUGE-L",
      {"summary": "red red blue", "reference": "red blue green"},
      {"rouge1": {"matches": 2, "f1": 2/3}, "rouge2": {"f1": .5}, "rougeL": {"matches": 2}})
def rouge(summary: str, reference: str):
    """Single reference, no stemming or stop-word removal. Empty bigram
    denominators score zero. ROUGE-L uses whole-text token order.
    """
    a, b = ([w.term for w in _tokens(t)] for t in (summary, reference))
    require(a and b and len(a)*len(b) <= 2500000, "Require words on both sides and up to 2.5 million token pairs")
    one = sum((Counter(a) & Counter(b)).values())
    two = sum((Counter(zip(a, a[1:])) & Counter(zip(b, b[1:]))).values())
    long, short = (a, b) if len(a) >= len(b) else (b, a)
    row = [0] * (len(short)+1)
    for term in long:
        previous = 0
        for j, other in enumerate(short, 1):
            old = row[j]
            row[j] = previous+1 if term == other else max(old, row[j-1])
            previous = old
    return dict(rouge1=_metrics(one, len(a), len(b)), rouge2=_metrics(two, len(a)-1, len(b)-1),
                rougeL=_metrics(row[-1], len(a), len(b)))
