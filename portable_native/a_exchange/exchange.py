"""Owner supplied A branch literal exchange operations; selected isolated source."""
import html,json,re
from .core import artifact,require,tool
_XML = '<?xml version="1.0" encoding="UTF-8"?>'

def _esc(value):
    s = str(value)
    require(not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]', s),
            'Unsupported control character')
    return html.escape(s)

def _text(s):
    require(type(s) is str and s.strip() and all(c.isprintable() for c in s),
            'Expected printable, single-line text')
    return s

def _json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))

_REF = {'articles': [{'title': 'Ocean notes', 'year': 2024, 'authors': ['Lin, Wei', 'Lee, Ji'],
                      'journal': 'Field Review', 'doi': '10.5555/example'}]}

def _articles(items):
    require(items, 'Provide article records')
    for row in items:
        require(type(row) is dict and {'title', 'year', 'authors', 'journal'} <= row.keys() <=
                {'title', 'year', 'authors', 'journal', 'doi'}, 'Use title, year, authors, journal and optional doi')
        require(type(row['year']) is int and 1 <= row['year'] <= 9999, 'Invalid publication year')
        require(type(row['authors']) is list and row['authors'], 'Supply at least one author name')
        for v in [row['title'], row['journal'], *row['authors']]:
            _text(v)
        if 'doi' in row:
            require(re.fullmatch(r'10\.[0-9]{4,9}/\S+', _text(row['doi'])), 'Supply bare DOI, for example 10.5555/example')

@tool('exchange.ris_create', 'Create a RIS journal bibliography for reference managers, retaining repeated authors and DOIs.',
      _REF, {'entries': 1, 'authors': 2})
def ris_create(articles: list) -> dict:
    _articles(articles)
    lines = []
    for row in articles:
        lines.extend(['TY  - JOUR', 'TI  - ' + row['title'], 'JO  - ' + row['journal'], 'PY  - ' + str(row['year'])])
        lines.extend('AU  - ' + s for s in row['authors'])
        if 'doi' in row:
            lines.append('DO  - ' + row['doi'])
        lines.extend(['ER  - ', ''])
    return artifact('references.ris', 'application/x-research-info-systems', '\r\n'.join(lines),
                    entries=len(articles), authors=sum(len(x['authors']) for x in articles))

@tool('exchange.ris_read', 'Parse RIS tagged records into arrays by tag, preserving unknown fields and repeated names.',
      {'text': 'TY  - JOUR\nAU  - Lee\nAU  - Kim\nER  - '},
      {'records': [{'TY': ['JOUR'], 'AU': ['Lee', 'Kim']}]})
def ris_read(text: str) -> dict:
    records, current = [], {}
    for line in text.splitlines():
        if not line.strip():
            continue
        match = re.fullmatch('([A-Z][A-Z0-9])  - ?(.*)', line)
        if not match and line[0].isspace() and current:
            current[tag][-1] += '\n' + line.strip()
            continue
        require(match, 'Expected a RIS field')
        tag, value = match.groups()
        require(bool(current) != (tag == 'TY'), 'Begin with TY and end with ER')
        if tag == 'ER':
            records.append(current)
            current = {}
        else:
            current.setdefault(tag, []).append(value)
    require(records and not current, 'Missing RIS record or end marker')
    return {'records': records, 'entries': len(records)}

@tool('exchange.csl_json', 'Convert journal references to CSL JSON with structured family and given names or literal authors.',
      _REF, {'entries': 1, 'structuredNames': 2})
def csl_json(articles: list) -> dict:
    _articles(articles)
    records, structured = [], 0
    for i, item in enumerate(articles, 1):
        authors = []
        for s in item['authors']:
            family, _, given = s.partition(',')
            if family.strip() and given.strip():
                authors.append({'family': family.strip(), 'given': given.strip()})
                structured += 1
            else:
                authors.append({'literal': s})
        row = {'type': 'article-journal', 'id': f'ref{i}', 'author': authors, 'title': item['title'],
               'container-title': item['journal'], 'issued': {'date-parts': [[item['year']]]}}
        if 'doi' in item:
            row['DOI'] = item['doi']
        records.append(row)
    return artifact('references.json', 'application/vnd.citationstyles.csl+json', _json(records),
                    entries=len(records), structuredNames=structured)

