"""Black-box checks for the work calendar, owner capacity and editable outputs."""

import copy
import random
import unittest
from datetime import date, timedelta
from xml.etree import ElementTree as ET

import roadmap


def job(key, owner="Alex", days=1, *parents):
    return dict(id=key, title="Task " + key, owner=owner, days=days, depends=list(parents))


def example():
    return dict(
        start="2024-02-24",
        holidays=["2024-02-26", "2024-03-01"],
        tasks=[
            job("Z", "Alex", 1, "A", "B", "C"),
            job("A", " Alex ", 2),
            job("B", "ALEX", 2),
            job("C", "Sara", 3, "B"),
        ],
    )


class Scheduling(unittest.TestCase):
    def test_critical_chain_wins_owner_conflict_then_parallel_fork_rejoins(self):
        plan = example()
        original = copy.deepcopy(plan)
        result = roadmap.schedule(plan)
        self.assertEqual(plan, original)
        self.assertEqual((result["start"], result["finish"]), ("2024-02-27", "2024-03-06"))
        self.assertEqual((result["workdays"], result["lower_bound_days"]), (6, 6))
        self.assertEqual(
            [(j["id"], j["start"], j["finish"], j["wait_days"]) for j in result["tasks"]],
            [
                ("B", "2024-02-27", "2024-02-28", 0),
                ("A", "2024-02-29", "2024-03-04", 2),
                ("C", "2024-02-29", "2024-03-05", 0),
                ("Z", "2024-03-06", "2024-03-06", 0),
            ],
        )

    def test_dispatch_does_not_reserve_free_owners_for_future_jobs(self):
        plan = dict(start="2025-12-29", holidays=["2026-01-01"], tasks=[
            job("D", "Engineer", 5, "F"), job("F", "Designer", 4),
            job("B", "Engineer", 2), job("A", "Engineer", 2),
        ])
        result = roadmap.schedule(plan)
        self.assertEqual(result["lower_bound_days"], 9)
        self.assertEqual([(j["id"], j["start"]) for j in result["tasks"]],
                         [("A", "2025-12-29"), ("F", "2025-12-29"),
                          ("B", "2025-12-31"), ("D", "2026-01-05")])
        plan["tasks"].reverse()
        self.assertEqual(result, roadmap.schedule(plan))

    def test_no_artificial_end_padding_on_last_representable_workday(self):
        plan = dict(start="9999-12-31", holidays=[], tasks=[job("z")])
        self.assertEqual(roadmap.schedule(plan)["finish"], plan["start"])
        plan["tasks"][0]["days"] = 2
        with self.assertRaises(ValueError):
            roadmap.schedule(plan)

    def test_independent_day_ledger_for_shuffled_dependency_networks(self):
        rng = random.Random(419)
        for case in range(120):
            with self.subTest(case=case):
                jobs = []
                for k in range(1 + case % 40):
                    parents = rng.sample(range(k), k=rng.randint(0, min(k, 6)))
                    jobs.append(job(str(k), f"team-{rng.randrange(6)}", rng.randint(1, 30),
                                    *map(str, parents)))
                rng.shuffle(jobs)
                start = date(2024, 1, 1) + timedelta(days=rng.randint(0, 900))
                days_off = rng.sample(range(365), rng.randint(0, 60))
                holidays = [(start + timedelta(days=d)).isoformat() for d in days_off]
                plan = dict(start=start.isoformat(), holidays=holidays, tasks=jobs)
                result = roadmap.schedule(plan)
                # Verify every day against the calendar, independent of scheduler internals.
                self.assert_valid_ledger(plan, result)

    def assert_valid_ledger(self, plan, result):
        original = {j["id"]: j for j in plan["tasks"]}
        jobs = result["tasks"]
        self.assertCountEqual((j["id"] for j in jobs), list(original))
        final = max(j["finish"] for j in jobs)
        self.assertEqual(final, result["finish"])
        day = date.fromisoformat(plan["start"])
        calendar = []
        while day.isoformat() <= final:
            if day.isoweekday() <= 5 and day.isoformat() not in plan["holidays"]:
                calendar.append(day.isoformat())
            day += timedelta(days=1)
        self.assertEqual(result["start"], calendar[0])
        self.assertEqual(result["workdays"], len(calendar))
        self.assertLessEqual(result["lower_bound_days"], len(calendar))
        ends = {j["id"]: calendar.index(j["finish"]) for j in jobs}
        occupied = set()
        for task in jobs:
            for field, value in original[task["id"]].items():
                self.assertEqual(task[field], value)
            ready = max((ends[p] + 1 for p in task["depends"]), default=0)
            begin, end = calendar.index(task["start"]), ends[task["id"]]
            self.assertGreaterEqual(begin, ready)
            self.assertEqual(task["days"], end - begin + 1)
            self.assertEqual(task["wait_days"], begin - ready)
            slots = {(task["owner"], i) for i in range(begin, end + 1)}
            self.assertFalse(occupied & slots)
            occupied.update(slots)
        for task in jobs:
            begin = calendar.index(task["start"])
            for slot in range(begin - task["wait_days"], begin):
                self.assertIn((task["owner"], slot), occupied, "avoidable idle owner")

    def test_reject_ambiguous_shapes_malformed_dates_and_invalid_graphs(self):
        good = example()
        bad_tasks = [
            None, [], (), [None], [job("X"), job("X")],
            [job("X", "Lee", 1, "X")], [job("X", "Lee", 1, "Y")],
            [job("X", "Lee", 1, "Y", "Y"), job("Y")],
            [job("X", "Lee", 2, "Y"), job("Y", "Lee", 2, "X"), job("Z")],
            [job(str(i)) for i in range(41)],
            [dict(job("X"), extra=0)],
        ]
        specimen = job("X")
        for key in specimen:
            bad_tasks.append([{k: v for k, v in specimen.items() if k != key}])
        for key, values in {
            "id": [0, "", "a b", "a.b", "abc\n", "!" * 12, "a" * 25],
            "owner": [None, "", " ", "Lee\x00", "A" * 41],
            "title": [False, "", "Demo\ud800", "A" * 81],
            "days": [None, 1.5, "2", True, -2, 0, 31],
            "depends": [None, "Y", [{}], [True]],
        }.items():
            bad_tasks.extend([[dict(specimen, **{key: value})] for value in values])
        bad_plans = [None, {}, [], dict(good, extra="x")]
        bad_plans.extend({k: v for k, v in good.items() if k != key} for key in good)
        bad_plans.extend(dict(good, tasks=tasks) for tasks in bad_tasks)
        bad_plans.extend(dict(good, start=d) for d in
                         (3, "20240229", "2023-02-29", "2024-W01-1", "2024-01-13T09:00"))
        bad_plans.extend(dict(good, holidays=h) for h in
                         (None, "", ["2024-11-31"], [None], ["2024-01-02"] * 2,
                          [(date(2024, 1, 1) + timedelta(days=k)).isoformat() for k in range(61)]))
        for case, malformed in enumerate(bad_plans):
            with self.subTest(case=case), self.assertRaises(ValueError):
                roadmap.schedule(malformed)


