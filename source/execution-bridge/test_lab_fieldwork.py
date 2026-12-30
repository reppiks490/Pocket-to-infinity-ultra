"""Independent route, time, distance, round-trip and export checks for track.*."""
import base64
from copy import deepcopy
import hashlib
import json
import math
import random
import unittest
import xml.etree.ElementTree as ET

from lab_core import Refused, TOOLS, canonical
import lab_fieldwork as field


def point(x, y=0, z=None, t=None):
    return [x, y, z, t]


def body(result):
    raw = base64.b64decode(result["file"]["base64"], validate=True)
    assert len(raw) == result["bytes"] and hashlib.sha256(raw).hexdigest() == result["sha256"]
    return raw


class InputTests(unittest.TestCase):
    def test_registered_examples(self):
        names = [k for k in TOOLS if k.startswith("track.")]
        self.assertEqual(len(names), 11)
        for name in names:
            with self.subTest(route=name):
                op = TOOLS[name]
                example = deepcopy(op.example)
                result = op.execute(op.validate(example), None)
                self.assertEqual(example, op.example)
                self.assertEqual(result, op.execute(op.validate(example), None))
                for k, expected in op.expected.items():
                    self.assertEqual(result[k]["name"] if k == "file" else result[k],
                                     expected["name"] if k == "file" else expected)
                with self.assertRaises(Refused):
                    op.validate({**example, "path": "a.gpx"})

    def test_prefixed_namespace_and_extension(self):
        xml = """<x:gpx xmlns:x="http://www.topografix.com/GPX/1/0" xmlns:s="urn:ext">
        <x:wpt lat="3" lon="4"/><x:trk><x:trkseg>
        <x:trkpt lon="0" lat="1"><x:extensions><s:ele>98</s:ele></x:extensions></x:trkpt>
        <x:trkpt lon="-1" lat="+90"><x:ele>2.75</x:ele></x:trkpt>
        </x:trkseg></x:trk></x:gpx>"""
        r = field.gpx_read(xml)
        self.assertEqual(r["segments"], [[point(0, 1), point(-1, 90, 2.75)]])
        self.assertEqual(r["elevated_points"], 1)
        self.assertEqual(r["timed_points"], 0)

    def test_invalid_xml_and_readings(self):
        first = '<trkpt lat="1" lon="0"/>'
        wrap = "<gpx><trk><trkseg>"+first+"{}</trkseg></trk></gpx>"
        valid = wrap.format(first)
        for bad in ["", "<gpx/>", "<gpx><rte/></gpx>", "<gpx>", wrap.format(""),
                    '<!DOCTYPE gpx [<!ENTITY a "secret">]>'+valid,
                    '<?xml version="1.0" encoding="ISO-8859-1"?>'+valid,
                    "<?render secret?>"+valid,
                    valid.replace("<trk>", '<include xmlns="http://www.w3.org/2001/XInclude"/><trk>'),
                    valid.replace("<trk>", "<tag>"*28+"</tag>"*28+"<trk>"),
                    valid.replace("<trk>", "<tag/>"*2501+"<trk>"), valid+" "*33000,
                    valid.replace('lat="1"', 'lat="91"'), valid.replace('lon="0"', 'lon="180.01"'),
                    valid.replace('lat="1"', 'lat="NaN"'), valid.replace('lat="1"', 'lat="1_2"'),
                    valid.replace('lat="1"', ''), wrap.format(first*512),
                    *[wrap.format('<trkpt lat="1" lon="0">'+x+"</trkpt>") for x in
                      ("<ele>inf</ele>", "<ele/>", "<ele>1</ele><ele>4</ele>", "<ele><f>x</f></ele>",
                       "<time>2026-02-29T08:05:00Z</time>", "<time>2026-01-01T00:00:00</time>",
                       "<time>2026-01-01T00:00:00+00:60</time>")]]:
            with self.subTest(case=bad[:130]), self.assertRaises(Refused):
                field.gpx_read(bad)

    def test_direct_validation(self):
        for bad in [[], [[]], [[point(1)]], [[point(1), point(2)]]*65,
                    [[point(1), [0, 1, 2]]], [[point(1), point(True)]],
                    [[point(1), point(2, z=True)]], [[point(1), point(2, t="<>")]],
                    [[point(1), point(2, z=-15000)]], [[point(1), point(2, y=float("nan"))]]]:
            with self.subTest(case=bad), self.assertRaises(Refused):
                field.stats(bad)