@tool('exchange.bibtex', 'Build a BibTeX journal library with sequential citation keys from plain reference fields.',
      _REF, {'entries': 1, 'keys': ['ref1']})
def bibtex(articles: list) -> dict:
    _articles(articles)
    def tex(s):
        require(not any(c in s for c in '{}\\^~'), 'Supply plain text without TeX control syntax')
        return re.sub(r'([&%$#_])', r'\\\1', s)
    blocks, keys = [], []
    for i, item in enumerate(articles, 1):
        key = f'ref{i}'
        keys.append(key)
        fields = {'title': tex(item['title']), 'author': ' and '.join(tex(s) for s in item['authors']),
                  'journal': tex(item['journal']), 'year': str(item['year'])}
        if 'doi' in item:
            fields['doi'] = tex(item['doi'])
        data = ',\n'.join('  ' + k + ' = {' + v + '}' for k, v in fields.items())
        blocks.append('@article{' + key + ',\n' + data + '\n}\n')
    return artifact('references.bib', 'application/x-bibtex', '\n'.join(blocks), entries=len(blocks), keys=keys)

@tool('exchange.graphml', 'Write a labeled directed or undirected GraphML network with optional numeric edge weights.',
      {'edges': [['A', 'B', 2], ['B', 'C', 4]]}, {'nodes': 3, 'edges': 2, 'weight': 6})
def graphml(edges: list, directed: bool = True) -> dict:
    require(edges, 'Provide an edge list')
    nodes, links, weight = {}, [], 0
    for i, row in enumerate(edges):
        require(type(row) is list and len(row) in (2, 3), 'Use source, target and optional weight')
        a, b = [nodes.setdefault(_text(s), f'n{len(nodes)}') for s in row[:2]]
        w = row[2] if len(row) == 3 else 1
        require(type(w) in (int, float), 'Expected numeric edge weight')
        weight += w
        links.append(f'<edge id="e{i}" source="{a}" target="{b}"><data key="w">{w}</data></edge>')
    kind = 'directed' if directed else 'undirected'
    data = (_XML + '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">'
            '<key id="l" for="node" attr.name="label" attr.type="string"/>'
            '<key id="w" for="edge" attr.name="weight" attr.type="double"/>'
            f'<graph edgedefault="{kind}">' +
            ''.join(f'<node id="{key}"><data key="l">{_esc(name)}</data></node>' for name, key in nodes.items()) +
            ''.join(links) + '</graph></graphml>')
    return artifact('network.graphml', 'application/graphml+xml', data, nodes=len(nodes), edges=len(links), weight=weight)

@tool('exchange.matrix_market', 'Encode a numeric matrix as a sparse Matrix Market real coordinate file, omitting zeros.',
      {'matrix': [[0, 0, 3], [2, 0, 0]]}, {'nonzero': 2, 'shape': [2, 3]})
def matrix_market(matrix: list[list[float]]) -> dict:
    require(matrix and matrix[0] and all(len(row) == len(matrix[0]) for row in matrix), 'Supply a rectangular array')
    data = [f'{i} {j} {x}\n' for i, row in enumerate(matrix, 1) for j, x in enumerate(row, 1) if x]
    text = f'%%MatrixMarket matrix coordinate real general\n{len(matrix)} {len(matrix[0])} {len(data)}\n'
    return artifact('matrix.mtx', 'text/plain', text + ''.join(data), nonzero=len(data), shape=[len(matrix), len(matrix[0])])

@tool('exchange.matrix_read', 'Read a Matrix Market real general coordinate matrix, summing duplicate entries.',
      {'text': '%%MatrixMarket matrix coordinate real general\n2 2 2\n1 2 1.5\n1 2 2'},
      {'matrix': [[0, 3.5], [0, 0]]})
