"""Geometric, physical and portable file invariants on small synthetic surfaces."""
import base64
from collections import Counter
import hashlib
import math
import random
import struct
import unittest
import xml.etree.ElementTree as ET
import zlib

from pocket_executor import Executor
from lab_core import Refused, TOOLS


def setUpModule():
    Executor()
    global terrain
    import lab_terrain as terrain


def payload(result):
    data = base64.b64decode(result["file"]["base64"], validate=True)
    if len(data) != result["bytes"] or hashlib.sha256(data).hexdigest() != result["sha256"]:
        raise AssertionError("Invalid artifact envelope")
    return data


def decode_png(result):
    raw = payload(result)
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AssertionError("Invalid PNG signature")
    pos, chunks = 8, {}
    while pos < len(raw):
        length, key = struct.unpack_from(">I4s", raw, pos)
        pos += 8
        data = raw[pos:pos+length]
        crc, = struct.unpack_from(">I", raw, pos+length)
        if zlib.crc32(key+data) != crc:
            raise AssertionError("Invalid PNG checksum")
        chunks[key] = data
        pos += length+4
    w, h, bits, color, compression, filt, interlace = struct.unpack(">2I5B", chunks[b"IHDR"])
    if (bits, compression, filt, interlace, chunks[b"IEND"]) != (8, 0, 0, 0, b""):
        raise AssertionError("Unexpected PNG header")
    body = zlib.decompress(chunks[b"IDAT"])
    width = w * {0: 1, 2: 3}[color]
    if len(body) != (width+1)*h or any(body[::width+1]):
        raise AssertionError("Invalid PNG scanlines")
    return [list(body[i+1:i+1+width]) for i in range(0, len(body), width+1)]


