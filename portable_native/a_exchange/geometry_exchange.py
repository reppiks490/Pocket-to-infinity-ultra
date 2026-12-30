"""Owner provided generic literal WKT, point and mesh interchange; no network or path inputs."""
import math,re,struct
from decimal import Decimal
from .core import tool,require,artifact
from .exchange import _text,_json,_XML,_esc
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
