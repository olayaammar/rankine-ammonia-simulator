"""Cycle fermé: P haute et titre vapeur en sortie HX-2 fixent la boucle."""
from .thermodynamics import Thermo
from .equipment import turbine,pump,condenser,evaporator

ORDER=['1','2','3','4','1A','DEPTH WATER IN','DEPTH WATER OUT','SURFACE WATER IN','SURFACE WATER OUT']


def stream_row(th,state,mass):
    T,P,z,b=state.T,state.P,state.z,state.beta
    return dict(T_K=T,T_C=T-273.15,P_Pa=P,P_atm=P/101325,mass_kg_s=mass,mol_s=mass/th.mw(z),
        h_kJ_kg=state.h,s_kJ_kgK=state.s,vapor_mol=b,vapor_mass=state.vapor_mass,z_NH3=z,z_H2O=1-z,
        mass_NH3_kg_s=mass*z*th.M[0]/th.mw(z),mass_H2O_kg_s=mass*(1-z)*th.M[1]/th.mw(z),
        liquid_NH3=state.x if b<1-1e-10 else None, liquid_H2O=1-state.x if b<1-1e-10 else None,
        vapor_NH3=state.y if b>1e-10 else None, vapor_H2O=1-state.y if b>1e-10 else None,
        liquid_kg_s=mass*(1-state.vapor_mass),vapor_kg_s=mass*state.vapor_mass,
        NH3_mol_s=mass/th.mw(z)*z,H2O_mol_s=mass/th.mw(z)*(1-z),
        liquid_mol_s=mass/th.mw(z)*(1-b),vapor_mol_s=mass/th.mw(z)*b)


def simulate(cfg):
    th=Thermo(cfg); m=cfg['ammonia_mass_kg_s']; pl=cfg['P_low_Pa']; ph=cfg['P_high_Pa']
    cold=cfg['cold_feed']; hot=cfg['hot_feed']; mc=cold['mass_kg_s']; mh=hot['mass_kg_s']
    if min(m,mc,mh)<=0: raise ValueError('Les débits doivent être strictement positifs')
    if cfg['condenser_vapor']!=0 or cfg['evaporator_vapor']!=1: raise ValueError('Ce cycle exige liquide saturé et vapeur saturée')
    c=th.tp(cold['T_K'],cold['P_Pa'],cold['z_NH3']); h=th.tp(hot['T_K'],hot['P_Pa'],hot['z_NH3'])
    # Recycle analytique: la spécification P haute / VF=1 donne un état unique.
    s1=th.saturated(ph,1.,cfg['evaporator_vapor'])
    s2,wt,s2s=turbine(th,s1,pl,m,cfg['turbine_efficiency'])
    s3,co,qc=condenser(th,s2,c,m,mc,cfg['condenser_vapor'])
    s4,wp,rho=pump(th,s3,ph,m,cfg['pump_efficiency'])
    s1a,ho,qe=evaporator(th,s4,h,m,mh,cfg['evaporator_vapor'])
    states=dict(zip(ORDER,[s1,s2,s3,s4,s1a,c,co,h,ho])); flows=[m]*5+[mc]*2+[mh]*2
    rows={k:stream_row(th,states[k],flow) for k,flow in zip(ORDER,flows)}
    powers={'X-1':wt,'PUMP-1':wp,'HX-3':qc,'HX-2':qe}
    perf=performance(powers,rows)
    perf.update(turbine_isentropic_efficiency=(s1.h-s2.h)/(s1.h-s2s.h),pump_efficiency=cfg['pump_efficiency'],pump_inlet_density_kg_m3=rho,
        turbine_isentropic_outlet_h_kJ_kg=s2s.h,turbine_isentropic_outlet_s_kJ_kgK=s2s.s)
    return rows,powers,perf


def performance(powers,rows):
    wt,wp,qc,qe=(powers[k] for k in ['X-1','PUMP-1','HX-3','HX-2'])
    return dict(net_power_kW=wt-wp,thermal_efficiency_percent=100*(wt-wp)/qe,
        back_work_ratio_percent=100*wp/wt,carnot_internal_percent=100*(1-rows['3']['T_K']/rows['1']['T_K']),
        carnot_sources_percent=100*(1-rows['DEPTH WATER IN']['T_K']/rows['SURFACE WATER IN']['T_K']),
        turbine_specific_work_kJ_kg=wt/rows['1']['mass_kg_s'],pump_specific_work_kJ_kg=wp/rows['3']['mass_kg_s'],
        condensed_NH3_kg_s=rows['2']['mass_kg_s']*(rows['2']['vapor_mass']-rows['3']['vapor_mass']),
        evaporated_NH3_kg_s=rows['4']['mass_kg_s']*(rows['1A']['vapor_mass']-rows['4']['vapor_mass']))
