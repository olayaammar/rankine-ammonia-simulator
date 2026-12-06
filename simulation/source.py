"""Lecture des données et références du fichier DWSIM natif (unités SI)."""
import json
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path


def extract(path):
    with zipfile.ZipFile(path) as archive:
        xml = next(n for n in archive.namelist() if n.endswith('.xml'))
        root = ET.fromstring(archive.read(xml))
    tags = {o.findtext('Name'): o.findtext('Tag') for o in root.find('GraphicObjects')}
    objs = {tags[o.findtext('Name')]: o for o in root.find('SimulationObjects')}
    streams = {}
    for tag, obj in objs.items():
        phases = obj.find('Phases')
        if phases is None:
            continue
        p = phases[0].findall('Properties')[-1]
        v = phases[2].findall('Properties')[-1]
        c = {k.findtext('Name'): k for k in phases[0].find('Compounds')}
        streams[tag] = dict(T_K=float(p.findtext('temperature')), P_Pa=float(p.findtext('pressure')),
            mass_kg_s=float(p.findtext('massflow')), mol_s=float(p.findtext('molarflow')),
            h_kJ_kg=float(p.findtext('enthalpy')), s_kJ_kgK=float(p.findtext('entropy')),
            vapor_mol=float(v.findtext('molarfraction') or 0), vapor_mass=float(v.findtext('massfraction') or 0),
            z_NH3=float(c['Ammonia'].findtext('MoleFraction')), z_H2O=float(c['Water'].findtext('MoleFraction')),
            density_kg_m3=float(p.findtext('density')))
        for i, name in [(1,'liquid'), (2,'vapor')]:
            comps = {k.findtext('Name'): k for k in phases[i].find('Compounds')}
            frac = (1-streams[tag]['vapor_mol']) if i==1 else streams[tag]['vapor_mol']
            for comp, short in [('Ammonia','NH3'),('Water','H2O')]:
                streams[tag][f'{name}_{short}'] = float(comps[comp].findtext('MoleFraction') or 0) if frac>1e-10 else None
    compounds = {}
    for c in root.find('Compounds'):
        f = lambda k: float(c.findtext(k))
        compounds[c.findtext('Name')] = dict(M=f('Molar_Weight')/1000, Tc=f('Critical_Temperature'), Pc=f('Critical_Pressure'),
            omega=f('Acentric_Factor'), Vc=f('Critical_Volume')/1000,
            cp=[f('Ideal_Gas_Heat_Capacity_Const_'+k) for k in 'ABCDE'],
            psat=[f('Vapor_Pressure_Constant_'+k) for k in 'ABCDE'],
            rho=[f('Liquid_Density_Const_'+k) for k in 'ABCDE'])
    pp = root.find('PropertyPackages')[0]
    low = float(objs['X-1'].findtext('POut')); high = float(objs['PUMP-1'].findtext('Pout'))
    config = dict(P_low_Pa=low,P_high_Pa=high, ammonia_mass_kg_s=streams['1']['mass_kg_s'],
        turbine_efficiency=float(objs['X-1'].findtext('AdiabaticEfficiency'))/100,
        pump_efficiency=float(objs['PUMP-1'].findtext('Eficiencia'))/100,
        cold_feed={k:streams['DEPTH WATER IN'][k] for k in ['T_K','P_Pa','mass_kg_s','z_NH3']},
        hot_feed={k:streams['SURFACE WATER IN'][k] for k in ['T_K','P_Pa','mass_kg_s','z_NH3']},
        condenser_vapor=float(objs['HX-3'].findtext('OutletVaporFraction1')),
        evaporator_vapor=float(objs['HX-2'].findtext('OutletVaporFraction1')),
        kij=float(pp.find('InteractionParameters')[0].attrib['Value']), compounds=compounds,
        property_package=pp.findtext('ComponentName'), caloric_method=pp.findtext('EnthalpyEntropyCpCvCalculationMode'),
        version=root.findtext('GeneralInfo/BuildVersion'),
        eos_caloric_mode=pp.findtext('LiquidEnthalpyEntropyCpCvCalculationMode_EOS'), python_caloric_method='PR',
        exchanger_specs={t:{k:objs[t].findtext(k) for k in ['CalculationMode','OutletVaporFraction1','HeatLoss','HotSidePressureDrop','ColdSidePressureDrop']} for t in ['HX-2','HX-3']})
    equipment={'X-1':float(objs['E1'].findtext('EnergyFlow')),'PUMP-1':float(objs['E4'].findtext('EnergyFlow')),
        'HX-3':float(objs['HX-3'].findtext('Q')),'HX-2':float(objs['HX-2'].findtext('Q'))}
    return config, streams, equipment

if __name__ == '__main__':
    base=Path(__file__).resolve().parents[1]
    cfg, _, _ = extract(base/'data/COMPLETE_FLOWSHEET.dwxmz')
    (base/'config/operating_conditions.json').write_text(json.dumps(cfg,indent=2),encoding='utf-8')
