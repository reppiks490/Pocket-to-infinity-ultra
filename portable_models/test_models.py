"""Independent identities, known solutions and invalid cases for the evidence lab."""
import copy
import json
import math
from pathlib import Path
import unittest

import calculations as lab

EXAMPLES = json.loads((Path(__file__).resolve().parent / 'examples.json').read_text())


def run(name, **changes):
    data = {**EXAMPLES[name], **changes}
    return lab.compute(name,data)


class ModelTests(unittest.TestCase):
    def test_registry_contract(self):
        routes = lab.SCHEMAS
        self.assertEqual(routes.keys(), EXAMPLES.keys())
        for name, r in routes.items():
            with self.subTest(name=name):
                self.assertEqual(set(r['required']), set(EXAMPLES[name]))
                before = copy.deepcopy(EXAMPLES[name])
                json.dumps(run(name), allow_nan=False)
                self.assertEqual(EXAMPLES[name], before)
                for bad in ({}, [], None, dict(before, extra=1)):
                    with self.assertRaises(ValueError):
                        lab.validate(name, bad)
                for key in before:
                    for value in (None, False, '4', [], math.nan, math.inf):
                        with self.assertRaises(ValueError):
                            lab.validate(name, {**before, key: value})

    def test_tree_projection(self):
        r = run('forecast.reconcile_hierarchy', parents=[-1,0,0], forecasts=[10,3,4],
                variances=[1,1,1])
        self.assertEqual(r['reconciled'], [9,4,5])
        self.assertAlmostEqual(r['weighted_adjustment_cost'], 3)
        multi = run('forecast.reconcile_hierarchy')['reconciled']
        self.assertAlmostEqual(multi[0], multi[1]+multi[2])
        self.assertAlmostEqual(multi[1], multi[3]+multi[4])
        with self.assertRaises(ValueError):
            run('forecast.reconcile_hierarchy', parents=[-1,2,1,0,0])

    def test_ensemble_no_lookahead(self):
        r = run('forecast.online_ensemble', actuals=[0,10], predictions=[[0,10],[0,10]],
                next=[0,10], learning_rate=1, loss_scale=10)
        self.assertAlmostEqual(r['combined'][0], 5)
        self.assertAlmostEqual(r['combined'][1], 10/(1+math.e))
        self.assertAlmostEqual(r['next_prediction'], 5)
        with self.assertRaises(ValueError):
            run('forecast.online_ensemble', next=[1,2])

    def test_local_level_static_and_dynamic(self):
        r = run('forecast.local_level', observations=[1,2,3], initial_mean=0, initial_variance=1,
                process_variance=0, measurement_variance=1)
        self.assertAlmostEqual(r['filtered'][-1], 1.5)
        self.assertAlmostEqual(r['measurement_variances'][0], 1.25)
        for v in r['smoothed']:
            self.assertAlmostEqual(v, 1.5)
        d = run('forecast.local_level')
        self.assertAlmostEqual(d['measurement_variances'][-1] - d['measurement_variances'][0], 2.1)

    def test_seasonal_odd_and_even(self):
        for p, seasonal in [(4, [1,3,-2,-2]), (3, [2,-4,2])]:
            y = [i+seasonal[i%p] for i in range(3*p)]
            r = run('forecast.seasonal_decompose', values=y, period=p)
            self.assertEqual(r['seasonal'], seasonal)
            self.assertEqual(r['adjusted'], list(range(3*p)))
            self.assertIsNone(r['trend'][0])
            self.assertEqual(r['residuals'][p], 0)
        with self.assertRaises(ValueError):
            run('forecast.seasonal_decompose', period=7)

    def test_beam_midpoint(self):
        # Euler-Bernoulli closed forms for the central point load and distributed load.
        for point, density in ((1500,0), (0,300), (1500,300)):
            r = run('physics.beam_profile', load_position_m=2, point_load_n=point,
                    uniform_load_n_m=density)
            self.assertAlmostEqual(r['max_deflection_location_m'], 2)
            self.assertAlmostEqual(r['max_deflection_m'], (point*4**3/48+5*density*4**4/384)/1.6e6)
            self.assertAlmostEqual(r['left_reaction_n'], point/2 + 2*density)
            self.assertAlmostEqual(r['max_moment_nm'], point + 2*density)
            self.assertAlmostEqual(r['deflection_m'][-1], 0)
        with self.assertRaises(ValueError):
            run('physics.beam_profile', load_position_m=4.1)

    def test_forced_vibration(self):
        r = run('physics.vibration_response', frequencies_hz=[0,20/(2*math.pi)])
        self.assertAlmostEqual(r['amplitude_m'][0], 20/800)
        self.assertAlmostEqual(r['amplitude_m'][1], 20/(8*20))
        self.assertAlmostEqual(r['phase_lag_rad'][1], math.pi/2)
        self.assertIsNone(run('physics.vibration_response', damping_ns_m=90)['resonant_hz'])

    def test_wind_curve_boundaries(self):
        r = run('physics.wind_turbine_yield', speeds_m_s=[2,4,8,14,23,25,26])
        self.assertEqual(r['gross_power_kw'], [0,42.5,350,1000,1000,0,0])
        self.assertAlmostEqual(r['net_energy_kwh'], 2392.5*.5*.9)
        self.assertAlmostEqual(r['net_capacity_factor'], 2392.5*.9/7000)
        with self.assertRaises(ValueError):
            run('physics.wind_turbine_yield', curve_speeds_m_s=[3,5,8,8,14])

    def test_fin_heat_balance_and_large_arguments(self):
        r = run('physics.fin_heat_transfer')
        self.assertAlmostEqual(r['temperature_c'][0], 90)
        self.assertAlmostEqual(r['heat_w'], r['efficiency']*30*.044*.05*65)
        cold = run('physics.fin_heat_transfer', base_c=0)
        self.assertLess(cold['heat_w'], 0)
        steep = run('physics.fin_heat_transfer', conductivity_w_mk=.01, convection_w_m2k=1e4)
        self.assertAlmostEqual(steep['temperature_c'][-1], 25)
