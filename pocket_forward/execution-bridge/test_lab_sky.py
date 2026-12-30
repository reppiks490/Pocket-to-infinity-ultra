from datetime import datetime
import base64
import unittest
import xml.etree.ElementTree as ET
from lab_core import Refused
import lab_sky as sky


class SkyTests(unittest.TestCase):
    def test_calendar(self):
        phases=sky.lunar_phases("2024-04-06T00:00:00Z",24)["events"]
        self.assertEqual(len(phases),24)
        stamps=[datetime.fromisoformat(r["utc"]) for r in phases]
        self.assertLess(abs((stamps[0]-datetime.fromisoformat("2024-04-08T18:21:00+00:00")).total_seconds()),1800)
        self.assertLess(abs((stamps[2]-datetime.fromisoformat("2024-04-23T23:49:00+00:00")).total_seconds()),1800)
        self.assertTrue(all(5<(b-a).total_seconds()/86400<10 for a,b in zip(stamps,stamps[1:])))
        self.assertLess(sky.moon_position(**sky._OBS)["illuminated"],.001)
        self.assertGreater(sky.moon_position("2024-04-23T23:49:00Z",34,-123)["illuminated"],.995)

    def test_day_length(self):
        for day,state,minutes in [("2024-06-21","always_above",1440),("2024-12-21","always_below",0)]:
            output=sky.daylight(day,78,16,60)["sun"]
            self.assertEqual(output["state"],state)
            self.assertEqual(output["minutes_above"],minutes)
        results=sky.daylight(**sky._LOCAL)
        self.assertAlmostEqual(results["sun"]["minutes_above"],998,delta=3)
        self.assertEqual(results["sun"]["crossings"][0]["direction"],"rise")
        self.assertEqual(results["sun"]["crossings"][1]["direction"],"fall")
        self.assertLess(results["sun"]["minutes_above"],results["civil"]["minutes_above"])

    def test_chart(self):
        report=sky.chart(**sky._SAMPLE)
        tree=ET.fromstring(base64.b64decode(report["file"]["base64"]))
        self.assertGreater(report['shown'],20)
        self.assertIn("Sirius",report["labels"])
        self.assertTrue(tree.tag.endswith("svg"))
        self.assertNotIn("script",ET.tostring(tree).decode().lower())

    def test_windows(self):
        r=sky.photo(**sky._LOCAL)
        spans=r["windows"]
        self.assertTrue(all(a["end"]==b["start"] for a,b in zip(spans,spans[1:])))
        self.assertEqual({r["light"] for r in spans},{"night","blue","golden","daylight"})
        for invalid in ("2025-01-01","0001-01-01T00:00:00Z","2030-02-30"):
            with self.assertRaises(ValueError):
                sky.sun_position(invalid,45,120)
        with self.assertRaises(Refused):
            sky.daylight("2024-05-01",105,0)
