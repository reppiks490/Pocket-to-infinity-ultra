"""Timetable regressions, including a small exhaustive oracle independent of the round search."""
import math
import random
import unittest

from pocket_executor import Executor
from lab_core import TOOLS, Refused


def setUpModule():
    Executor()
    global transit
    import lab_transit as transit


def enumerate_trips(trips, walks, ready, change):
    """Try each boarding point, each alighting point and every simple footpath."""
    best = {}
    def visit(stop, now, rides, walked):
        if stop == "D":
            transfers = max(0, rides-1)
            best[transfers] = min(now, best.get(transfers, math.inf))
            return
        for a, b, t in walks:
            if a == stop and b not in walked:
                visit(b, now+t, rides, walked | {b})
        if rides == 3:
            return
        for calls in trips.values():
            for i, (s, _, d) in enumerate(calls):
                if stop == s and now + (change if rides else 0) <= d:
                    for target, at, _ in calls[i+1:]:
                        visit(target, at, rides+1, {target})
    visit("A", ready, 0, {"A"})
    return best


def nondominated(times, sign=1):
    best = math.inf
    result = []
    for k in sorted(times):
        if sign*times[k] < best:
            best = sign*times[k]
            result.append((times[k], k))
    return list(reversed(result))


class TransitTests(unittest.TestCase):
    def test_randomized_timetable_against_exhaustive_search(self):
        rng = random.Random(873124)
        for case in range(65):
            trips = {}
            for i in range(5):
                t, calls = rng.randrange(14), []
                for _ in range(rng.choice([2, 3, 4])):
                    t += rng.randrange(4)
                    leave = t+rng.randrange(3)
                    calls.append([rng.choice("ABCD"), t, leave])
                    t = leave
                trips[str(i)] = calls
            walks = [["B", "A", 3], ["D", "C", 2]]
            for a in "ABCD":
                for b in "ABCD":
                    if a != b and rng.random() < .18:
                        walks.append([a, b, rng.randrange(1, 12)])
            change = rng.randrange(4)
            args = dict(trips=trips, walks=walks, origin="A", destination="D", change_s=change, max_transfers=2)
            timeline = {}
            for row in transit.profile(**args, start_s=0, end_s=18)["intervals"]:
                for t in range(row["first_s"], row["last_s"]+1):
                    self.assertNotIn(t, timeline)
                    v = row["arrival_first_s"]
                    if row["mode"] == "walk":
                        v += t-row["first_s"]
                    timeline[t] = v, row["transfers"]
            latest = {}
            for ready in range(19):
                expected = enumerate_trips(trips, walks, ready, change)
                for k, t in expected.items():
                    if t <= 18:
                        latest[k] = ready
                answer = transit.earliest(**args, ready_s=ready)
                actual = [(j["arrival_s"], j["transfers"]) for j in answer["pareto"]]
                self.assertEqual(actual, nondominated(expected), (case, ready, args))
                self.assertEqual((answer["arrival_s"], answer["transfers"]), timeline[ready])
                for j in answer["pareto"]:
                    self._check_journey(j, args)
            result = transit.latest_departure(**args, arrive_by_s=18)
            actual = [(j["departure_s"], j["transfers"]) for j in result["pareto"]]
            self.assertEqual(actual, nondominated(latest, -1), (case, args))
            for j in result["pareto"]:
                self._check_journey(j, args)
                self.assertLessEqual(j["arrival_s"], 18)

    def _check_journey(self, j, args):
        t, s, rides, waiting = j["departure_s"], "A", 0, 0
        for leg in j["legs"]:
            self.assertEqual(leg["from"], s)
            a, b = leg["departure_s"], leg["arrival_s"]
            self.assertLessEqual(t, a)
            self.assertLessEqual(a, b)
            waiting += a-t
            if leg["mode"] == "ride":
                if rides:
                    self.assertGreaterEqual(waiting, args["change_s"])
                waiting = 0
                rides += 1
                calls = args["trips"][leg["trip"]]
                self.assertTrue(any(s == x[0] and a == x[2] and leg["to"] == y[0] and b == y[1]
                                    for i, x in enumerate(calls) for y in calls[i+1:]))
            else:
                self.assertIn([s, leg["to"], b-a], args["walks"])
            t, s = b, leg["to"]
        self.assertEqual((s, t, rides), ("D", j["arrival_s"], j["boardings"]))
        self.assertEqual(t-j["departure_s"], j["walking_s"]+j["riding_s"]+j["between_legs_s"])

    def test_dwell_midnight_and_overtaking(self):
        raw = transit.gtfs_times(transit._CSV)["trips"]
        self.assertEqual(transit.earliest(raw, "Square", "Library", 86355)["arrival_s"], 87270)
        self.assertFalse(transit.earliest(raw, "Square", "Library", 86356)["reachable"])
        raw["Express"] = [["Square", 86400], ["Library", 87200]]
        route = transit.earliest(raw, "Square", "Library", 86345)
        self.assertEqual(route["arrival_s"], 87200)
        self.assertEqual(route["pareto"][0]["legs"][0]["trip"], "Express")
        self.assertEqual(transit.latest_departure(raw, "Square", "Library", 87269)["departure_s"], 86400)
        self.assertEqual(transit.earliest(raw, "Square", "Square", 86430)["pareto"][0]["legs"], [])

    def test_change_and_walking_boundaries(self):
        query = {**transit._QUERY, "change_s": 90}
        self.assertEqual(transit.earliest(**query)["arrival_s"], 30180)
        query["change_s"] += 1
        self.assertEqual(transit.earliest(**query)["arrival_s"], 31000)
        lost = transit.cancellations(**query)["impacts"]
        self.assertEqual(len(lost), 1)
        self.assertFalse(lost[0]["reachable"])
        walks = [["A", "B", 3], ["B", "D", 2], ["D", "B", 1]]
        self.assertEqual(transit.latest_departure({}, "A", "D", 5, walks)["departure_s"], 0)
        self.assertFalse(transit.latest_departure({}, "A", "D", 4, walks)["reachable"])
        self.assertFalse(transit.earliest({}, "D", "A", 0, walks)["reachable"])
        bands = transit.isochrones({}, "A", 0, [0, 1, 3], walks)
        self.assertEqual([r["count"] for r in bands["bands"]], [1, 1, 2])
        self.assertEqual(bands["beyond_budget"], ["D"])
        self.assertEqual(transit.meeting_point({}, ["A", "B"], 0, [["A", "C", 1], ["B", "D", 2]])["common_stops"], 0)

    def test_headway_partial_window_and_access(self):
        events = {"a": [["A", 100], ["B", 110]], "b": [["A", 100], ["D", 120]]}
        wait = transit.headways(events, "A", 45, 75)
        self.assertEqual(wait["departures_s"], [100])
        self.assertEqual(wait["mean_wait_s"], 40)
        self.assertAlmostEqual(wait["p95_wait_s"], 53.5)
        access = transit.stop_access([["X", -179.999, 0], ["Y", 179.998, 0]], [[180, 0, 3], [1, 1, 1]], 225)
        self.assertAlmostEqual(access["nearest"][0]["distance_m"], 111.19508, places=4)
        self.assertEqual(access["backup_weight"], 3)
        self.assertEqual(access["assigned_weight"], {"X": 3, "Y": 0})

    def test_refusals(self):
        for update in ({"origin": "Nowhere"}, {"ready_s": True}, {"ready_s": -1}, {"ready_s": 259200},
                       {"trips": {"x": [["A", 0, 3], ["D", 2]]}}, {"walks": [["A", "B", 0]]},
                       {"trips": {"x": [["Market", False], ["Bay", 3]]}},
                       {"trips": {"x": [["Market", 2, 1], ["Bay", 4]]}},
                       {"walks": [["A", "B", math.inf]]}, {"walks": [["A", "B", True]]},
                       {"walks": [["A", "A", 1]]}, {"change_s": 7201}, {"max_transfers": 7}):
            op = TOOLS["transit.earliest"]
            with self.assertRaises(Refused, msg=str(update)):
                op.execute(op.validate({**transit._QUERY, **update}), None)
        for text in ("", transit._CSV.replace("24:14:30", "00:14:30"), transit._CSV.replace(",20,", ",10,"),
                     transit._CSV.replace("24:14:30", "24:99:30"), transit._CSV.replace("N1", "constructor"),
                     transit._CSV.replace("trip_id", "pickup_type,trip_id").replace("N1", "1,N1"),
                     transit._CSV.replace("N1", '"N1')):
            with self.assertRaises(Refused):
                transit.gtfs_times(text)
        with self.assertRaises(Refused):
            transit.headways(transit._TRIPS, "Bay", 0, 600)
        with self.assertRaises(Refused):
            transit.isochrones(transit._TRIPS, "Bay", 0, [0, 0])
        with self.assertRaises(Refused):
            transit.stop_access([["A", 0, 0]], [[0, 0, 0]], 400)