def matrix_read(text: str) -> dict:
    lines = text.splitlines()
    require(lines and lines[0].lower().split() == ['%%matrixmarket', 'matrix', 'coordinate', 'real', 'general'],
            'Expect Matrix Market real general coordinate form')
    data = [line.split() for line in lines[1:] if line.strip() and not line.startswith('%')]
    require(data and all(len(row) == 3 for row in data), 'Expected triplets')
    h, w, n = map(int, data[0])
    require(1 <= w <= 512 and 1 <= h <= 512 and w*h <= 4096 and n == len(data)-1, 'Check dimensions and triplet count')
    matrix = [[0.0]*w for _ in range(h)]
    for a, b, x in data[1:]:
        i, j, value = int(a), int(b), float(x)
        require(1 <= i <= h and 1 <= j <= w and abs(value) <= 1e12, 'Invalid index or value')
        matrix[i-1][j-1] += value
    return {'matrix': matrix, 'shape': [h, w], 'triplets': n}

_RECORDS = [{'site': 'Oak', 'count': 7}, {'site': 'Pine', 'count': 12}]

@tool('exchange.jsonl_create', 'Serialize records as compact UTF-8 newline-delimited JSON for streaming imports.',
      {'rows': _RECORDS}, {'records': 2, 'fields': ['count', 'site']})
def jsonl_create(rows: list) -> dict:
    require(rows and all(type(r) is dict for r in rows), 'Use an array of records')
    data = ''.join(_json(row) + '\n' for row in rows)
    return artifact('records.jsonl', 'application/x-ndjson', data, records=len(rows),
                    fields=sorted({k for row in rows for k in row}))

@tool('exchange.jsonl_read', 'Read a JSON Lines object stream into records and identify lines with missing fields.',
      {'text': '{"site":"Oak","n":7}\n{"site":"Pine"}'}, {'records': 2, 'incompleteLines': [2]})
def jsonl_read(text: str) -> dict:
    from .core import inspect_value
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), 'Duplicate JSON key')
        return obj
    rows = []
    for line in text.strip('\r\n').split('\n'):
        require(len(rows) < 512, 'Limit to 512 lines')
        item = json.loads(line, object_pairs_hook=unique)
        require(type(item) is dict, 'Each JSON line must be an object')
        inspect_value(item, {}, 'record')
        rows.append(item)
    keys = {k for row in rows for k in row}
    return {'rows': rows, 'records': len(rows), 'columns': sorted(keys),
            'incompleteLines': [i for i, row in enumerate(rows, 1) if row.keys() != keys]}

@tool('exchange.fixed_width', 'Parse fixed-width records using Unicode character column widths and trim field padding.',
      {'text': 'Oak  12\nPine  7', 'widths': [5, 2]}, {'rows': [['Oak', '12'], ['Pine', '7']]})
def fixed_width(text: str, widths: list[int]) -> dict:
    lines = text.splitlines()
    require(1 <= len(lines) <= 512 and widths and min(widths) >= 1 and len(lines)*len(widths) <= 5000,
            'Provide positive widths with at most 512 rows and 5000 fields')
    require(all(len(line) == sum(widths) for line in lines), 'Record length must equal the sum of widths')
    spans = []
    pos = 0
    for n in widths:
        spans.append((pos, pos+n))
        pos += n
    return {'rows': [[line[a:b].strip() for a, b in spans] for line in lines],
            'columns': len(widths), 'recordWidth': pos}

_TRANSLATION = {'source': 'en', 'target': 'fr', 'pairs': [['Light', 'Lumière'], ['Map', 'Carte']]}

def _translations(source, target, pairs):
    require(all(re.fullmatch(r'[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*', lang) and len(lang) <= 30
                for lang in (source, target)) and source.lower() != target.lower(), 'Provide two distinct language tags')
    require(pairs and all(type(row) is list and len(row) == 2 and
                          all(type(s) is str and s.strip() for s in row) for row in pairs),
            'Use source and target text pairs')

