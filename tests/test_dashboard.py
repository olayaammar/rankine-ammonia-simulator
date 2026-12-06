import io
import unittest
import zipfile
from dashboard import NOMINAL, make_config, execute


def nominal_args():
    c=NOMINAL
    return [c['P_low_Pa']/101325,c['P_high_Pa']/101325,c['ammonia_mass_kg_s'],
            c['turbine_efficiency'],c['pump_efficiency'],c['cold_feed']['T_K']-273.15,
            c['hot_feed']['T_K']-273.15,c['cold_feed']['mass_kg_s'],c['hot_feed']['mass_kg_s']]


class TestDashboard(unittest.TestCase):
    def test_nominal_and_exports(self):
        cfg=make_config(*nominal_args())
        self.assertEqual(cfg,NOMINAL)
        r=execute(cfg)
        self.assertTrue(r['same'])
        self.assertAlmostEqual(r['perf']['net_power_kW'],31.6949884424,places=6)
        self.assertEqual(len(r['tables']),15)
        self.assertEqual(len(r['figures']),14)
        with zipfile.ZipFile(io.BytesIO(r['archive'])) as z:
            self.assertIsNone(z.testzip())
            self.assertIn('results/comparison_all.csv',z.namelist())

    def test_modified_conditions(self):
        args=nominal_args(); args[3]=.65
        r=execute(make_config(*args))
        self.assertFalse(r['same'])
        self.assertLess(r['perf']['net_power_kW'],31.6949884424)

    def test_invalid_pressures(self):
        args=nominal_args(); args[0]=args[1]
        with self.assertRaises(ValueError): make_config(*args)


if __name__=='__main__': unittest.main()
