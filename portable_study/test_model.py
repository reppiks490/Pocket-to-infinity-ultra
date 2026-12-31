import importlib.util
import unittest


class Model(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('study_model'))
        from study_model import assess
        self.run_study = assess
        self.runs = dict(before="id,value\ncold,100\nwarm,50\n",after="id,value\nwarm,46\ncold,96\n")
        self.spec = dict(title="Timing review",question="Should we invest?",metric="Latency",unit="ms",
                         runs=self.runs,objective=dict(better='lower',min_gain=3,max_regression=0))

    def test_matches_by_id_instead_of_position(self):
        result = self.run_study(self.spec)
        self.assertEqual(result['rows'],[dict(id='cold',before=100,after=96),dict(id='warm',before=50,after=46)])
        self.assertEqual(result['stats']['mean_delta'],-4)
        self.assertEqual(result['decision']['verdict'],'meets_target')

    def test_quality_gate_ignores_rounded_display_values(self):
        self.runs['after'] = "id,value\nwarm,50.0000001\ncold,2"
        report = self.run_study(self.spec)
        self.assertEqual(report['decision']['exceptions'], ['warm'])
        self.assertEqual(report['decision']['verdict'], 'regression')
        self.assertLess(report['stats']['mean_delta'],-40)

    def test_indeterminate_interval_and_missed_target(self):
        self.runs['after'] = 'id,value\ncold,90\nwarm,50'
        self.assertEqual(self.run_study(self.spec)['decision']['verdict'],'inconclusive')
        self.spec['objective']['better'] = 'higher'
        self.spec['objective']['max_regression'] = 12
        self.runs['after'] = 'id,value\ncold,92\nwarm,42'
        self.assertEqual(self.run_study(self.spec)['decision']['verdict'],'misses_target')
        self.runs['after'] = 'id,value\ncold,103\nwarm,53'
        self.assertEqual(self.run_study(self.spec)['decision']['verdict'],'meets_target')

    def test_evidence_gate_independent_of_numbers(self):
        self.spec['claims'] = [dict(id='C',quote='x',claim='y',source_id='s')]
        r = self.run_study(self.spec)
        self.assertEqual(r['decision']['verdict'],'meets_target')
        self.assertEqual(r['evidence_review'],['C'])
        self.assertTrue(r['needs_review'])

    def test_rejects_lossy_pairs(self):
        for bad in ['id,value\nwarm,3','id,value\ncold,1\nwarm,2\nwarm,2', 'id,value\ncold,nan\nwarm,3',
                    'id,value\ncold,1\nwarm,2\nadded,3','id,value\ncold,1\nwarm,02ms',
                    'id,value\ncold,1\nwarm,1e-9999','id,value\ncold,1,3\nwarm,3',
                    'other,value\ncold,1\nwarm,2','id,value\ncold,2\n"warm,2']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.run_study(dict(self.spec,runs=dict(self.runs,after=bad)))

    def test_no_ignored_fields_or_implicit_targets(self):
        for patch in [dict(foo='z'),dict(rows=[]),dict(metric='bad\x00'),dict(objective=None),
                      dict(plan=None),dict(unit=''),dict(title='x'*101),dict(question=None),
                      dict(objective=dict(better='lower',min_gain=-1,max_regression=1)),
                      dict(objective=dict(better='lower',min_gain=True,max_regression=1))]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.run_study(dict(self.spec,**patch))
        del self.spec['objective']
        self.assertEqual(self.run_study(self.spec)['decision']['verdict'],'descriptive')

    def test_decimal_thresholds_use_declared_values(self):
        for before, after, better, verdict in [(1,1.1,'lower','misses_target'),(.2,.3,'higher','meets_target')]:
            spec=dict(self.spec,objective=dict(better=better,min_gain=.1,max_regression=.1))
            spec.pop('runs')
            spec['rows'] = [dict(id=str(i),before=before,after=after) for i in range(10)]
            result = self.run_study(spec)
            self.assertEqual(result['decision']['verdict'],verdict)
            self.assertEqual(result['stats']['mean_delta'],.1)

    def test_reject_irrecoverable_csv_changes(self):
        for value in ('100000000.000000001','2e9999999999999999999999'):
            self.runs['before'] = 'id,value\ncold,' + value + '\nwarm,15'
            with self.assertRaises(ValueError):
                self.run_study(self.spec)
