import unittest
import copy
from pathlib import Path
import numpy as np
from simulation.source import extract
from simulation.thermodynamics import Thermo
from simulation.cycle import simulate
from comparison.analysis import balances,compare,reference_rows,exchanger_balances

BASE=Path(__file__).resolve().parents[1]

class TestCycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg,cls.raw,cls.ref=extract(BASE/'data/COMPLETE_FLOWSHEET.dwxmz')
        cls.th=Thermo(cls.cfg); cls.rows,cls.eq,cls.perf=simulate(cls.cfg)

    def test_source_composition(self):
        self.assertEqual(self.cfg['cold_feed']['z_NH3'],.5)
        self.assertEqual(self.cfg['hot_feed']['z_NH3'],0.)
        self.assertEqual(self.cfg['turbine_efficiency'],.75)
        self.assertEqual(self.cfg['pump_efficiency'],.75)

    def test_saturation(self):
        for p in [self.cfg['P_low_Pa'],self.cfg['P_high_Pa']]:
            T=self.th.tsat(p,0); self.assertAlmostEqual(self.th.psat(T,0)/p,1.,places=9)
            self.assertGreater(self.th.saturated(p,1.,1).h,self.th.saturated(p,1.,0).h)

    def test_equilibrium(self):
        f=self.cfg['cold_feed']; s=self.th.tp(f['T_K'],f['P_Pa'],f['z_NH3'])
        self.assertAlmostEqual(s.z,(1-s.beta)*s.x+s.beta*s.y,places=9)
        res=np.log(self.th.comp(s.x))+self.th.lnphi(s.T,s.P,s.x,True)-np.log(self.th.comp(s.y))-self.th.lnphi(s.T,s.P,s.y,False)
        self.assertLess(np.max(abs(res)),1e-7)

    def test_ph_ps(self):
        a=self.th.saturated(self.cfg['P_low_Pa'],1.,.35)
        self.assertAlmostEqual(self.th.ph(a.P,a.z,a.h).beta,a.beta,places=9)
        self.assertAlmostEqual(self.th.ps(a.P,a.z,a.s).beta,a.beta,places=9)

    def test_mass_energy(self):
        b=balances(self.rows,self.eq)
        for k in ['mass_residual_kg_s','NH3_residual_kg_s','H2O_residual_kg_s']:
            self.assertLess(b[k].abs().max(),1e-10)
        self.assertLess(b.energy_residual_kW.abs().max(),1e-5)
        x=exchanger_balances(self.rows,self.eq)
        self.assertLess(x.hot_minus_cold_kW.abs().max(),1e-5)
        self.assertTrue((x[['terminal_delta_T1_K','terminal_delta_T2_K']]>0).all().all())

    def test_cycle_closure(self):
        self.assertEqual(self.rows['1'],self.rows['1A'])
        self.assertGreater(self.eq['X-1'],self.eq['PUMP-1'])
        self.assertAlmostEqual(self.perf['turbine_isentropic_efficiency'],.75,places=8)
        self.assertGreater(self.rows['2']['s_kJ_kgK'],self.rows['1']['s_kJ_kgK'])
        self.assertGreater(self.rows['4']['s_kJ_kgK'],self.rows['3']['s_kJ_kgK'])
        self.assertLess(self.perf['thermal_efficiency_percent'],self.perf['carnot_internal_percent'])

    def test_reference_agreement(self):
        # Tolérance de validation de ce cas (non une égalité imposée).
        for k in self.ref:
            self.assertLess(abs(self.eq[k]-self.ref[k])/self.ref[k],.001)
        self.assertLess(abs(self.rows['DEPTH WATER OUT']['T_K']-self.raw['DEPTH WATER OUT']['T_K']),.5)

    def test_independent_response(self):
        c=copy.deepcopy(self.cfg); c['turbine_efficiency']=.65
        _,eq,_=simulate(c)
        self.assertLess(eq['X-1'],self.eq['X-1'])
        self.assertAlmostEqual(eq['X-1']/self.eq['X-1'],.65/.75,places=8)
        c['ammonia_mass_kg_s']=0
        with self.assertRaises(ValueError): simulate(c)

    def test_zero_relative_error(self):
        result=compare({'test':{'x':0.}},{'test':{'x':1.}},'test')
        self.assertTrue(result.relative_error_percent.isna().all())
        self.assertEqual(result.absolute_error.iloc[0],1.)

    def test_alternative_method(self):
        c=copy.deepcopy(self.cfg); c['python_caloric_method']='LK'
        rows,eq,_=simulate(c)
        self.assertLess(balances(rows,eq).energy_residual_kW.abs().max(),1e-5)
        self.assertNotAlmostEqual(eq['X-1'],self.eq['X-1'],places=3)

if __name__=='__main__': unittest.main()