class AnalysisTests(unittest.TestCase):
    def test_disjoint_segments_date_line_and_offsets(self):
        track = [[point(179.5, 0, 100, "2026-12-01T02:00:00+02:00"),
                  point(-179.5, 0, 110, "2026-12-01T00:01:00Z")],
                 [point(0, 1, 2, "2026-12-02T00:00:00.5Z"),
                  point(0, 2, -8, "2026-12-02T00:00:30.750Z")]]
        r = field.stats(track)
        self.assertAlmostEqual(r["distance_m"], 6371008.8*math.pi/90)
        self.assertEqual((r["ascent_m"], r["descent_m"], r["elapsed_s"]), (10, 10, 90.25))
        self.assertAlmostEqual(r["average_kmh"], r["distance_m"]*3.6/90.25)
        table = field.table(track)
        self.assertEqual(table["rows"][1][5], table["rows"][2][5])
        self.assertEqual(table["rows"][2][-2:], [None, None])
        self.assertAlmostEqual(table["rows"][1][-1], 0.009)
        self.assertAlmostEqual(table["rows"][3][-1], -0.009)

    def test_partial_metrics_and_quality(self):
        when = "2026-01-01T00:00:00Z"
        track = [[point(1, t=when), point(1, t=when), point(5, t="2026-01-01T01:00:00Z"), point(6)]]
        result = field.stats(track)
        for k in ("elapsed_s", "average_kmh", "ascent_m", "descent_m"):
            self.assertIsNone(result[k])
        issues = [flag["issues"] for flag in field.quality(track)["flags"]]
        self.assertEqual(issues, [["missing_elevation", "stationary", "clock_order"],
                                  ["missing_elevation", "gap", "speed"], ["missing_elevation", "missing_time"]])
        self.assertEqual(result["non_increasing_time_legs"], 1)
        self.assertEqual(result["missing_time_legs"], 1)
        self.assertEqual(result["missing_elevation_legs"], 3)
        self.assertRaises(Refused, field.quality, track, speed_limit_kmh=0)

    def test_splits_conserve_distance_height_and_stops(self):
        track = deepcopy(field._TRACK)
        track[0].insert(1, point(-122.420, 37.771, 126, "2026-03-05T09:01:00Z"))
        track *= 2
        r = field.stats(track)
        for step in (20, 150, 490, 10000):
            rows = field.splits(track, step)["rows"]
            self.assertEqual([row[0] for row in rows if row[1] == 1], [1, 2])
            for i, key in enumerate(("distance_m", "ascent_m", "descent_m", "elapsed_s"), 2):
                self.assertAlmostEqual(sum(row[i] for row in rows), r[key])
            self.assertTrue(all(0 < row[2] <= step+1e-7 for row in rows))
        self.assertRaises(Refused, field.splits, track, 1)
        self.assertRaises(Refused, field.splits, track, 0)
        self.assertEqual(field.splits([[point(1), point(1)]])["rows"], [[1, 1, 0, None, None, None, None]])

    def test_simplification_across_date_line_and_loop(self):
        track = [[point(179.999), point(180), point(-179.999)], [point(0), point(.01), point(0)]]
        simplified = field.simplify(track, 1)
        self.assertEqual(simplified["kept_indices"], [[0, 2], [0, 1, 2]])
        self.assertLess(simplified["max_chord_error_m"], 1)
        self.assertRaises(Refused, field.simplify, track, -1)
        rng = random.Random(523)
        part = [point(10 + i/10000, 16 + rng.random()/1000, i) for i in range(300)]
        r = field.simplify([part], 18)
        self.assertGreater(r["removed"], 0)
        self.assertLessEqual(r["max_chord_error_m"], 18)
        self.assertEqual(r["segments"][0], [part[i] for i in r["kept_indices"][0]])

    def test_endpoint_filter_breaks_a_crossing_without_a_sample_inside(self):
        # The leg from -0.01 to +0.01 would cross the start zone even though
        # neither of its two endpoints falls within the requested radius.
        positions = [0, -.02, -.01, .01, .02, .03]
        track = [[point(x, z=8, t="2026-01-01T00:00:00Z") for x in positions]]
        result = field.trim_ends(track, 100)
        self.assertEqual(result["removed"], 2)
        self.assertEqual(result["segments"], [[point(-.02), point(-.01)], [point(.01), point(.02)]])
        self.assertRaises(Refused, field.trim_ends, track, 9000)
        self.assertRaises(Refused, field.trim_ends, track, 0)
        self.assertEqual(field.trim_ends([[point(x) for x in (179.98,179.99,-179.99,-179.98)]], 100)["points"], 2)


