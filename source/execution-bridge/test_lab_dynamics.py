"""Independent analytical checks for the portable dynamics models and export formats."""
import base64
import csv
import hashlib
import io
import math
import unittest
import xml.etree.ElementTree as ET

from lab_core import Refused, TOOLS
from pocket_executor import Executor


def run(name, **args):
    op = TOOLS['dynamics.' + name]
    return op.execute(op.validate(args), None)


class DynamicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executor = Executor()

    def check_expected(self, actual, expected):
        if isinstance(expected, dict):
            for key, value in expected.items():
                self.check_expected(actual[key], value)
        elif isinstance(expected, list):
            self.assertEqual(len(actual), len(expected))
            for a, b in zip(actual, expected):
                self.check_expected(a, b)
        elif type(expected) in (int, float):
            self.assertIn(type(actual), (int, float))
            self.assertAlmostEqual(actual, expected, delta=1e-8)
        else:
            self.assertEqual(actual, expected)

    def test_registered_examples_and_diagnostics(self):
        for name in ('linear_schedule', 'pendulum_motion', 'binary_orbit', 'solar_collector',
                     'reservoir', 'transient_queue', 'replenishment', 'phase_svg'):
            with self.subTest(name=name):
                route = 'dynamics.' + name
                op = TOOLS[route]
                receipt = self.executor.run(route, op.example, 'execute')
                self.assertEqual(receipt['status'], 'EXECUTED')
                self.assertEqual(receipt['evidence_grade'], 'local_compute')
                result = receipt['result']
                self.check_expected(result, op.expected)
                self.assertEqual(result, run(name, **op.example))
                with self.assertRaises(Refused):
                    run(name, **op.example, extra=0)
                if name == 'phase_svg':
                    continue
                accuracy = result['accuracy']
                self.assertEqual(accuracy['status'], 'completed')
                self.assertGreater(accuracy['accepted'], 0)
                self.assertGreater(accuracy['min_step'], 0)
                self.assertLessEqual(accuracy['min_step'], accuracy['max_step'])
                self.assertLessEqual(accuracy['max_accepted_error_ratio'], 1)
                self.assertTrue(all(len(r) == len(result['columns']) for r in result['rows']))
                self.assertTrue(all(a[0] < b[0] for a, b in zip(result['rows'], result['rows'][1:])))

    def read_file(self, result, mime):
        self.assertEqual(result['file']['mime'], mime)
        data = base64.b64decode(result['file']['base64'], validate=True)
        self.assertEqual(len(data), result['bytes'])
        self.assertEqual(hashlib.sha256(data).hexdigest(), result['sha256'])
        return data.decode('utf-8')

    def test_discontinuous_forcing_and_csv_roundtrip(self):
        args = dict(matrix=[[0, 1], [0, 0]], initial=[2, 0],
                    forcing=[[1, 0, 2], [3, 0, -1]], times=[0, .25, 1, 1.5, 2.75, 3])
        result = run('linear_schedule', **args)
        self.assertEqual([row[0] for row in result['rows']], args['times'])
        for t, position, velocity in result['rows']:
            u = max(0, t - 1)
            self.assertAlmostEqual(position, 2 + t*t - 1.5*u*u)
            self.assertAlmostEqual(velocity, 2*t - 3*u)
        exported = run('linear_schedule', **args, csv_output=True)
        table = list(csv.reader(io.StringIO(self.read_file(exported, 'text/csv'))))
        self.assertEqual(table[0], ['time', 'y0', 'y1'])
        self.assertEqual([list(map(float, row)) for row in table[1:]], result['rows'])
        self.assertEqual(exported['state'], result['rows'][-1][1:])
        self.assertEqual(exported['samples'], len(table) - 1)

    def test_exponential_dynamics_and_step_exhaustion(self):
        args = dict(matrix=[[-3]], initial=[2], forcing=[[1, 0], [2, 3]], times=[.4, 1.6])
        result = run('linear_schedule', **args, rtol=1e-11, atol=1e-12)
        for t, y in result['rows']:
            expected = 2*math.exp(-3*t) + 1 - math.exp(-3*max(0, t-1))
            self.assertAlmostEqual(y, expected, delta=1e-10)
        for matrix in ([[0]], [[-30]]):
            partial = run('linear_schedule', **{**args, 'matrix': matrix}, max_steps=1)
            self.assertFalse(partial['completed'])
            self.assertEqual(partial['accuracy']['status'], 'step_limit')
            self.assertEqual(partial['accuracy']['accepted'] + partial['accuracy']['rejected'], 1)
            self.assertLess(partial['reached'], partial['requested_end'])
            self.assertEqual(partial['rows'][-1], [partial['reached'], *partial['state']])
            self.assertEqual(partial['samples'], len(partial['rows']))
            if matrix == [[0]]:
                self.assertGreater(partial['reached'], 0)
            else:
                self.assertEqual(partial['reached'], 0)
                self.assertIsNone(partial['accuracy']['min_step'])

    def test_pendulum_exact_period_and_crossing_direction(self):
        # Complete elliptic integral via the arithmetic-geometric mean.
        for angle in (12, 90, -120):
            a, b = 1, math.cos(math.radians(angle) / 2)
            for _ in range(7):
                a, b = (a+b)/2, math.sqrt(a*b)
            period = math.tau * math.sqrt(1.5/9.80665) / a
            result = run('pendulum_motion', length_m=1.5, angle_deg=angle,
                         duration_s=3*period, samples=6)
            self.assertAlmostEqual(result['period_s'], period, delta=2e-7)
            crossings = result['downward_crossings_s']
            self.assertEqual(len(crossings), 3)
            for k, t in enumerate(crossings):
                self.assertAlmostEqual(t, (k + (.25 if angle > 0 else .75))*period, delta=3e-7)

    def test_pendulum_damping_energy_budget(self):
        result = run('pendulum_motion', length_m=2, angle_deg=75, duration_s=9, drag_per_s=.35)
        initial = 2*9.80665*(1 - math.cos(math.radians(75)))
        before = 0
        for _, angle, rate, mechanical, lost in result['rows']:
            expected = 2*rate**2 + 2*9.80665*(1 - math.cos(math.radians(angle)))
            self.assertAlmostEqual(mechanical, expected, delta=1e-10)
            self.assertAlmostEqual(mechanical + lost, initial, delta=1e-6)
            self.assertGreaterEqual(lost, before)
            before = lost
        self.assertGreater(result['dissipated_j_kg'], .9*initial)
        short = run('pendulum_motion', length_m=1, angle_deg=60, duration_s=.01)
        self.assertIsNone(short['period_s'])
        self.assertEqual(short['downward_crossings_s'], [])

    def test_orbit_barycenter_vis_viva_and_apsides(self):
        for eccentricity in (0, .45, .9):
            result = run('binary_orbit', primary_solar=3, secondary_solar=1, axis_au=4,
                         eccentricity=eccentricity, samples=40)
            rows = result['rows']
            self.assertAlmostEqual(rows[-1][0], 4)
            self.assertAlmostEqual(rows[20][5], 4*(1 + eccentricity), delta=2e-7)
            self.assertAlmostEqual(rows[-1][5], 4*(1 - eccentricity), delta=2e-7)
            for _, x1, y1, x2, y2, separation, speed in rows:
                self.assertAlmostEqual(3*x1 + x2, 0)
                self.assertAlmostEqual(3*y1 + y2, 0)
                self.assertAlmostEqual(math.hypot(x2-x1, y2-y1), separation)
                expected = math.tau*math.sqrt(4*(2/separation - 1/4))
                self.assertAlmostEqual(speed, expected, delta=1e-7)
            self.assertLess(result['max_relative_angular_momentum_drift'], 1e-8)
            self.assertLess(result['max_relative_energy_drift'], 1e-8)

    def test_collector_no_loss_heating_and_tank_dilution(self):
        result = run('solar_collector', area_m2=2, storage_l=100, initial_c=[20, 80],
                     weather=[[100, 800, 20, 1, 10], [300, 200, 20, .5, 10]],
                     exchange_w_k=0, convection_w_m2k=0, emissivity=0, storage_w_k=0)
        self.assertEqual(result['draw_l'], 200)
        for row, draw, energy in zip(result['rows'], [0, 100, 200], [0, 120000, 180000]):
            _, panel, tank, absorbed, delivered, loss = row
            self.assertAlmostEqual(panel, 20 + energy/16000)
            self.assertAlmostEqual(tank, 10 + 70*math.exp(-draw/100), delta=1e-7)
            self.assertAlmostEqual(absorbed, energy/3.6e6)
            self.assertAlmostEqual(delivered, (80-tank)*100*4180/3.6e6)
            self.assertEqual(loss, 0)
        self.assertLess(abs(result['balance_error_j']), 1e-5)

    def test_reservoir_spill_drain_refill(self):
        result = run('reservoir', base_m2=1, rim_m2=1, height_m=1, initial_m=0,
                     outlet_m2=.05, inflows=[[10, 1], [11, 1], [30, 0], [40, 1]])
        events = result['events']
        self.assertEqual([e['kind'] for e in events], ['spill_start', 'dry', 'spill_start'])
        k = .62*.05*math.sqrt(2*9.80665)
        # Integrate dh / (1 - k sqrt(h)) from empty to full.
        fill = -2*(math.log1p(-k) + k)/k**2
        for event, time in zip(events, [fill, 11 + 2/k, 30 + fill]):
            self.assertAlmostEqual(event['time_s'], time, delta=1e-7)
        for _, h, stored, supplied, drained, spilled in result['rows']:
            self.assertAlmostEqual(stored, h)
            self.assertAlmostEqual(supplied, stored + drained + spilled, delta=1e-7)
        widening = run('reservoir', base_m2=2, rim_m2=5, height_m=2, initial_m=0,
                       outlet_m2=0, inflows=[[8, 1], [10, 2]])
        self.assertAlmostEqual(widening['stored_m3'], 7)
        self.assertAlmostEqual(widening['spilled_m3'], 5)
        self.assertAlmostEqual(widening['events'][0]['time_s'], 7)

    def test_finite_queue_poisson_arrivals_and_changing_staff(self):
        result = run('transient_queue', capacity=4, initial=0, schedule=[[2, 1.5, 1, 0]])
        exact = [math.exp(-3) * 3**i / math.factorial(i) for i in range(4)]
        self.check_expected(result['final_probabilities'], exact + [1-sum(exact)])
        expected_blocked = 3 - sum(i*p for i, p in enumerate(result['final_probabilities']))
        self.assertAlmostEqual(result['blocked'], expected_blocked)
        self.assertEqual(result['served'], 0)
        result = run('transient_queue', capacity=6, initial=4,
                     schedule=[[2, 0, 1, 0], [4, 3, 2, 2], [8, 0, 2, 6]])
        self.assertAlmostEqual(result['rows'][1][-1], 8)
        self.assertAlmostEqual(sum(result['final_probabilities']), 1)
        self.assertGreaterEqual(min(result['final_probabilities']), -1e-12)
        self.assertAlmostEqual(10, result['served'] + result['blocked'] + result['rows'][-1][1])
        self.assertAlmostEqual(result['rows'][-1][1], result['rows'][-2][1]*math.exp(-8))

    def test_replenishment_cost_and_exponential_delivery(self):
        args = dict(initial_stock=10, initial_pipeline=0, target_stock=0, lead_days=2,
                    adjust_days=1, max_order_day=0, demand=[[5, 4]], holding_cost=2, shortage_cost=3)
        result = run('replenishment', **args)
        self.assertAlmostEqual(result['net_stock'], -10)
        self.assertAlmostEqual(result['stock_unit_days'], 12.5)
        self.assertAlmostEqual(result['backlog_unit_days'], 12.5)
        self.assertAlmostEqual(result['cost'], 62.5)
        result = run('replenishment', **{**args, 'initial_pipeline': 20, 'demand': [[1, 2], [4, 3]]})
        self.assertAlmostEqual(result['pipeline'], 20*math.exp(-2))
        self.assertAlmostEqual(result['delivered'], 20*(1-math.exp(-2)))
        self.assertAlmostEqual(result['net_stock'] + result['pipeline'], 19)
        self.assertAlmostEqual(result['balance_error'], 0)

    def test_phase_chart_column_selection_and_irregular_times(self):
        result = run('phase_svg', rows=[[1, 2, 4, 8], [2, 2, 0, 4], [5, 2, -1, 2]],
                     x_col=3, y_col=1, x_label='X & Y', y_label='<test>', time_label='hours')
        self.assertEqual(result['x_range'], [2, 8])
        self.assertEqual(result['y_range'], [2, 2])
        root = ET.fromstring(self.read_file(result, 'image/svg+xml'))
        self.assertEqual(root.find('{*}title').text, 'X & Y and <test> over hours')
        traces = root.findall('.//{*}polyline')
        self.assertEqual(len(traces), 2)
        for i, trace in enumerate(traces):
            points = [tuple(map(float, pair.split(','))) for pair in trace.get('points').split()]
            self.assertEqual(len(points), 3)
            (x0, y0), (x1, y1), (x2, y2) = points
            self.assertAlmostEqual((x1-x0)/(x2-x0), .25)
            if i == 0:
                self.assertTrue(y0 < y1 < y2)
            else:
                self.assertEqual(y0, y1)
                self.assertEqual(y1, y2)

    def test_invalid_inputs_and_schedule_boundaries(self):
        cases = {
            'linear_schedule': [dict(matrix=[[1, 2]]), dict(initial=[]), dict(forcing=[]),
                                dict(forcing=[[1, 1], [1, 2]]), dict(forcing=[[1]]), dict(times=[1, 1]),
                                dict(times=[1.1, 1]), dict(times=[3]), dict(rtol=0), dict(atol=math.nan),
                                dict(max_steps=True), dict(max_steps=12001), dict(csv_output=1)],
            'pendulum_motion': [dict(angle_deg=0), dict(length_m=-1), dict(drag_per_s=-1),
                                dict(duration_s=300), dict(samples=257)],
            'binary_orbit': [dict(eccentricity=1), dict(primary_solar=0), dict(axis_au=0),
                             dict(cycles=7), dict(samples=True)],
            'solar_collector': [dict(initial_c=[10]), dict(initial_c=[30, 101]), dict(absorption=1.1),
                                dict(weather=[[1, 500, 25, -1, 0]]), dict(weather=[[1, 400, 5, 1]])],
            'reservoir': [dict(rim_m2=1), dict(outlet_m2=.11), dict(initial_m=2),
                          dict(inflows=[[1, -1]]), dict(inflows=[[5, 0], [4, 1]])],
            'transient_queue': [dict(initial=2), dict(capacity=33), dict(schedule=[[1, 1, 1, 1.5]]),
                                dict(schedule=[[0, 1, 1, 1]]), dict(schedule=[[1, 0, -1, 1]])],
            'replenishment': [dict(demand=[[1, -1]]), dict(lead_days=0), dict(shortage_cost=-1),
                              dict(demand=[[i+1, 1] for i in range(97)])],
            'phase_svg': [dict(rows=[[1, 2, 3], [2, 3]]), dict(rows=[[1, 2, 3], [1, 3, 4]]),
                          dict(rows=[[1, 2, 3], [2, math.inf, 4]]), dict(x_label='\n'),
                          dict(x_col=0), dict(y_col=1), dict(y_col=3)],
        }
        for name, patches in cases.items():
            for patch in patches:
                with self.subTest(name=name, patch=patch), self.assertRaises(Refused):
                    run(name, **{**TOOLS['dynamics.' + name].example, **patch})


if __name__ == '__main__':
    unittest.main()
