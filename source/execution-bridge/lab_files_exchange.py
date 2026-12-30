"""Literal interchange formats. No evaluation, network calls or path inputs."""
import datetime
import html
import io
import json
import math
import plistlib
import re
import struct
from decimal import Decimal

from lab_core import artifact, require, tool
from lab_files import _XML, _esc, _check_table, _TABLE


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


_PLACES = {'places': [['Pier', -122.4, 37.8], ['Gate', -122.48, 37.82]]}


def _places(rows):
    require(rows, 'Provide place rows')
    for row in rows:
        require(type(row) is list and len(row) == 3 and all(type(x) in (int, float) for x in row[1:])
                and abs(row[1]) <= 180 and abs(row[2]) <= 90, 'Use name, longitude and latitude in degrees')
        _text(row[0])


@tool('exchange.geojson', 'Create a GeoJSON point feature collection and coordinate bounds from named longitude and latitude pairs.',
      _PLACES, {'bbox': [-122.48, 37.8, -122.4, 37.82]})
def geojson(places: list) -> dict:
    _places(places)
    _, lon, lat = zip(*places)
    bbox = [min(lon), min(lat), max(lon), max(lat)]
    features = [{'type': 'Feature', 'properties': {'name': s}, 'geometry': {'type': 'Point', 'coordinates': [x, y]}}
                for s, x, y in places]
    data = {'type': 'FeatureCollection', 'features': features, 'bbox': bbox}
    return artifact('sites.geojson', 'application/geo+json', _json(data), features=len(features), bbox=bbox)


@tool('exchange.geojson_read', 'Extract named WGS84 2D points from a GeoJSON feature collection into tabular rows.',
      {'collection': {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {'name': 'Park'},
                        'geometry': {'type': 'Point', 'coordinates': [5, 6]}}]}}, {'places': [['Park', 5, 6]]})
def geojson_read(collection: dict, label: str = 'name') -> dict:
    require(collection.get('type') == 'FeatureCollection' and type(collection.get('features')) is list,
            'Supply a GeoJSON FeatureCollection')
    places = []
    for f in collection['features']:
        require(type(f) is dict and f.get('type') == 'Feature' and type(f.get('geometry')) is dict
                and f['geometry'].get('type') == 'Point' and type(f['geometry'].get('coordinates')) is list and
                type(f.get('properties')) is dict and label in f['properties'], 'Need Point features with label property')
        places.append([f['properties'][label], *f['geometry']['coordinates']])
    _places(places)
    return {'places': places, 'count': len(places)}


@tool('exchange.kml_route', 'Create a KML tour path joining named placemarks, optionally returning to its starting point.',
      {**_PLACES, 'close': True}, {'placemarks': 2, 'segments': 2})
def kml_route(places: list, close: bool = False) -> dict:
    _places(places)
    require(len(places) >= 2, 'Need at least two places')
    points = [f'{x},{y},0' for _, x, y in places]
    body = ''.join(f'<Placemark><name>{_esc(s)}</name><Point><coordinates>{p}</coordinates></Point></Placemark>'
                   for (s, _, _), p in zip(places, points))
    if close and points[0] != points[-1]:
        points.append(points[0])
    data = (_XML + '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>' + body +
            '<Placemark><name>Route</name><LineString><tessellate>1</tessellate><coordinates>' +
            ' '.join(points) + '</coordinates></LineString></Placemark></Document></kml>')
    return artifact('tour.kml', 'application/vnd.google-earth.kml+xml', data,
                    placemarks=len(places), segments=len(points)-1)


def _decimal(n):
    return format(Decimal(str(n)), 'f')


@tool('exchange.gpx_track', 'Write a GPX 1.1 hiking track from longitude, latitude and optional elevation in metres.',
      {'track': [[1, 35, 15], [1.01, 35.02, 36]]}, {'points': 2, 'elevations': 2})
def gpx_track(track: list[list[float]], title: str = 'Track') -> dict:
    require(len(track) >= 2, 'Use two or more track points')
    nodes = []
    for p in track:
        require(len(p) in (2, 3) and -180 <= p[0] < 180 and abs(p[1]) <= 90, 'Invalid GPX coordinate')
        ele = f'<ele>{_decimal(p[2])}</ele>' if len(p) == 3 else ''
        nodes.append(f'<trkpt lat="{_decimal(p[1])}" lon="{_decimal(p[0])}">{ele}</trkpt>')
    data = (_XML + '<gpx version="1.1" creator="Pocket" xmlns="http://www.topografix.com/GPX/1/1">'
            f'<trk><name>{_esc(title)}</name><trkseg>{"".join(nodes)}</trkseg></trk></gpx>')
    return artifact('track.gpx', 'application/gpx+xml', data, points=len(track), elevations=sum(len(p)==3 for p in track))