class InterchangeTests(unittest.TestCase):
    def test_segment_round_trip(self):
        parts = field._TRACK + [[point(-1e-7, 88), point(.0002, 87, -2.7)]]
        raw = body(field.gpx_write(parts))
        root = ET.fromstring(raw)
        self.assertEqual(len(root.findall(".//{*}trkseg")), 2)
        self.assertIn(b'-0.0000001', raw)
        self.assertEqual(field.gpx_read(raw.decode())["segments"], parts)

    def test_geojson_date_line(self):
        parts = [[point(179, 12), point(-179, 14)], [point(-179, 14), point(179, 12)]]
        r = field.geojson(parts)
        data = json.loads(body(r))
        self.assertEqual(r["lines"], 4)
        self.assertEqual(data["features"][0]["geometry"],
                         dict(type="MultiLineString", coordinates=[[[179, 12], [180, 13]],
                                                                    [[-180, 13], [-179, 14]]]))
        for x, y in ((180, -179), (179, -180), (180, -180), (-180, 180), (179, -179)):
            lines = field._cut([point(x), point(y, 2)])
            self.assertTrue(lines)
            self.assertTrue(all(abs(l[0][0]-l[1][0]) <= 180 for l in lines))

    def test_maps_are_literal_and_separate(self):
        track = [[point(179.999, z=7), point(-179.999, z=7)],
                 [point(-179.999, 0.001, 8), point(-179.997, 0.001, 8)]]
        for f in (field.map_svg, field.profile_svg):
            result = f(track, "<script> & test")
            raw = body(result)
            root = ET.fromstring(raw)
            self.assertNotIn(b"<script>", raw)
            self.assertEqual(root.find("{*}title").text, "<script> & test")
            self.assertEqual(len(root.findall("{*}polyline")), 2)
            self.assertNotIn(b"-179.999", raw)
            self.assertRaises(Refused, f, track, "a\nb")
        self.assertRaises(Refused, field.map_svg, [[point(0), point(150)]])
        self.assertRaises(Refused, field.profile_svg, [[point(0), point(1)]])
        self.assertRaises(Refused, field.profile_svg, [[point(0, z=42), point(0, z=43)]])

    def test_spreadsheet_compatibility(self):
        from lab_delimited import delimited_file
        from lab_files import xlsx_create
        from lab_readers import xlsx_read
        for r in (field.table(field._TRACK), field.splits(field._TRACK, 500)):
            args = {k: r[k] for k in ("headers", "rows")}
            self.assertLess(len(canonical(args)), 32768)
            self.assertIn(b"Segment", body(delimited_file(**args)))
            result = xlsx_read(xlsx_create(**args)["file"]["base64"])
            self.assertEqual(result["headers"], r["headers"])
            self.assertEqual(len(result["rows"]), len(r["rows"]))


if __name__ == "__main__":
    unittest.main()
