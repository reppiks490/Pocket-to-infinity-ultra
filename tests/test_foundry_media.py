"""Topology, deterministic serialization and literal handling for Pocket Orbit."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pocket_foundry.media import TOOLS, orbit


class OrbitTests(unittest.TestCase):
    def test_closed_mesh_and_viewer_match(self):
        for config in ({"depth": .05, "lobes": 2}, {"depth": .45, "lobes": 9}):
            result = orbit(config)
            data = json.loads(re.search(r'type="application/json">(.*?)</script>',
                                        result["artifact"]["text"]).group(1))
            lines = result["attachments"][0]["text"].splitlines()
            points = [list(map(float, line.split()[1:])) for line in lines if line.startswith("v ")]
            faces = [[int(i) - 1 for i in line.split()[1:]] for line in lines if line.startswith("f ")]
            self.assertEqual(points, data["vertices"])
            self.assertEqual(faces, data["faces"])
            self.assertEqual(len(set(map(tuple, points))), result["vertices"])
            self.assertTrue(all(math.hypot(x, y) > 0 and math.isfinite(z) for x, y, z in points))
            self.assertEqual(len(faces), result["faces"])
            edges = Counter((a, b) for face in faces for a, b in zip(face, face[1:] + face[:1]))
            self.assertEqual({i for edge in edges for i in edge}, set(range(len(points))))
            self.assertTrue(all(a != b and edges[b, a] == n == 1 for (a, b), n in edges.items()))
            self.assertEqual(len(points) - len(edges) // 2 + len(faces), 0)

    def test_literal_title_and_repeatable_example(self):
        _, sample, fn = TOOLS["studio.orbit"]
        self.assertEqual(fn(sample), orbit({}))
        self.assertIn("&lt;tag&gt;", orbit({"title": "<tag>"})["artifact"]["text"])
        for arguments in ({"lobes": True}, {"lobes": 10}, {"palette": "other"},
                          {"title": ""}, {"depth": math.nan}, {"path": "test"}):
            with self.assertRaises(ValueError):
                fn(arguments)


if __name__ == "__main__":
    unittest.main()