SVG = "{http://www.w3.org/2000/svg}"


class EditableArtifacts(unittest.TestCase):
    def test_drawio_has_native_shapes_and_directed_links_with_no_overlap(self):
        result = roadmap.schedule(example())
        diagram = roadmap.drawio(result)
        self.assertIsInstance(diagram, bytes)
        self.assertEqual(diagram, roadmap.drawio(result))
        doc = ET.fromstring(diagram)
        self.assertEqual(doc.tag, "mxfile")
        cells = doc.findall("./diagram/mxGraphModel/root/mxCell")
        self.assertEqual(len({c.get("id") for c in cells}), len(cells))
        layers = {c.get("id") for c in cells if c.get("parent") == "0"}
        nodes = {c.get("id"): c for c in cells if c.get("vertex") == "1"}
        links = [c for c in cells if c.get("edge") == "1"]
        self.assertEqual(len(nodes), 4)
        self.assertCountEqual(
            [(e.get("source"), e.get("target")) for e in links],
            [("task-B", "task-C"), ("task-A", "task-Z"),
             ("task-B", "task-Z"), ("task-C", "task-Z")],
        )
        boxes = {}
        for item in result["tasks"]:
            key = "task-" + item["id"]
            node = nodes[key]
            self.assertIn(node.get("parent"), layers)
            for field in ("title", "owner", "start", "finish"):
                self.assertIn(item[field].strip(), node.get("value"))
            shape = node.find("mxGeometry")
            x, y, w, h = [int(shape.get(k)) for k in ("x", "y", "width", "height")]
            self.assertGreater(min(w, h), 0)
            for left, top, right, bottom in boxes.values():
                self.assertTrue(x >= right or y >= bottom or x+w <= left or y+h <= top)
            boxes[key] = x, y, x+w, y+h
        for edge in links:
            self.assertIn(edge.get("parent"), layers)
            self.assertEqual(edge.find("mxGeometry").get("relative"), "1")
            self.assertLess(boxes[edge.get("source")][2], boxes[edge.get("target")][0])

    def test_gantt_positions_map_to_actual_working_slots(self):
        result = roadmap.schedule(example())
        data = roadmap.gantt(result)
        self.assertIsInstance(data, bytes)
        self.assertEqual(data, roadmap.gantt(result))
        svg = ET.fromstring(data)
        self.assertEqual(svg.tag, SVG + "svg")
        bars = {}
        for item in result["tasks"]:
            key = item["id"]
            group = svg.find(f".//{SVG}g[@id='task-{key}']")
            visible = " ".join(t.text for t in group.iter(SVG + "text"))
            for field in ("title", "owner", "start", "finish"):
                self.assertIn(item[field].strip(), visible)
            rect = group.find(f".//{SVG}rect[@id='bar-{key}']")
            bars[key] = tuple(float(rect.get(k)) for k in ("x", "width", "y", "height"))
        x0, unit = bars["B"][0], bars["Z"][1]
        self.assertGreater(unit, 0)
        for key, start, days in [("B", 0, 2), ("A", 2, 2), ("C", 2, 3), ("Z", 5, 1)]:
            x, width, y, height = bars[key]
            self.assertAlmostEqual(x, x0 + unit * start, places=2)
            self.assertAlmostEqual(width, unit * days, places=2)
            for other, (_, _, top, h) in bars.items():
                if key != other:
                    self.assertTrue(y >= top + h or y + height <= top)

    def test_labels_are_text_and_cannot_insert_active_content(self):
        label = '<script onload="do()"> & Ü'
        task = dict(job("1", "Owner & Co"), title=label)
        result = roadmap.schedule(dict(start="2026-01-01", holidays=[], tasks=[task]))
        flow = ET.fromstring(roadmap.drawio(result))
        node = flow.find(".//mxCell[@vertex='1']")
        self.assertIn(label, node.get("value"))
        self.assertIn("html=0", node.get("style"))
        gantt = ET.fromstring(roadmap.gantt(result))
        self.assertIn(label, "".join(gantt.itertext()))
        for node in gantt.iter():
            self.assertNotIn(node.tag, [SVG + x for x in ("script", "foreignObject", "image", "a")])
            for key in node.attrib:
                self.assertFalse(key.lower().startswith("on") or key.endswith("href"))

    def test_longest_serial_project_and_dense_graph(self):
        tasks = [dict(job(f"Work_{i:02}-" + "a"*16, "人"*40, 30), title="界"*80)
                 for i in range(40)]
        for i, task in enumerate(tasks):
            task["depends"] = [p["id"] for p in tasks[:i]]
        result = roadmap.schedule(dict(start="2026-02-01", holidays=[], tasks=tasks))
        self.assertEqual((result["workdays"], result["lower_bound_days"]), (1200, 1200))
        root = ET.fromstring(roadmap.drawio(result))
        self.assertEqual(len(root.findall(".//mxCell[@edge='1']")), 780)
        svg = ET.fromstring(roadmap.gantt(result))
        bottom, right = 0, 0
        for item in tasks:
            bar = svg.find(f".//{SVG}rect[@id='bar-{item['id']}']")
            width = float(bar.get("width"))
            self.assertGreater(width, 0)
            right = max(right, float(bar.get("x")) + width)
            bottom = max(bottom, float(bar.get("y")) + float(bar.get("height")))
        _, _, w, h = map(float, svg.get("viewBox").split())
        self.assertGreaterEqual(w, right)
        self.assertGreaterEqual(h, bottom)

    def test_wide_fallback_font_labels_do_not_collide_with_first_bar(self):
        # A renderer that falls back to Times uses 0.944em per uppercase W.
        task = dict(job("X", "W" * 40), title="W" * 80)
        result = roadmap.schedule(dict(start="2026-01-01", holidays=[], tasks=[task]))
        doc = ET.fromstring(roadmap.gantt(result))
        bar = doc.find(f".//{SVG}rect[@id='bar-X']")
        lines = [t for t in doc.iter(SVG + "text") if set(t.text) == {"W"}]
        self.assertEqual(sum(len(t.text) for t in lines), 120)
        for t in lines:
            end = float(t.get("x")) + 0.944 * float(t.get("font-size")) * len(t.text)
            self.assertLess(end, float(bar.get("x")))

    def test_renderers_do_not_emit_stale_or_inconsistent_schedules(self):
        result = roadmap.schedule(example())
        result["tasks"][0]["finish"] = "2024-03-19"
        for render in (roadmap.drawio, roadmap.gantt):
            with self.assertRaises(ValueError):
                render(result)


if __name__ == "__main__":
    unittest.main()