class TerrainTests(unittest.TestCase):
    def test_saddles_and_tangencies(self):
        def segments(grid):
            layer = terrain.contours(grid, [0])["layers"][0]
            return {frozenset(map(tuple, p)) for p in layer["paths"]}
        self.assertEqual(segments([[1, -1], [-1, 1]]),
                         {frozenset(((.5, 0), (.5, 1))), frozenset(((0, .5), (1, .5)))})
        self.assertEqual(segments([[1, -3], [-15, 45]]),
                         {frozenset(((.25, 0), (.25, 1))), frozenset(((0, .0625), (1, .0625)))})
        self.assertIn(frozenset(((.75, 0), (1, .25))), segments([[3, -1], [-1, 3]]))
        self.assertIn(frozenset(((.25, 0), (0, .25))), segments([[1, -3], [-3, 1]]))
        # The mean of these corners is positive, but the bilinear saddle is negative.
        self.assertIn(frozenset(((.75, 0), (0, .75))), segments([[9, -3], [-3, .5]]))
        self.assertFalse(segments([[0, 0], [0, 0]]))
        self.assertFalse(segments([[0, -1], [-1, -1]]))
        self.assertEqual(segments([[-1, 0, -1], [-1, 0, -1]]), {frozenset(((1, 0), (1, 1)))})
        self.assertEqual(terrain.contours([[0, 4], [0, 4], [0, 4]], [1], 8)["layers"][0]["paths"],
                         [[[2, 0], [2, 8], [2, 16]]])

    def test_contour_interpolation_and_stitching(self):
        rng = random.Random(7531)
        for _ in range(35):
            g = [[rng.uniform(-10, 10) for _ in range(7)] for _ in range(6)]
            r = terrain.contours(g, [5, -1, 3])
            self.assertEqual([l["level_m"] for l in r["layers"]], [-1, 3, 5])
            for layer in r["layers"]:
                edges = set()
                z = layer["level_m"]
                for line in layer["paths"]:
                    if line[0] != line[-1]:
                        for x, y in (line[0], line[-1]):
                            self.assertTrue(x in (0, 6) or y in (0, 5))
                    for p, q in zip(line, line[1:]):
                        self.assertNotEqual(p, q)
                        edges.add(frozenset((tuple(p), tuple(q))))
                    for x, y in line:
                        i, j = int(y), int(x)
                        if x == j:
                            height = g[i][j] + (y-i)*(g[i+1][j]-g[i][j])
                        else:
                            self.assertEqual(y, i)
                            height = g[i][j] + (x-j)*(g[i][j+1]-g[i][j])
                        self.assertAlmostEqual(z, height)
                self.assertEqual(len(edges), layer["segments"])
                inverted = terrain.contours([[-v for v in row] for row in g], [-z])["layers"][0]
                self.assertEqual(layer["paths"], inverted["paths"])

    def test_relief_mesh_orientation_and_closed_volume(self):
        rng = random.Random(774)
        for h, w in ((2, 2), (3, 6), (5, 2), (7, 9)):
            grid = [[rng.uniform(-1, 10) for _ in range(w)] for _ in range(h)]
            mesh = terrain.relief_obj(grid, 2.5, .5, 3)
            verts, faces, edges = [], [], Counter()
            for line in payload(mesh).decode().splitlines():
                tag, *values = line.split()
                if tag == "v":
                    verts.append(list(map(float, values)))
                if tag == "f":
                    faces.append([int(v)-1 for v in values])
            volume = 0
            for i, j, k in faces:
                edges.update([(i, j), (j, k), (k, i)])
                (x, y, z), (u, v, t), (a, b, c) = verts[i], verts[j], verts[k]
                volume += (x*(v*c-t*b) - y*(u*c-t*a) + z*(u*b-v*a))/6
            self.assertEqual(set(edges.values()), {1})
            self.assertTrue(all((b, a) in edges for a, b in edges))
            self.assertEqual(len(verts)-len(edges)//2+len(faces), 2)
            self.assertAlmostEqual(volume, mesh["volume_m3"])
            self.assertEqual(len(faces), mesh["triangles"])

    def test_map_and_light(self):
        result = terrain.contour_svg(terrain._RIDGE, [3, 8, 11], 5)
        root = ET.fromstring(payload(result))
        self.assertTrue(root.tag.endswith("svg"))
        self.assertEqual(len(root.findall(".//{*}path[@stroke-linejoin]")), 3)
        self.assertEqual(result, terrain.contour_svg(terrain._RIDGE, [11, 3, 8], 5))
        ramp = [[0, 1], [0, 1]]
        for az, byte in ((270, 255), (90, 0)):
            img = terrain.hillshade_png(ramp, azimuth_deg=az, altitude_deg=45, scale=2)
            self.assertEqual(decode_png(img), [[byte]*3]*3)
        flat = terrain.hillshade_png([[1, 1], [1, 1]], altitude_deg=90, tint=True)
        self.assertEqual(decode_png(flat), [[214, 200, 139]*2]*2)
        self.assertEqual(terrain.slope_aspect([[3, 3], [3, 3]])["aspect_deg"], [[None, None]]*2)
        # Downhill toward the northeast.
        slope = terrain.slope_aspect([[1, 0], [2, 1]], math.sqrt(2))
        for key in ("aspect_deg", "slope_deg"):
            for row in slope[key]:
                for v in row:
                    self.assertAlmostEqual(v, 45)

    def test_storage_matches_exhaustive_spill_threshold(self):
        rng = random.Random(96214)
        for diagonals in (False, True):
            for _ in range(30):
                g = [[rng.randrange(8) for _ in range(6)] for _ in range(5)]
                water = terrain.fill_basins(g, 4, diagonals)["filled_grid"]
                self.assertEqual(terrain.fill_basins(water, 4, diagonals)["storage_m3"], 0)
                for level in range(8):
                    wet = {(i, j) for i, row in enumerate(g) for j, z in enumerate(row) if z <= level}
                    connected = {(i, j) for i, j in wet if i in (0, 4) or j in (0, 5)}
                    while True:
                        adjacent = {(i, j) for i, j in wet-connected
                                    if any((max if diagonals else sum)((abs(i-a), abs(j-b))) <= 1
                                           for a, b in connected)}
                        if not adjacent:
                            break
                        connected.update(adjacent)
                    self.assertEqual(connected, {(i, j) for i, row in enumerate(water)
                                                 for j, z in enumerate(row) if z <= level})

    def test_flow_conservation_and_cut_symmetry(self):
        rng = random.Random(7372)
        for _ in range(35):
            g = [[rng.randrange(-5, 9) for j in range(5)] for i in range(4)]
            result = terrain.flow(g)
            self.assertEqual(sum(n for i, j, n in result["outlets"]), 20)
            tally = Counter(v for row in result["basin"] for v in row)
            for k, (i, j, n) in enumerate(result["outlets"]):
                self.assertEqual(tally[k], n)
                self.assertEqual(result["direction"][i][j], 0)
            a, b = terrain.cut_fill(g, 1), terrain.cut_fill([[-v for v in row] for row in g], -1)
            self.assertAlmostEqual(a["cut_m3"], b["fill_m3"])
            self.assertAlmostEqual(a["fill_m3"], b["cut_m3"])
            volume = terrain.relief_obj(g)["volume_m3"]
            self.assertAlmostEqual(volume, a["net_cut_m3"]+a["area_m2"]*(2-min(map(min, g))))

    def test_bilinear_sightline_interior_and_reciprocity(self):
        # Endpoints are both at ground level. The patch rises in between.
        saddle = terrain.viewshed([[0, 4], [4, 0]], [0, 0], 1, 1)
        self.assertFalse(saddle["visible"][1][1])
        self.assertAlmostEqual(saddle["min_clearance_m"][1][1], -1)
        self.assertTrue(terrain.viewshed([[0, 4], [4, 0]], [0, 0], 2, 2)["visible"][1][1])
        g = terrain._RIDGE
        r = terrain.viewshed(g, [2, 1], 1.75, .3)
        for i, row in enumerate(g):
            for j, _ in enumerate(row):
                back = terrain.viewshed(g, [i, j], .3, 1.75)
                self.assertAlmostEqual(r["min_clearance_m"][i][j], back["min_clearance_m"][2][1])

    def test_invalid_inputs_and_limits(self):
        for g in ([], [[]], [[0, 1], [1]], [[0, 1], [True, 2]], [[0, 1], [math.inf, 3]],
                  [[math.nan, 1], [1, 2]], [[0, 0]]*129):
            with self.assertRaises(Refused):
                terrain.contours(g, [1])
        for name, bad in (("contours", {"levels_m": [2, 2]}),
                          ("contours", {"levels_m": [math.nan]}),
                          ("contour_svg", {"cell_m": 0}),
                          ("slope_aspect", {"grid": [[0]*60]*60}),
                          ("hillshade_png", {"scale": 512}),
                          ("hillshade_png", {"azimuth_deg": -1}),
                          ("relief_obj", {"base_m": 0}),
                          ("fill_basins", {"diagonals": 1}),
                          ("cut_fill", {"cell_m": -1}),
                          ("viewshed", {"observer": [0, 3]})):
            op = TOOLS["terrain."+name]
            with self.assertRaises(Refused, msg=name):
                op.execute(op.validate({**op.example, **bad}), None)
        with self.assertRaises(Refused):
            terrain.contours([[(i+j) % 2 for j in range(40)] for i in range(40)], [.5])