@tool('exchange.wkt_read', 'Decode simple 2D Well Known Text POINT, LINESTRING or single-ring POLYGON geometry.',
      {'text': 'LINESTRING(0 5, 3.5 7)'}, {'kind': 'LINESTRING', 'points': [[0, 5], [3.5, 7]]})
def wkt_read(text: str) -> dict:
    name, sep, rest = text.strip().partition('(')
    kind = name.strip().upper()
    require(kind in ('POINT', 'LINESTRING', 'POLYGON') and sep and rest.endswith(')'), 'Unsupported WKT')
    inner = rest[:-1].strip()
    if kind == 'POLYGON':
        require(inner.startswith('(') and inner.endswith(')'), 'Expected polygon ring')
        inner = inner[1:-1]
    pts = []
    for pair in inner.split(','):
        xy = pair.split()
        require(len(xy) == 2 and all(re.fullmatch(r'[-+0-9.eE]+', x) for x in xy), 'Use 2D coordinates')
        p = list(map(float, xy))
        require(all(abs(v) <= 1e12 for v in p), 'Coordinates out of range')
        pts.append(p)
    require(len(pts) <= 512 and {'POINT': len(pts) == 1, 'LINESTRING': len(pts) >= 2,
            'POLYGON': len(pts) >= 4 and pts[0] == pts[-1]}[kind], 'Check point count and polygon closure')
    return {'kind': kind, 'points': pts, 'vertices': len(pts)}


_MESH = {'vertices': [[0, 0, 0], [1, 0, 0], [0, 1, 0]], 'triangles': [[0, 1, 2]]}


def _mesh(vertices, triangles):
    require(vertices and triangles and all(len(p) == 3 for p in vertices), 'Supply 3D vertices and triangles')
    require(all(len(t) == len(set(t)) == 3 and min(t) >= 0 and max(t) < len(vertices) for t in triangles),
            'Each triangle needs three distinct zero-based vertex indices')


@tool('exchange.obj_mesh', 'Write a Wavefront OBJ triangle mesh with indexed faces from zero-based triangles and xyz vertices.',
      _MESH, {'vertices': 3, 'faces': 1})
def obj_mesh(vertices: list[list[float]], triangles: list[list[int]]) -> dict:
    _mesh(vertices, triangles)
    lines = ['v ' + ' '.join(map(str, p)) for p in vertices]
    lines += ['f ' + ' '.join(str(i+1) for i in t) for t in triangles]
    return artifact('surface.obj', 'model/obj', '\n'.join(lines)+'\n', vertices=len(vertices), faces=len(triangles))


@tool('exchange.stl_mesh', 'Build binary STL facets from xyz vertices and zero-based triangles with computed unit normals.',
      _MESH, {'facets': 1, 'bytes': 134})
def stl_mesh(vertices: list[list[float]], triangles: list[list[int]]) -> dict:
    _mesh(vertices, triangles)
    data = bytearray(struct.pack('<80sI', b'Pocket STL', len(triangles)))
    for t in triangles:
        a, b, c = [struct.unpack('<3f', struct.pack('<3f', *vertices[i])) for i in t]
        u, v = [[y-x for x, y in zip(a, p)] for p in [b, c]]
        normal = [u[i-2]*v[i-1] - u[i-1]*v[i-2] for i in range(3)]
        length = math.hypot(*normal)
        require(length > 0, 'Degenerate triangle at STL precision')
        data.extend(struct.pack('<12fH', *(x/length for x in normal), *a, *b, *c, 0))
    return artifact('surface.stl', 'model/stl', data, facets=len(triangles))


@tool('exchange.ply_cloud', 'Export a colored PLY point cloud from XYZ positions and matching 8-bit RGB samples.',
      {'points': [[1, 2, 3], [3, 5, 7]], 'rgb': [[255, 0, 0], [0, 255, 0]]}, {'points': 2, 'colors': 2})
