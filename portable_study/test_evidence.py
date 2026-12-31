import hashlib
import unittest
import importlib.util


class Evidence(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('study_evidence'), 'No evidence engine')
        from study_evidence import audit
        self.audit = audit
        self.sources = [{'id':'memo','title':'Test memo','pages':[
            {'page':2,'text':'🌄  Books  cost\n  $13 each.'},
            {'page':1,'text':'aaaa costs $13.'}]}]
        self.claim = {'id':'a','source_id':'memo','claim':'The price is $13','quote':'Books cost $13'}

    def check(self, **changes):
        return self.audit(self.sources,[dict(self.claim, **changes)])[0]

    def test_normalization_preserves_original_unicode_span_and_digest(self):
        row = self.check()
        self.assertEqual((row['page'],row['start'],row['end'],row['status']), (2,3,20,'normalized'))
        span = self.sources[0]['pages'][0]['text'][row['start']:row['end']]
        self.assertEqual(span,'Books  cost\n  $13')
        self.assertEqual(row['span_sha256'],hashlib.sha256(span.encode()).hexdigest())

    def test_ambiguity_includes_overlaps_and_equal_pages(self):
        for q in ['aa','$13']:
            r = self.check(quote=q)
            self.assertEqual(r['status'],'ambiguous')
            self.assertIsNone(r['start'])
        self.assertEqual(self.check(page=1,quote='$13')['status'],'exact')
        self.assertEqual(self.check(page=2,quote='Books  cost\n  $13')['status'],'exact')

    def test_missing_evidence_is_never_presented_as_a_hit(self):
        for kwargs, status in [({'page':3},'missing_page'),({'quote':'$14'},'not_found'),
                              ({'source_id':'other'},'missing_source'),({'quote':'books'},'not_found')]:
            r = self.check(**kwargs)
            self.assertEqual(r['status'], status)
            self.assertIsNone(r['span_sha256'])

    def test_refuses_ambiguous_inputs(self):
        for claims in [[self.claim]*2, [dict(self.claim,quote='   ')], [dict(self.claim,page=True)],
                       [dict(self.claim,extra=1)], [dict(self.claim,claim='x'*301)],
                       [dict(self.claim,quote='x\x00')], [dict(self.claim,source_id='../x')]]:
            with self.assertRaises(ValueError): self.audit(self.sources,claims)
        for sources in [self.sources*2, [dict(self.sources[0],pages=self.sources[0]['pages']*2)]]:
            with self.assertRaises(ValueError): self.audit(sources,[self.claim])

    def test_requested_proportion_uses_decimal_rounding_only_on_anchored_numbers(self):
        for source, claim, verdict in [
            ('30 of 50','80%','mismatch'),('30/50','60%','consistent'),
            ('1 out of 8','13%','consistent'),('1/8','12.4%','mismatch'),
            ('100/100','100.00%','consistent'),('3/0','30%','unresolved'),
            ('1000 of 500','20%','unresolved'),('1/2 and 1/4','50%','unresolved'),
            ('3.1/2','50%','unresolved'),('1/2','-50%','unresolved'),
            ('1/2','50% and 10%','unresolved'), ('-1/2','50%','unresolved'),
            ('12/31/2024', '39%','unresolved'),('2 of 3','66.67%','consistent')]:
            with self.subTest(source=source, claim=claim):
                self.sources[0]['pages'][0]['text'] = source
                r = self.check(quote=source,claim=claim,check_rate=True)
                self.assertEqual(r['rate_status'],verdict)
                self.assertEqual(r['status'],'exact')
        self.assertEqual(self.check(quote='30/50',claim='60%',check_rate=True)['rate_status'],'unresolved')
        with self.assertRaises(ValueError):self.check(check_rate=1)

    def test_no_partial_numeric_tokens_or_dates(self):
        for source,quote in [('130 of 500','30 of 50'),('30 of 50,000','30 of 50'),
                             ('3 / 5 / 2025','3 / 5'),('3 / 5 / 2025','3 / 5 / 2025'),
                             ('−30 of 50','30 of 50')]:
            self.sources[0]['pages'][0]['text'] = source
            row = self.check(quote=quote,claim='60%',check_rate=True)
            self.assertEqual(row['rate_status'],'unresolved')
