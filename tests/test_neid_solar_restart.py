"""Run with python -m unittest discover -s tests -p test_neid_solar_restart.py."""
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('solar_restart',root/'scripts/audit_neid_solar_restart.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

class SolarRestart(unittest.TestCase):
    def test_pinned_observational_benchmark(self):
        r = audit.analyse(audit.DATA)
        self.assertEqual((len(r['blue_orders']),len(r['anchor_orders'])),(34,13))
        self.assertAlmostEqual(r['blue_minus_anchor_m_s']['equal'],16.305612473076,places=10)
        self.assertGreater(min(r['equal_weight_leave_one_order_range_m_s']),0)
        self.assertTrue(set(r['unstable_zero_weight_orders']).isdisjoint(r['blue_orders']+r['anchor_orders']))

    def test_shared_run_shift_cancels(self):
        blue=[dict(delta_m_s=5,weight=2),dict(delta_m_s=7,weight=1)]
        anchor=[dict(delta_m_s=2,weight=1),dict(delta_m_s=3,weight=2)]
        for method in ['equal','median','published_weight']:
            shifted=lambda rows:[dict(r,delta_m_s=r['delta_m_s']+123) for r in rows]
            self.assertAlmostEqual(audit.contrast(blue,anchor,method),
                                   audit.contrast(shifted(blue),shifted(anchor),method))

    def test_rejects_corrupted_input(self):
        with tempfile.TemporaryDirectory() as p:
            p=Path(p)
            for name in audit.PINS:
                shutil.copyfile(audit.DATA/name,p/name)
            with (p/'run_offsets.csv').open('a') as f:
                f.write('unexpected change')
            with self.assertRaisesRegex(ValueError,'checksum'):
                audit.analyse(p)
