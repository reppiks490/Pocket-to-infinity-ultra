"""Offline regression cases and independent invariants for the science packs."""

import copy
import itertools
import json
import math
import random
import unittest

import lab_science  # Register every science operation through the production allowlist.
from lab_core import TOOLS, Refused

SCIENCE = {name: op for name, op in TOOLS.items() if op.fn.__module__.startswith("lab_science_")}


def run(name, **kwargs):
    operation = SCIENCE[name]
    return operation.execute(operation.validate(kwargs), None)


class ScienceContracts(unittest.TestCase):
    def check_value(self, result, expected):
        if isinstance(expected, dict):
            self.assertIsInstance(result, dict)
            for key, value in expected.items():
                self.assertIn(key, result)
                self.check_value(result[key], value)
        elif isinstance(expected, list):
            self.assertIsInstance(result, list)
            self.assertEqual(len(result), len(expected))
            for a, b in zip(result, expected):
                self.check_value(a, b)
        elif type(expected) in (float, int):
            self.assertIn(type(result), (float, int))
            self.assertTrue(math.isclose(result, expected, rel_tol=1e-10, abs_tol=1e-12), (result, expected))
        else:
            self.assertIs(type(result), type(expected))
            self.assertEqual(result, expected)

    def test_all_examples_and_closed_inputs(self):
        self.assertGreaterEqual(len(SCIENCE), 167)
        self.assertEqual(len(SCIENCE), len({op.fn for op in SCIENCE.values()}))
        for name, op in SCIENCE.items():
            with self.subTest(name=name):
                original = copy.deepcopy(op.example)
                self.assertTrue(op.expected)
                actual = run(name, **original)
                self.check_value(actual, op.expected)
                self.assertEqual(actual, json.loads(json.dumps(actual, allow_nan=False)))
                self.assertEqual(actual, op.fn(**original))
                self.assertEqual(original, op.example)
                with self.assertRaises(Refused):
                    run(name, **original, unexpected=True)
                bad = {**original, op.schema["required"][0]: None}
                with self.assertRaises(Refused):
                    run(name, **bad)

    def test_domain_errors_are_refusals(self):
        bad = {
            "finance.loan_schedule": {"months": 50001},
            "finance.irr": {"flows": [-100, 300, -150]},
            "finance.xnpv": {"dates": ["2021-02-29", "2022-04-03"]},
            "finance.risk_contributions": {"weights": [0.4, 0.5]},
            "finance.progressive_tax": {"thresholds": [0, 0]},
            "geo.destination": {"start": [90, 0]},
            "geo.tile_bounds": {"zoom": 10**12},
            "geometry.convex_intersection": {"a": [[0, 0], [2, 2], [0, 2], [2, 0]]},
            "geometry.ray_triangle": {"direction": [0, 0, 0]},
            "geometry.corner_fillet": {"radius": 100},
            "numerics.heat_rod": {"step": 0.51},
            "numerics.lambert_w": {"x": -0.4},
            "numerics.bilinear": {"queries": [[0, -1]]},
            "numerics.harmonic_grid": {"grid": [[0, 0, 0], [1], [1, 0, 0]]},
            "probability.bayes_update": {"likelihoods": [[0, 0]]},
            "probability.markov_path": {"steps": 10**12},
            "probability.dice_sum": {"sides": [2, 10**12]},
            "probability.hypergeometric": {"draws": 10**12},
            "signal.notch_design": {"center_hz": 500},
            "signal.adc_quantize": {"bits": 2**30},
            "signal.harmonic_distortion": {"values": [1]*64},
            "circuit.nodal_dc": {"resistors": [[1, 2, 5]]},
            "circuit.buck_ripple": {"load_a": 0.01},
            "circuit.resistor_bands": {"bands": ["red", "black", "black", "blue", "plum"]},
            "mechanics.beam_reactions": {"loads": [[-1, 2]]},
            "mechanics.gear_train": {"efficiencies": [1, -1]},
            "civil.hydraulic_jump": {"velocity_m_s": 1},
            "thermal.calorimetry": {"bodies": [[1, 10, -274], [1, 10, 10]]},
            "thermal.counterflow_area": {"hot_out": 20},
            "optics.prism_index": {"apex_deg": 170},
            "acoustic.room_modes": {"max_hz": 10**12},
            "astronomy.sidereal_time": {"timestamp": "2000-01-01T12:00:00"},
            "astronomy.kepler_orbit": {"eccentricity": 1},
        }
        for name, patch in bad.items():
            with self.subTest(name=name), self.assertRaises(Refused):
                run(name, **{**SCIENCE[name].example, **patch})

    def test_financial_cash_identities(self):
        for apr, months, extra in [(0, 11, 17), (0.052, 360, 100), (0.9, 480, 0), (1, 480, 0)]:
            report = run("finance.loan_schedule", principal=100000, apr=apr, months=months, extra=extra)
            payments = report["schedule"]
            self.assertAlmostEqual(math.fsum(p["principal"] for p in payments), 100000)
            self.assertEqual(payments[-1]["balance"], 0)
            for p in payments[:-1]:
                self.assertAlmostEqual(p["interest"]+p["principal"], report["payment"]+extra)
            self.assertLessEqual(payments[-1]["principal"]+payments[-1]["interest"], report["payment"]+extra+1e-6)
        self.assertEqual(run("finance.break_even", price=0.3, cost=0.2, fixed=0.3)["units"], 3)
        for rate in (-0.3, 0, 0.13):
            receipts = [40, 0, 15, 300]
            cost = sum(p/(1+rate)**i for i, p in enumerate(receipts, 1))
            self.assertAlmostEqual(run("finance.irr", flows=[-cost]+receipts)["irr"], rate)
        option = run("finance.black_scholes", spot=78, strike=80, rate=0.07, years=2, dividend=0.03, sigma=0.32)
        self.assertAlmostEqual(option["call"]-option["put"], 78*math.exp(-0.06)-80*math.exp(-0.14))

    def test_navigation_and_path_geometry(self):
        for start, az, km in [([43, 179], 100, 2300), ([-25, -76], 225, 200), ([65, 0], 0, 3333)]:
            midpoint = run("geo.destination", start=start, bearing_deg=az, km=km/2)["location"]
            end = run("geo.destination", start=start, bearing_deg=az, km=km)["location"]
            track = run("geo.cross_track", start=start, end=end, point=midpoint)
            self.assertAlmostEqual(track["cross_km"], 0)
            self.assertAlmostEqual(track["along_km"], km/2)
        self.check_value(run("geometry.circle_overlap", a=[0, 0], b=[1, 0], r=2, s=3),
                         {"area": 4*math.pi, "points": [[-2, 0]]})
        self.check_value(run("geometry.circle_overlap", a=[0, 0], b=[5, 0], r=2, s=3), {"area": 0})
        for depth in (0, 0.01, 1.25, 2.5):
            f = lambda z: run("geometry.cylinder_fill", radius=2, length=5, depth=z)["volume"]
            self.assertAlmostEqual(f(depth)+f(4-depth), 20*math.pi)
        a, b = [[0, 0], [5, 0], [2, 6]], [[1, -1], [1, 4], [4, 4], [4, -1]]
        x = run("geometry.convex_intersection", a=a, b=b)
        y = run("geometry.convex_intersection", a=b[::-1], b=a[::-1])
        self.assertAlmostEqual(x["area"], y["area"])
        self.assertTrue(0 < x["area"] < 15)

    def test_numerical_stability(self):
        for branch, x in [(0, 0.1), (0, -0.25), (-1, -0.25), (-1, -1e-200), (0, 1e12)]:
            w = run("numerics.lambert_w", x=x, branch=branch)["w"]
            self.assertAlmostEqual(w*math.exp(w)/x, 1)
        small, large = run("numerics.quadratic_roots", a=1, b=-1e12, c=1)["roots"]
        self.assertAlmostEqual(small[0]*large[0], 1)
        levels = run("numerics.level_set", x=list(range(8)), values=[1, 1, 1, 0, 1, 0, 2, 1], level=1)
        self.assertEqual(levels, {"points": [4, 5.5, 7], "spans": [[0, 2]]})
        plane = [[i+3*j for i in range(7)] for j in range(5)]
        samples = copy.deepcopy(plane)
        for row in samples[1:-1]:
            row[1:-1] = [0, 0, 0, 0, 0]
        answer = run("numerics.harmonic_grid", grid=samples, tolerance=1e-12)
        self.assertTrue(answer["converged"])
        self.check_value(answer["solution"], plane)

    def test_small_probability_spaces(self):
        urn = [1]*4+[0]*5
        outcomes = [sum(s) for s in itertools.combinations(urn, 4)]
        for k in range(5):
            result = run("probability.hypergeometric", population=len(urn), marked=4, draws=4, count=k)
            self.assertAlmostEqual(result["exact"], outcomes.count(k)/len(outcomes))
            self.assertAlmostEqual(result["at_least"], sum(i >= k for i in outcomes)/len(outcomes))
        for sides in ([2, 3, 4], [5, 5], [2, 2, 2, 2]):
            totals = [sum(p) for p in itertools.product(*(range(1, n+1) for n in sides))]
            check = run("probability.dice_sum", sides=sides, threshold=6)
            self.assertEqual(check["counts"], [totals.count(i) for i in range(min(totals), max(totals)+1)])
        self.assertAlmostEqual(run("probability.first_pattern", pattern="HHH")["mean_tosses"], 14)
        self.assertAlmostEqual(run("probability.first_pattern", pattern="HHT")["mean_tosses"], 8)
        self.assertAlmostEqual(run("probability.exponential_race", rates=[1, 2, 7, 11])["mean_rank"][0],
                               1+2/3+7/8+11/12)
        self.assertGreater(run("probability.normal_band", mean=0, sd=1, low=9, high=10)["inside"], 0)

    def test_spectral_and_filter_identities(self):
        n = 39
        samples = [math.cos(3*math.tau*i/n) for i in range(n)]
        answer = run("signal.spectral_derivative", values=samples, sample_hz=n)
        expected = [-3*math.tau*math.sin(3*math.tau*i/n) for i in range(n)]
        self.check_value(answer, {"per_second": expected})
        self.check_value(run("signal.analytic", values=samples), {"envelope": [1]*n})
        response = run("signal.notch_design", sample_hz=1000, center_hz=100, quality=10)
        z = complex(math.cos(math.pi/5), -math.sin(math.pi/5))
        self.assertAlmostEqual(abs(sum(c*z**i for i, c in enumerate(response["numerator"]))), 0)

    def test_electrical_balance(self):
        edges = [[0, 1, 21], [1, 2, 30], [1, 3, 75], [3, 0, 100], [2, 3, 100]]
        injection = [0.02, -0.01, 0.03]
        net = run("circuit.nodal_dc", resistors=edges, injections_a=injection)
        balance = [0]*4
        for (a, b, r), current in zip(edges, net["currents_a"]):
            balance[a] += current
            balance[b] -= current
            self.assertAlmostEqual(net["volts"][a]-net["volts"][b], current*r)
        self.check_value(balance[1:], injection)
        self.assertAlmostEqual(sum(i*v for i, v in zip(injection, net["volts"][1:])), net["power_w"])
        open_end = run("circuit.reflection", resistance=0, reactance=100, line_ohm=50)
        self.assertIsNone(open_end["vswr"])
        self.assertEqual(open_end["reflected_fraction"], 1)

    def test_mechanical_conservation(self):
        rng = random.Random(760)
        for _ in range(20):
            a, b = rng.uniform(1, 10), rng.uniform(1, 10)
            u, v = rng.uniform(0, 10), rng.uniform(-10, 0)
            impact = run("mechanics.contact_impact", left_kg=a, right_kg=b, left_m_s=u, right_m_s=v,
                         restitution=rng.random())
            r, s = impact["after_m_s"]
            self.assertAlmostEqual(a*u+b*v, a*r+b*s)
            self.assertAlmostEqual((a*(u*u-r*r)+b*(v*v-s*s))/2, impact["energy_loss_j"])
            forces = [[rng.random()*10, rng.random()*20] for _ in range(5)]
            reactions = run("mechanics.beam_reactions", span_m=10, loads=forces, uniform_n_m=5)
            left, right = reactions["left_n"], reactions["right_n"]
            self.assertAlmostEqual(left+right, sum(p for x, p in forces)+50)
            self.assertAlmostEqual(10*right, sum(x*p for x, p in forces)+250)
            for i in range(101):
                x = i/10
                moment = left*x-2.5*x**2-sum(p*max(x-a, 0) for a, p in forces)
                self.assertLessEqual(moment, reactions["max_moment_nm"]+1e-10)

    def test_heat_and_waves(self):
        mixed = run("thermal.calorimetry", bodies=[[3, 400, 24], [7, 500, 13], [1, 4000, 70]])
        self.assertAlmostEqual(sum(mixed["absorbed_j"]), 0)
        tir = run("optics.fresnel", incident_deg=50, n1=1.5, n2=1)
        self.assertTrue(tir["total_internal"])
        self.assertIsNone(tir["refracted_deg"])
        self.assertTrue(run("optics.lens_pair", first_mm=150, second_mm=-50, spacing_mm=100)["afocal"])
        cancelled = run("acoustic.interference", first_pa=2, second_pa=2, hz=440, path_delta_m=0, phase_deg=180)
        self.assertEqual(cancelled, {"pressure_pa": 0, "spl_db": None})

    def test_orbits_and_time(self):
        utc = run("astronomy.sidereal_time", timestamp="2000-01-01T12:00:00Z", longitude_deg=10)
        local = run("astronomy.sidereal_time", timestamp="2000-01-01T20:00:00+08:00", longitude_deg=10)
        self.assertEqual(utc, local)
        for m in (-91, 1, 270, 386):
            for e in (0, 0.9, 0.9999):
                p = run("astronomy.kepler_orbit", mean_deg=m, eccentricity=e, semimajor_au=5)
                E = math.radians(p["eccentric_deg"])
                self.assertAlmostEqual(math.degrees(E-e*math.sin(E)), m % 360)
                self.assertTrue(5*(1-e) <= p["radius_au"] <= 5*(1+e))
        self.assertEqual(run("astronomy.visibility", latitude_deg=80, dec_deg=45)["hours"], 24)
        self.assertEqual(run("astronomy.visibility", latitude_deg=80, dec_deg=-45)["hours"], 0)


if __name__ == "__main__":
    unittest.main()
