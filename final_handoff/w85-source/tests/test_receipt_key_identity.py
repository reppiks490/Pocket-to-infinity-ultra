"""Nonordinary mapping keys must not certify or poison receipt labels."""
import unittest
import receipt_compare as m
from test_receipt_compare import BASE,row
class ForeignKey(str):pass
def foreign(value,field):return {ForeignKey(k) if k==field else k:v for k,v in value.items()}
class ReceiptKeyIdentity(unittest.TestCase):
    def test_baseline_nonordinary_key_refused(self):
        with self.assertRaises(ValueError):m.compare(foreign(BASE,"scope"),[],artifact_mode="exact")
    def test_matching_nonordinary_row_not_counted(self):
        x=foreign(row(run_id="3"*32,receipt_group="4"*64),"count")
        r=m.compare(BASE,[x],artifact_mode="exact")
        self.assertEqual(r["matching_distinct_group_labels"],0)
        self.assertEqual(r["comparisons"][0]["reason"],"INVALID_RECEIPT")
    def test_invalid_key_cannot_poison_ordinary_label(self):
        x=row(run_id="3"*32,receipt_group="4"*64)
        y=foreign(dict(x,count=4),"count")
        for rows in ([x,y],[y,x]):
            r=m.compare(BASE,rows,artifact_mode="exact")
            self.assertEqual(r["matching_distinct_group_labels"],1)
            self.assertEqual(r["conflicting_run_labels"],0)
            self.assertEqual(r["conflicting_group_labels"],0)
            self.assertFalse(r["execution_authorized"])
