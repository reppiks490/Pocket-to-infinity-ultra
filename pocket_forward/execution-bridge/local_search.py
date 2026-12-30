"""Offline suggestions from route metadata. No executor, network, file or model dependency.

Scores are ranking hints, not probabilities or authorization. Fields can break
ties but cannot select a route without textual evidence. Only metadata is cached.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
from functools import lru_cache
import math
import re
import unicodedata

_ROUTE = re.compile(r'[a-z][a-z0-9_.-]{2,80}')
_FIELD = re.compile(r'[A-Za-z_][A-Za-z0-9_.-]{0,79}')
_WORD = re.compile(r'[a-z0-9]+')
_STOP = frozenset("""
a about an and are as at be between by can could do does for from give get has have
all each help how i if much no other thing in into is it its like me my need of on or
our out please should show some
that the their them these this those through to up use using want what when where
which will with would you your supplied optional local offline tool tools
""".split())
# Commands and generic inputs help distinguish tools but are weak evidence alone.
_WEAK = frozenset("""
add apply build calculate change check choose compare compute convert create data
detect display draw estimate example export extract file find format generate
given input list make measure output produce read record remove report result
return row run sample save select set small solve table task text turn two validate calculator simulate
value verify view write
""".split())

# Use shared vocabulary for spelling variants and common paraphrases. Keep
# conceptually different operations (e.g. writing vs reading) distinct.
_GROUPS = (
    'create build generate produce write export make save render',
    'read parse import extract load', 'verify check validate',
    'compare comparison difference diff', 'convert conversion transform',
    'color colour', 'gray grey', 'grayscale greyscale', 'normalize normalise',
    'analyze analyse analysis', 'summarize summarise summarization summarisation',
    'mean average', 'rolling moving', 'total sum', 'maximum max', 'minimum min',
    'correlation correlate', 'multiply multiplication', 'predict prediction',
    'classification classify', 'cluster clustering', 'distance separation',
    'forecast forecasting', 'amortize amortise amortization amortisation',
    'deduplicate deduplication dedupe dedup', 'loan mortgage', 'salary wage',
    'price pricing', 'stock inventory', 'meeting appointment',
    'employee staff worker', 'workday weekday', 'subtitle caption',
    'plot chart diagram graphing', 'visualize visualise visualization visualisation',
    'resize rescale resizing', 'synchronize synchronise sync',
    'spreadsheet workbook', 'powerpoint ppt pptx', 'slide slideshow',
    'colourblind colorblind colorblindness colourblindness', 'webpage website',
    'latitude lat', 'longitude lon lng', 'kilometer kilometre km',
    'meter metre', 'astronomy astronomical', 'lunar moon',
    'schedule scheduling', 'optimize optimise optimization optimisation',
    'statistics statistical stats', 'regression regress', 'outlier anomaly',
    'tokenize tokenise tokenization tokenisation', 'month monthly', 'neighbor neighbour', 'matrix matrices',
    'route routing', 'orbit orbiting orbital', 'watercolor watercolour', 'paint painting',
    'remove delete', 'repeat repeated duplicate', 'order ordering', 'change changed', 'simulate simulation', 'damping damped', 'photograph photo', 'flower floral',
)
_EQUIV = {term: group.split()[0] for group in _GROUPS for term in group.split()}

# Index extra terminology that is absent from the public descriptions. This
# only adds words to existing routes, never synthetic routes or examples.
_TERMS = {
    'cashbook.read': 'read parse bank statement ledger single currency transactions csv',
    'cashbook.monthly': 'monthly cash flow ledger spending income expenses',
    'cashbook.categories': 'spending by category ledger expenses',
    'workflow.track_map': 'gps trail hike walking cycling ride run path drawing plot route',
    'workflow.track_excel': 'gps trail spreadsheet xlsx readings',
    'workflow.track_profile': 'hike climbs hills elevation altitude ascent chart gps',
    'workflow.trim_track': 'hide cut start finish locations gps privacy home endpoints trail run',
    'track.stats': 'hike gps mileage route length pace trip',
    'track.splits': 'laps pace km miles intervals running trip',
    'track.quality': 'gaps gps bad samples jumps trip',
    'workflow.calendar_conflicts': 'appointments meetings overlap overlapping clashes collision double booking flagged',
    'workflow.calendar_free': 'available availability gaps holes between meetings appointments diary openings',
    'workflow.calendar_busy_only': 'share availability without titles private schedule freebusy',
    'workflow.calendar_agenda': 'print events diary appointments printable schedule',
    'workflow.spreadsheet_insights': 'spreadsheet xlsx audit messy quality explore interactive dashboard',
    'insights.csv_exceptions': 'unusual strange entries outliers messy issues mistakes suspect missing blank fields flag',
    'insights.csv_associations': 'spearman relationships numeric columns rank correlations',
    'insights.csv_report': 'explore filter chart messy audit',
    'workflow.png_vector': 'convert pixel raster vector vectorize vectorise icon tracing',
    'finance.loan_schedule': 'repayment payment installment payoff amortization',
    'finance.xnpv': 'npv net present value',
    'finance.cash_runway': 'burn rate',
    'finance.savings_goal': 'save savings target money month',
    'finance.break_even': 'breakeven',
    'stats.roc_auc': 'area under curve',
    'stats.wilson': 'confidence interval proportion',
    'finance.black_scholes': 'option pricing',
    'math.summary': 'statistics average median mean standard deviation stddev describe numbers',
    'math.quantile': 'percentile median calculate quartile',
    'math.sha256': 'hash checksum',
    'math.returns': 'percentage change',
    'math.linear_fit': 'linear regression trend line',
    'stats.outliers': 'interquartile range iqr unusual',
    'stats.spearman': 'rank correlation',
    'forecast.errors': 'evaluation rmse mae',
    'data.deduplicate': 'duplicate remove distinct rows records dataset filter',
    'formats.csv_audit': 'malformed verify',
    'tree.flatten': 'nested',
    'build.test_delta': 'test changes',
    'mapping.spatial_join': 'inside polygons points',
    'mapping.voronoi': 'diagram',
    'data.join': 'merge tables join keys',
    'data.csv_parse': 'comma separated file rows',
    'text.metrics': 'count words characters',
    'data.group_count': 'frequency categories',
    'data.pivot': 'pivot table reshape',
    'data.json_diff': 'changes objects',
    'retrieve.keyphrases': 'key phrases',
    'retrieve.summarize': 'summary text article document',
    'retrieve.tfidf': 'rank search documents',
    'retrieve.spelling': 'typo autocorrect spelling correction',
    'doc.xlsx_create': 'spreadsheet write excel',
    'doc.xlsx_read': 'spreadsheet read excel',
    'doc.docx_create': 'word document',
    'doc.docx_read': 'word document',
    'doc.pdf_create': 'pdf document notes',
    'doc.epub_create': 'ebook',
    'doc.pptx_create': 'presentation slide deck create',
    'doc.pptx_read': 'existing presentation slide deck',
    'doc.ics_events': 'calendar meeting appointment',
    'doc.vcard_create': 'contacts',
    'doc.vcard_index': 'contacts',
    'caption.retime': 'shift adjust timing sync delay',
    'palette.contrast': 'accessibility accessible readability ratio colors',
    'palette.vision': 'colorblind simulation blindness',
    'art.trace_svg': 'vectorize vectorise bitmap raster image',
    'art.cross_stitch': 'embroidery pattern needlework',
    'art.botanical': 'painting flowers bouquet',
    'art.watercolor': 'watercolour painting scenery',
    'raster.resize': 'image dimensions',
    'design.chart': 'graph graphing scatterplot linechart barchart',
    'plot.donut': 'doughnut pie',
    'plot.candles': 'ohlc candlestick stock price',
    'plot.gantt': 'project timeline',
    'graph.minimum_cut': 'maximum network flow',
    'layout.cargo': 'fit boxes',
    'graph.shortest_path': 'dijkstra cheapest route weighted graph algorithm',
    'graph.spanning_tree': 'mst',
    'graph.toposort': 'dependencies ordering',
    'graph.all_pairs_distance': 'floyd warshall',
    'optimize.assignment': 'hungarian',
    'dev.semver_compare': 'semantic version comparison',
    'learn.kmeans': 'k means',
    'learn.logistic': 'train regression',
    'learn.ridge': 'regularized linear model',
    'signal.spectrum': 'frequency fourier transform',
    'geo.great_circle': 'haversine coordinates gps cities distance',
    'units.convert': 'celsius fahrenheit kelvin miles kilometers pounds inches kilograms length',
    'calendar.anniversary': 'age birthday',
    'calendar.business_days': 'working days weekdays count',
    'calendar.meeting_slots': 'available free time availability',
    'solver.shift_roster': 'employee rota schedule',
    'study.flashcards': 'flash cards study revision',
    'study.review': 'flashcard review intervals',
    'site.landing_portfolio': 'website landing page',
    'site.dashboard': 'website dashboard',
    'site.quiz': 'questions test website',
    'support.net_promoter': 'nps',
    'sky.daylight': 'sun rise set time',
    'sky.lunar_phases': 'full new moon quarter',
    'sky.moon_windows': 'moonrise moonset',
    'sky.moon_position': 'time location',
    'transit.earliest': 'bus train route timetable',
    'transit.headways': 'bus train wait',
    'terrain.contour_svg': 'elevation contour map',
    'dynamics.replenishment': 'shortage',
    'dynamics.binary_orbit': 'simulate',
    'dynamics.reservoir': 'simulate overflow water',
    'dynamics.pendulum_motion': 'swing simulate damping',
    'sheet.calculate': 'spreadsheet formulas evaluate',
    'tree.redact': 'json hide sensitive fields',
}


def _singular(w):
    if w in ('news', 'series', 'species'):
        return w
    if len(w) > 4 and w.endswith('ies'):
        return w[:-3] + 'y'
    if len(w) > 4 and w.endswith(('ches', 'shes', 'xes', 'sses')):
        return w[:-2]
    if len(w) > 3 and w.endswith('s') and not w.endswith(('ss', 'us', 'is', 'ics', 'ous')):
        return w[:-1]
    return w


def _words(text):
    text = unicodedata.normalize('NFKD', text.casefold()).encode('ascii', 'ignore').decode()
    text = text.replace('power point', 'powerpoint')
    words = []
    for word in _WORD.findall(text):
        if word in _STOP or word.isdigit() or len(word) < 2 or len(word) > 64:
            continue
        stem = word if word in _EQUIV else _singular(word)
        words.append(_EQUIV.get(stem, stem))
    return tuple(words)


@lru_cache(maxsize=4096)
def _contract(name, desc, keys, required):
    if not _ROUTE.fullmatch(name):
        return None
    required = tuple(dict.fromkeys(k for k in required if type(k) is str and _FIELD.fullmatch(k)))
    valid = {k for k in keys if type(k) is str and _FIELD.fullmatch(k)}
    return name, desc, tuple(sorted(valid.union(required))), required


def _metadata(rows):
    """Copy only display strings and field *names*. Examples are not contracts."""
    docs = {}
    for row in rows:
        if (type(row) is not dict or row.get('kind', 'local_compute') != 'local_compute'
                or row.get('provider_tool') or row.get('status') == 'UNBOUND'):
            continue
        name, desc = row.get('route'), row.get('description', '')
        if type(name) is not str or type(desc) is not str:
            continue
        schema = row.get('input_schema')
        if type(schema) is dict:
            keys, required = schema.get('properties', {}), schema.get('required', [])
        else:
            keys, required = row.get('example_arguments'), []
        if type(keys) is not dict:
            keys = {}
        if type(required) is not list:
            required = []
        try:
            doc = _contract(name, desc, tuple(keys), tuple(required))
        except TypeError:  # Nested values in a malformed required list.
            continue
        if doc:
            if name in docs and docs[name] != doc:
                docs[name] = None  # Conflicting contracts are ambiguous.
            else:
                docs[name] = doc
    return tuple(doc for doc in docs.values() if doc)


def _grams(term):
    padded = '^' + term + '$'
    return {padded[i:i+3] for i in range(len(term))}


@lru_cache(maxsize=2)
def _index(docs):
    """Inverted word and character-trigram indexes shared by repeated calls."""
    postings, grams = defaultdict(list), defaultdict(list)
    names, phrases = [], []
    for i, (name, desc, fields, _) in enumerate(docs):
        prefix, _, leaf = name.rpartition('.')
        # Exclusions such as "no weather prediction" are not capabilities.
        title, body = _words(leaf), _words(re.split(r'\b(?:no|never|not)\b', desc, maxsplit=1, flags=re.I)[0])
        names.append(title)
        phrases.append(set(zip(body, body[1:])) | set(zip(title, title[1:])))
        weights = {}
        for words, weight in ((_words(' '.join(fields)), .45), (_words(prefix), .7),
                              (body, .8), (_words(_TERMS.get(name, '')), .9), (title, 1.)):
            weights.update(dict.fromkeys(words, weight))
        for word, weight in weights.items():
            postings[word].append((i, weight))
    vocabulary = sorted(postings.keys() | {w for w, v in _EQUIV.items() if v in postings})
    for word in vocabulary:
        if len(word) >= 4:
            for gram in _grams(word):
                grams[gram].append(word)
    return dict(postings), dict(grams), vocabulary, names, phrases


def _one_edit(a, b):
    """One insertion, deletion, substitution or adjacent transposition."""
    if abs(len(a)-len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = next((i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]), len(a))
    if len(a) < len(b):
        return a[i:] == b[i+1:]
    return a[i+1:] == b[i+1:] or (a[i:i+2] == b[i:i+2][::-1] and a[i+2:] == b[i+2:])


def _alternatives(word, postings, grams, vocabulary):
    if word in postings:
        return [(word, 1.)]
    if len(word) < 3:
        return []
    # Only unknown words need approximate lookup. Restrict the candidate pool
    # before checking individual edits, especially for long pasted queries.
    near = Counter(w for g in sorted(_grams(word)) for w in grams.get(g, ()))
    choices = {}
    start = bisect_left(vocabulary, word)
    for w in vocabulary[start:start+12] if len(word) >= 4 else ():
        if not w.startswith(word):
            break
        if len(word)*2 >= len(w):
            choices[w] = .68 + .17 * len(word)/len(w)
    for w, common in near.most_common(32):
        similarity = 2 * common / (len(word) + len(w))
        if (len(word) >= 5 or len(word) == 3 and len(w) == 4) and _one_edit(word, w):
            choices[w] = .87
        elif len(word) >= 7 and similarity >= .7 and abs(len(word) - len(w)) <= 1:
            choices[w] = max(choices.get(w, 0), similarity * .88)
    normalized = {}
    for spelling, score in choices.items():
        key = _EQUIV.get(spelling, spelling)
        normalized[key] = max(normalized.get(key, 0), score)
    return sorted(normalized.items(), key=lambda x: (-x[1], x[0]))[:8]


def _suggestion(doc, fields, score, reasons):
    route, desc, keys, required = doc
    matched = sorted(fields.intersection(keys))
    missing = [key for key in required if key not in fields]
    if matched:
        reasons.append('Matching inputs include ' + ', '.join(matched[:5]))
        if score < 100:
            score = min(99, score + 4*len(matched)/(len(fields)+len(missing)))
    return dict(route=route, description=desc, score=round(score, 2),
                reasons=reasons, matched=matched, missing=missing)


def search(rows: list[dict], query: str, fields: list[str] | None = None, limit: int = 8) -> list[dict]:
    """Rank local inventory rows. Rows without kind must already be local-only.

    Return at most 50 suggestions with a score from 0 to 100. Only a literal
    route identifier scores 100. Unsupported queries have no fallback route.
    """
    if (type(query) is not str or not 0 < len(query) <= 512 or type(limit) is not int or limit < 1
            or fields is not None and (type(fields) is not list or len(fields) > 128
                or any(type(k) is not str or not _FIELD.fullmatch(k) for k in fields))):
        return []
    query = query.strip().casefold()
    if not query:
        return []
    supplied = set(fields or ())
    try:
        rows = iter(rows)
    except TypeError:
        return []
    docs = _metadata(rows)
    for doc in docs:
        if query == doc[0]:
            return [_suggestion(doc, supplied, 100, ['Exact route name'])]
    namespace = ''
    if '.' in query and _ROUTE.fullmatch(query):
        prefix = [doc for doc in docs if doc[0].startswith(query)]
        if prefix:
            result = [_suggestion(doc, supplied, 90, ['Route name starts with this prefix']) for doc in prefix]
            result.sort(key=lambda item: (-item['score'], item['route']))
            return result[:min(limit, 50)]
        namespace, _, query = query.rpartition('.')
        namespace += '.'
        if not any(doc[0].startswith(namespace) for doc in docs):
            return []
    words = tuple(dict.fromkeys(_words(query)))
    if not words or len(words) > 32 or not docs:
        return []
    postings, grams, vocabulary, names, phrases = _index(docs)
    hits = defaultdict(dict)
    weights = {}
    for word in words:
        choices = _alternatives(word, postings, grams, vocabulary)
        frequency = sum(len(postings[w]) for w, _ in choices)
        # Less frequent vocabulary is more discriminating. Limit the effect
        # of rare names and of words absent from the inventory.
        weight = 1 + .22 * math.log((len(docs)+1)/(min(frequency, len(docs))+1)) if frequency else 1
        weights[word] = .55 if word in _WEAK else weight
        for alternative, similarity in choices:
            for i, strength in postings[alternative]:
                if namespace and not docs[i][0].startswith(namespace):
                    continue
                quality = similarity * strength
                if word not in hits[i] or quality > hits[i][word][0]:
                    hits[i][word] = (quality, alternative, strength)
    denominator = sum(weights.values())
    meaningful = sum(w not in _WEAK for w in words)
    # An unsupported live action is not a match for a similarly named local
    # calculation. Require direct evidence, never typo or prefix expansion.
    actions = set(words).intersection({'buy', 'fetch', 'install', 'live', 'send', 'upload'})
    # A single-currency ledger describes an input constraint. It cannot
    # convert amounts, supply exchange rates or infer a second currency.
    if 'currency' in words:
        actions.update({'currency', 'convert', 'exchange'}.intersection(words))
    results = []
    for i, evidence in hits.items():
        # For an explicit identifier, never replace a missing operation with
        # a different operation merely sharing some name or description words.
        if namespace and any(w not in evidence or evidence[w][2] != 1 for w in words):
            continue
        if any(w not in evidence or evidence[w][1] != w for w in actions):
            continue
        strong = [w for w, (_, _, strength) in evidence.items() if w not in _WEAK and strength > .45]
        if not any(len(w) >= 4 or w in postings for w in strong):
            continue
        if len(strong)*3 < meaningful or (meaningful >= 2 and len(evidence) < 2):
            continue
        found = [v[1] for v in evidence.values()]
        name = names[i]
        coverage = sum(weights[w]*v[0] for w, v in evidence.items()) / denominator
        title = len(set(name).intersection(found))/max(1, len(set(name)))
        pairs = sum((a, b) in phrases[i] for a, b in zip(words, words[1:]))
        score = 76*coverage + 12*title + 7*pairs/max(1, len(words)-1)
        if any(w in _WEAK for w in words) and all(w not in _WEAK for w in evidence):
            score -= 4
        if score < 30:
            continue
        reasons = []
        for label, terms in (
                ('Name matches ', [v for w, (_, v, s) in evidence.items() if w == v and s == 1]),
                ('Related terms include ', [v for w, (_, v, s) in evidence.items() if w == v and s != 1]),
                ('Close spelling of ', [v for w, (_, v, _) in evidence.items() if w != v])):
            if terms:
                reasons.append(label + ', '.join(terms[:5]))
        results.append(_suggestion(docs[i], supplied, score, reasons))
    results.sort(key=lambda item: (-item['score'], item['route']))
    if not results:
        return []
    threshold = .55 * results[0]['score']
    return [item for item in results[:min(limit, 50)] if item['score'] >= threshold]