def ply_cloud(points: list[list[float]], rgb: list[list[int]]) -> dict:
    require(len(points) == len(rgb) > 0 and all(len(p) == 3 for p in points)
            and all(len(c) == 3 and min(c) >= 0 and max(c) <= 255 for c in rgb), 'Match XYZ points to RGB triples')
    header = (f'ply\nformat ascii 1.0\nelement vertex {len(points)}\nproperty double x\nproperty double y\n'
              'property double z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n')
    data = ''.join(' '.join(map(str, p+c)) + '\n' for p, c in zip(points, rgb))
    return artifact('cloud.ply', 'application/octet-stream', header + data,
                    points=len(points), colors=len(set(map(tuple, rgb))))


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
    from lab_core import inspect_value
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


@tool('exchange.plist', 'Encode nested JSON settings as an Apple binary property list with sorted keys.',
      {'settings': {'Enabled': True, 'Scales': [1, 2, 3]}}, {'keys': ['Enabled', 'Scales']})
def plist(settings: dict) -> dict:
    def check(v):
        require(v is not None, 'Property list values cannot be null')
        if type(v) in (dict, list):
            for item in (v.values() if type(v) is dict else v):
                check(item)
    check(settings)
    return artifact('settings.plist', 'application/x-plist',
                    plistlib.dumps(settings, fmt=plistlib.FMT_BINARY), keys=sorted(settings))


@tool('exchange.ini_read', 'Read INI settings as case-sensitive text with inherited defaults and no interpolation.',
      {'text': '[DEFAULT]\nwidth=20\n[Card]\nHeight=30'}, {'sections': {'Card': {'width': '20', 'Height': '30'}}})
def ini_read(text: str) -> dict:
    import configparser
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    try:
        parser.read_string(text)
    except configparser.Error:
        require(False, 'Malformed INI or duplicate entry')
    names = parser.sections()
    defaults = parser.defaults()
    require(names and len(names) <= 256 and len(names) * sum(len(k)+len(v) for k, v in defaults.items()) <= 50000,
            'Use 1–256 sections and smaller inherited defaults')
    return {'sections': {k: dict(parser.items(k)) for k in names}, 'defaults': defaults}


@tool('exchange.toml', 'Render simple TOML settings from a mapping of sections to scalar values and flat arrays.',
      {'sections': {'layout': {'width': 18, 'labels': ['A', 'B']}}}, {'sections': 1, 'fields': 2})
def toml(sections: dict) -> dict:
    def scalar(v):
        return type(v) in (int, float, bool, str)
    require(sections, 'Provide one or more sections')
    lines, fields = [], 0
    for name, data in sections.items():
        require(type(data) is dict and data, 'Each section needs a settings dictionary')
        lines.append('[' + _json(_text(name)) + ']')
        for k, v in data.items():
            require(scalar(v) or type(v) is list and all(map(scalar, v)), 'Use scalar values or flat arrays')
            lines.append(_json(_text(k)) + ' = ' + _json(v).replace('\x7f', r'\u007f'))
            fields += 1
        lines.append('')
    return artifact('settings.toml', 'application/toml', '\n'.join(lines), sections=len(sections), fields=fields)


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


@tool('exchange.dbf', 'Create a dBASE III DBF attribute table with automatically sized ASCII text fields.',
      _TABLE, {'recordWidth': 4, 'records': 2})
def dbf(headers: list[str], rows: list) -> dict:
    rows = _check_table(headers, rows)
    require(len(set(k.upper() for k in headers)) == len(headers) and
            all(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,9}', k) for k in headers), 'Use distinct 1–10 character field names')
    data = [['' if x is None else str(x) for x in r] for r in rows]
    require(all(x.isascii() and x.isprintable() and len(x) <= 254 for row in data for x in row),
            'Use printable ASCII values up to 254 characters')
    widths = [max(1, max(map(len, col))) for col in zip(*data)]
    width = 1 + sum(widths)
    require(width <= 4000 and width * len(rows) <= 85000, 'Table too large for fixed-width DBF export')
    out = bytearray(struct.pack('<BBBBIHH20x', 3, 100, 1, 1, len(rows), 33+32*len(headers), width))
    for key, n in zip(headers, widths):
        out.extend(struct.pack('<11sc4xB15x', key.upper().encode(), b'C', n))
    out.append(13)
    for row in data:
        out.extend(b' ' + b''.join(s.encode().ljust(n) for s, n in zip(row, widths)))
    out.append(26)
    return artifact('attributes.dbf', 'application/octet-stream', out, records=len(rows), recordWidth=width)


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