@tool('exchange.tmx', 'Export bilingual segments as a TMX 1.4 translation memory with per-segment language tags.',
      _TRANSLATION, {'units': 2, 'segments': 4})
def tmx(source: str, target: str, pairs: list) -> dict:
    _translations(source, target, pairs)
    units = ''.join(f'<tu><tuv xml:lang="{source}"><seg>{_esc(a)}</seg></tuv>'
                    f'<tuv xml:lang="{target}"><seg>{_esc(b)}</seg></tuv></tu>' for a, b in pairs)
    text = (_XML + '<tmx version="1.4"><header creationtool="Pocket" creationtoolversion="1" segtype="sentence" '
            f'o-tmf="plain" adminlang="en" srclang="{source}" datatype="plaintext"/><body>{units}</body></tmx>')
    return artifact('memory.tmx', 'application/xml', text, units=len(pairs), segments=len(pairs)*2)

@tool('exchange.xliff', 'Package translations as an XLIFF 1.2 localization file with unique numbered trans-units.',
      _TRANSLATION, {'units': 2, 'target': 'fr'})
def xliff(source: str, target: str, pairs: list) -> dict:
    _translations(source, target, pairs)
    units = ''.join(f'<trans-unit id="{i}"><source>{_esc(a)}</source><target>{_esc(b)}</target></trans-unit>'
                    for i, (a, b) in enumerate(pairs, 1))
    text = (_XML + '<xliff xmlns="urn:oasis:names:tc:xliff:document:1.2" version="1.2">'
            f'<file original="strings" source-language="{source}" target-language="{target}" datatype="plaintext">'
            f'<body>{units}</body></file></xliff>')
    return artifact('strings.xlf', 'application/xliff+xml', text, units=len(pairs), target=target)

@tool('exchange.gettext', 'Write a UTF-8 GNU gettext PO catalog from distinct singular message translations.',
      {'language': 'fr', 'pairs': _TRANSLATION['pairs']}, {'messages': 2, 'language': 'fr'})
def gettext(language: str, pairs: list) -> dict:
    require(re.fullmatch(r'[a-z]{2,3}(?:_[A-Z]{2})?', language), 'Use language code like fr or pt_BR')
    require(pairs and all(type(row) is list and len(row) == 2 and all(type(s) is str and '\0' not in s for s in row)
                          and row[0].strip() for row in pairs), 'Use message and translation pairs')
    require(len({x[0] for x in pairs}) == len(pairs), 'Provide distinct source messages')
    head = f'Language: {language}\nContent-Type: text/plain; charset=UTF-8\nContent-Transfer-Encoding: 8bit\n'
    body = '\n'.join(f'msgid {_json(a)}\nmsgstr {_json(b)}\n' for a, b in [('', head), *pairs])
    return artifact('messages.po', 'text/x-gettext-translation', body, messages=len(pairs), language=language)

@tool('exchange.translation_check', 'Compare named brace placeholders, blank strings and missing or extra translation keys.',
      {'original': {'title': 'Hello {name}', 'day': 'Monday'}, 'translation': {'title': 'Salut {nom}'}},
      {'missing': ['day'], 'placeholderMismatch': ['title']})
def translation_check(original: dict, translation: dict) -> dict:
    require(original and all(type(v) is str for obj in (original, translation) for v in obj.values()),
            'Supply text dictionaries')
    def marks(s):
        return sorted(re.findall(r'(?<!\{)\{[a-zA-Z_][a-zA-Z_0-9]*\}(?!\})', s))
    return {'missing': sorted(original.keys()-translation.keys()), 'extra': sorted(translation.keys()-original.keys()),
            'empty': sorted(k for k, v in translation.items() if not v.strip()),
            'placeholderMismatch': sorted(k for k in original.keys() & translation.keys()
                                           if marks(original[k]) != marks(translation[k]))}
