import json,unittest
from pathlib import Path
from replicate_upgrade import nominal,panel,reference_records

BASE=Path(__file__).resolve().parents[1]/'neid-comb-upgrade-2024'
AUDIT=BASE/'audit.json' if BASE.exists() else Path('reference_audit.json')
ORDERS=BASE/'order_rvs.csv' if BASE.exists() else Path('reference_orders.csv')

class Replication(unittest.TestCase):
    def test_original_result_locks_orders(self):
        r=json.loads(AUDIT.read_text())
        rec=reference_records(r,ORDERS)
        o=r['tests']['snr30_berv5_modified0']['orders']
        rows,bad=nominal(rec)
        self.assertFalse(bad)
        out=panel(rows,30,o)
        self.assertEqual(out['negative_pairs'],11)
        self.assertAlmostEqual(out['means_m_s']['switch_minus_mean_controls'],-5.24286674139,places=9)
        self.assertEqual(out['orders'],o)

    def test_missing_order_drops_pair_not_order(self):
        r=json.loads(AUDIT.read_text())
        rec=reference_records(r,ORDERS)
        o=r['tests']['snr30_berv5_modified0']['orders']
        rows,bad=nominal(rec)
        this=next(iter(rows))
        rows[this][0]['orders'].pop(o['switch_candidate'][0])
        out=panel(rows,30,o)
        self.assertEqual(out['orders'],o)
        self.assertEqual(out['rejected_order_support'],[this])

if __name__=='__main__':unittest.main()
