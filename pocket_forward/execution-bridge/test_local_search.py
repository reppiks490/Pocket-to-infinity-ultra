"""Offline intent search against live registration metadata and small synthetic inventories."""
import copy
import json
import time
import unittest

from local_search import search
from pocket_executor import Executor


def row(name, description, required=(), optional=()):
    return dict(route=name, description=description, kind='local_compute',
                input_schema=dict(required=list(required),
                                  properties={key: {} for key in (*required, *optional)}))


class LocalSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def no_network(*args, **kwargs):
            raise AssertionError('Search must not dispatch a request')

        executor = Executor(http=no_network)
        cls.rows = [executor.describe(k) for k in executor.routes]

    def test_realistic_queries(self):
        cases = {
            'read a comma separated file': 'data.csv_parse',
            'standard deviation': 'math.summary',
            'voronoi diagram': 'mapping.voronoi',
            'monthly payments on a fixed mortgage': 'finance.loan_schedule',
            'extra repayments on a fixed rate mortgage': 'finance.loan_schedule',
            'mean of weighted samples': 'math.weighted_mean',
            'count weekdays excluding holidays': 'calendar.business_days',
            'please find meeting availability': 'calendar.meeting_slots',
            'pull text from a DOCX': 'doc.docx_read',
            'export a DOCX document': 'doc.docx_create',
            'extract speaker notes from a presentation': 'doc.pptx_read',
            'produce editable powerpoint slides with charts': 'doc.pptx_create',
            'make me a workbook in xlsx with frozen headers': 'doc.xlsx_create',
            'rank my documents with BM25': 'retrieve.bm25',
            'filter out duplicates from records': 'data.deduplicate',
            'represent a nested JSON object as rows': 'tree.flatten',
            'correct drift in an SRT file': 'caption.retime',
            'root mean square signal envelope': 'signal.envelope_rms',
            'cheapest path between nodes with weighted edges': 'graph.shortest_path',
            'schedule workers for shifts with rest gaps': 'solver.shift_roster',
            'use haversine to calculate km between coordinates': 'geo.great_circle',
            'when is the next quarter moon': 'sky.lunar_phases',
            'generate a deck of flashcards': 'study.flashcards',
            'WCAG AA text color contrast check': 'palette.contrast',
            'make an embroidery design on a grid': 'art.cross_stitch',
            'lake and mountain watercolour scene': 'art.watercolor',
            'draw a bouquet of daisy blooms': 'art.botanical',
            'measured period of a damped pendulum': 'dynamics.pendulum_motion',
            'two stars around their barycenter': 'dynamics.binary_orbit',
            'when does a tank spill over': 'dynamics.reservoir',
            'effective resistance for parallel resistors': 'physics.parallel_resistance',
            'lead time variability and safety stock': 'stock.reorder_point',
            'get area under the ROC curve': 'stats.roc_auc',
            'pack several boxes in one carton': 'layout.cargo',
            'scan my Python for TODO comments': 'source.python_todos',
            'NPS from customer responses': 'support.net_promoter',
            'convert pounds to kilograms': 'units.convert',
        }
        for query, route in cases.items():
            with self.subTest(query=query):
                results = search(self.rows, query)
                self.assertTrue(results)
                self.assertEqual(results[0]['route'], route)
                self.assertLessEqual(len(results), 8)
                self.assertEqual(results, sorted(results, key=lambda r: (-r['score'], r['route'])))
                for item in results:
                    self.assertEqual(set(item), {'route', 'description', 'score', 'reasons', 'matched', 'missing'})
                    self.assertTrue(0 < item['score'] < 100)
                    self.assertTrue(item['reasons'])
                    self.assertTrue(all(isinstance(s, str) for s in item['reasons']))

    def test_partial_and_misspelled_inputs(self):
        for query, route in [('morgage repyments', 'finance.loan_schedule'),
                             ('shorest pth', 'graph.shortest_path'),
                             ('watercolo', 'art.watercolor'),
                             ('creat a powepoint', 'doc.pptx_create'),
                             ('pendulmu motion', 'dynamics.pendulum_motion'),
                             ('contast wcag', 'palette.contrast'),
                             ('finance.loan_shedule', 'finance.loan_schedule'),
                             ('graph.shortest_pa', 'graph.shortest_path')]:
            with self.subTest(query=query):
                hit = search(self.rows, query, limit=1)
                self.assertEqual([r['route'] for r in hit], [route])
                self.assertLess(hit[0]['score'], 100)

    def test_exact_routes_required_and_optional_fields(self):
        result = search(self.rows, '  FINANCE.LOAN_SCHEDULE ', ['extra', 'principal', 'extra', 'private'])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['score'], 100)
        self.assertEqual(result[0]['matched'], ['extra', 'principal'])
        self.assertCountEqual(result[0]['missing'], ['months', 'apr'])
        self.assertNotIn('private', json.dumps(result))
        for record in self.rows:
            if record['kind'] == 'local_compute':
                hit = search([record], record['route'])
                self.assertEqual([r['route'] for r in hit], [record['route']])

    def test_ambiguous_search_is_stable_and_fields_only_break_ties(self):
        shared = 'Estimate a distance from coordinates'
        rows = [row('b.distance', shared, ['latitude', 'longitude'], ['unit']),
                row('a.distance', shared, ['x', 'y'], ['unit']),
                row('c.unrelated', 'Create a monthly invoice', ['latitude', 'longitude'])]
        results = search(rows, 'distance')
        self.assertEqual([r['route'] for r in results], ['a.distance', 'b.distance'])
        self.assertEqual(results[0]['score'], results[1]['score'])
        self.assertEqual(search(reversed(rows), 'distance'), results)
        self.assertEqual(search(rows, 'distance', limit=1), results[:1])
        chosen = search(rows, 'distance', ['longitude', 'latitude', 'unit'])
        self.assertEqual([r['route'] for r in chosen], ['b.distance', 'a.distance'])
        self.assertGreater(chosen[0]['score'], chosen[1]['score'])
        self.assertEqual(chosen[0]['missing'], [])
        self.assertEqual(chosen[1]['missing'], ['x', 'y'])
        self.assertEqual(chosen[1]['matched'], ['unit'])
        self.assertEqual(search(rows, 'a.distance', ['latitude', 'longitude'])[0]['route'], 'a.distance')
        self.assertEqual(search(rows, 'gibberish', ['latitude', 'longitude']), [])
        self.assertEqual(search(rows, ' ', ['x', 'y']), [])

    def test_public_providers_and_unknown_routes_are_excluded(self):
        local = row('custom.whistle', 'Estimate whistle frequency')
        provider = dict(local, kind='public_read', route='other.whistle')
        rows = [local, provider, dict(local, route='fake.whistle', provider_tool='remote'),
                dict(local, route='absent.whistle', status='UNBOUND'),
                dict(local, route='remote.whistle', kind='remote')]
        self.assertEqual([r['route'] for r in search(rows, 'whistle')], ['custom.whistle'])
        for item in rows[1:]:
            self.assertEqual(search(rows, item['route']), [])
        self.assertEqual(search(rows, 'finance.loan_schedule'), [])
        self.assertEqual(search(rows, 'mortgage payments'), [])
        self.assertEqual(search([], 'whistle'), [])
        self.assertEqual(search(self.rows, 'github.search'), [])
        self.assertEqual(search(self.rows, 'doc.missing_tool'), [])
        # A missing writer must not silently suggest the corresponding reader.
        reduced = [r for r in self.rows if r['route'] != 'doc.pptx_create']
        self.assertEqual(search(reduced, 'doc.pptx_create', ['data']), [])
        self.assertEqual(search(self.rows, 'finance.loan_delete'), [])

    def test_prefiltered_browser_inventory_and_untrusted_example_values(self):
        def never_called(*args, **kwargs):
            raise AssertionError('A tool handler was invoked')

        entry = dict(route='custom.thermometer', description='Thermometer reading',
                     example_arguments={'degrees': 'private content'}, handler=never_called)
        rows = [entry]
        before = copy.deepcopy(rows)
        result = search(rows, 'thermometer', ['degrees', 'unknown'])
        self.assertEqual(result[0]['matched'], ['degrees'])
        self.assertEqual(search(rows, 'thermometer')[0]['missing'], [])
        self.assertNotIn('private content', json.dumps(result))
        self.assertEqual(search(rows, 'private content'), [])
        self.assertEqual(rows, before)

    def test_cache_follows_mutation_and_does_not_reuse_results(self):
        rows = [row('custom.estimate', 'Zeppelin capacity', ['volume'])]
        original = search(rows, 'zeppelin')
        self.assertEqual(len(original), 1)
        original[0]['reasons'].clear()
        original[0]['missing'].clear()
        again = search(rows, 'zeppelin')
        self.assertTrue(again[0]['reasons'])
        self.assertEqual(again[0]['missing'], ['volume'])
        rows[0]['input_schema']['required'].append('pressure')
        self.assertEqual(search(rows, 'zeppelin')[0]['missing'], ['volume', 'pressure'])
        rows[0]['description'] = 'Windmill capacity'
        self.assertEqual(search(rows, 'zeppelin'), [])
        self.assertEqual(search(rows, 'windmill')[0]['route'], 'custom.estimate')
        rows[0]['kind'] = 'public_read'
        self.assertEqual(search(rows, 'windmill'), [])

    def test_no_result_for_nonsense_or_unsupported_actions(self):
        for text in ('', '   ', '???', 'the and of', 'please help', 'create a file', 'qwertyuiop',
                     'zzzzzxyzzy', 'flurm blork snazzle', 'make me tea', 'book me a flight to Paris',
                     'what is the capital of Spain', 'buy me concert tickets', 'live stock quote',
                     'send an email', 'install dependencies', 'what is the weather today',
                     'convert currency', 'hello world', 'polar bears in Antarctica'):
            with self.subTest(query=text):
                self.assertEqual(search(self.rows, text, ['rows', 'text', 'values']), [])

    def test_currency_constraints_are_not_exchange_services(self):
        for query in ("convert currency", "currency exchange", "currency conversion",
                      "convert currencies from this transaction CSV"):
            self.assertEqual(search(self.rows, query, ["text"]), [], query)
        self.assertEqual(search(self.rows, "parse a single currency bank statement")[0]["route"],
                         "cashbook.read")
        self.assertEqual(search(self.rows, "monthly cash flow from my ledger")[0]["route"],
                         "cashbook.monthly")
        # The guard must also accept a genuine conversion contract.
        extra = row("example.fx", "Convert currency using a supplied rate", ["rate"])
        self.assertEqual(search([*self.rows, extra], "currency conversion")[0]["route"], "example.fx")

    def test_malformed_arguments_and_conflicting_contracts(self):
        self.assertEqual(search(None, 'csv'), [])
        for query in (None, {}, b'csv', 4, 'm' * 513):
            self.assertEqual(search(self.rows, query), [])
        for fields in ('name', {'name': 'secret'}, [4], ['x'] * 129, ['field=value']):
            self.assertEqual(search(self.rows, 'csv', fields), [])
        for limit in (-1, 0, True, 1.5, '4'):
            self.assertEqual(search(self.rows, 'csv', limit=limit), [])
        malformed = [{}, None, [], dict(route=123), dict(route='bad name', description='CSV'),
                     dict(route='broken.csv', description=['CSV'])]
        self.assertEqual(search(malformed, 'csv'), [])
        item = row('one.route', 'Violet')
        self.assertEqual(len(search([item, item], 'one.route')), 1)
        conflict = dict(item, description='Vermilion')
        self.assertEqual(search([item, conflict], 'one.route'), [])
        self.assertEqual(search([conflict, item], 'one.route'), [])

    def test_bounded_repeated_queries(self):
        # CPU time avoids failures due to unrelated work on a shared machine.
        search(self.rows, 'loan')
        start = time.process_time()
        for _ in range(15):
            for query in ('schedule', 'meeting slots', 'morgage repyments', 'csv', 'read spreadsheet'):
                self.assertTrue(search(self.rows, query, limit=3))
        self.assertLess(time.process_time() - start, 6)


if __name__ == '__main__':
    unittest.main()
