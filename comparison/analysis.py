"""Comparaison quantitative; références nulles ou absentes jamais divisées."""
import pandas as pd
import numpy as np
from simulation.cycle import ORDER,performance


def reference_rows(ref, cfg):
    out={}
    M1=cfg['compounds']['Ammonia']['M']; M2=cfg['compounds']['Water']['M']
    for key in ORDER:
        r=dict(ref[key]); z=r['z_NH3']; m=r['mass_kg_s']; mw=z*M1+(1-z)*M2
        r.update(T_C=r['T_K']-273.15,P_atm=r['P_Pa']/101325,
            mass_NH3_kg_s=m*z*M1/mw,mass_H2O_kg_s=m*(1-z)*M2/mw,
            vapor_kg_s=m*r['vapor_mass'],liquid_kg_s=m*(1-r['vapor_mass']),
            NH3_mol_s=r['mol_s']*z,H2O_mol_s=r['mol_s']*(1-z),
            liquid_mol_s=r['mol_s']*(1-r['vapor_mol']),vapor_mol_s=r['mol_s']*r['vapor_mol'])
        out[key]=r
    return out


def compare(a,b,group):
    """a = référence DWSIM, b = simulation Python."""
    lines=[]
    for name, props in a.items():
        for k, ref in props.items():
            if k not in b[name]: continue
            val=b[name][k]
            if ref is None or val is None:
                delta=abs_err=rel=None; note='Phase absente / non applicable'
            else:
                delta=val-ref; abs_err=abs(delta)
                # Températures relatives sur Kelvin, pas sur Celsius.
                if k=='T_C': rel=100*abs_err/abs(ref+273.15); note='Écart relatif sur Kelvin'
                elif abs(ref)<1e-12: rel=None; note='Référence nulle : écart relatif non défini'
                else: rel=100*abs_err/abs(ref); note=''
            lines.append(dict(group=group,item=name,property=k,DWSIM=ref,Python=val,delta=delta,absolute_error=abs_err,relative_error_percent=rel,note=note))
    return pd.DataFrame(lines)


def balances(rows,powers):
    # Entrées - sorties. Q/W positif selon la colonne; résidu énergétique en kW.
    blocks=[('X-1',['1'],['2'],0,powers['X-1']),('HX-3',['2','DEPTH WATER IN'],['3','DEPTH WATER OUT'],0,0),
            ('PUMP-1',['3'],['4'],0,-powers['PUMP-1']),('HX-2',['4','SURFACE WATER IN'],['1A','SURFACE WATER OUT'],0,0),
            ('R-1',['1A'],['1'],0,0),('Cycle NH3',['1'],['1A'],powers['HX-2']-powers['HX-3'],powers['X-1']-powers['PUMP-1']),
            ('Installation globale',['DEPTH WATER IN','SURFACE WATER IN'],['DEPTH WATER OUT','SURFACE WATER OUT'],0,powers['X-1']-powers['PUMP-1'])]
    result=[]
    for name,ins,outs,q,w in blocks:
        def total(tags,prop): return sum(rows[k][prop] for k in tags)
        def energy(tags): return sum(rows[k]['mass_kg_s']*rows[k]['h_kJ_kg'] for k in tags)
        mi,mo=total(ins,'mass_kg_s'),total(outs,'mass_kg_s'); ei,eo=energy(ins),energy(outs)
        result.append(dict(equipment=name,mass_in_kg_s=mi,mass_out_kg_s=mo,mass_residual_kg_s=mi-mo,
            NH3_residual_kg_s=total(ins,'mass_NH3_kg_s')-total(outs,'mass_NH3_kg_s'),
            H2O_residual_kg_s=total(ins,'mass_H2O_kg_s')-total(outs,'mass_H2O_kg_s'),
            enthalpy_in_kW=ei,enthalpy_out_kW=eo,heat_in_kW=q,work_out_kW=w,energy_residual_kW=ei-eo+q-w))
    return pd.DataFrame(result)


def exchanger_balances(rows,powers):
    pairs=[('HX-3','2','3','DEPTH WATER IN','DEPTH WATER OUT'),('HX-2','SURFACE WATER IN','SURFACE WATER OUT','4','1A')]
    out=[]
    for name,hi,ho,ci,co in pairs:
        h=lambda t:rows[t]['h_kJ_kg']*rows[t]['mass_kg_s']
        hot=h(hi)-h(ho); cold=h(co)-h(ci)
        out.append(dict(equipment=name,hot_loss_kW=hot,cold_gain_kW=cold,reported_duty_kW=powers[name],hot_minus_cold_kW=hot-cold,
                        duty_minus_hot_kW=powers[name]-hot,duty_minus_cold_kW=powers[name]-cold,
                        terminal_delta_T1_K=rows[hi]['T_K']-rows[co]['T_K'],terminal_delta_T2_K=rows[ho]['T_K']-rows[ci]['T_K']))
    return pd.DataFrame(out)


def frame(rows): return pd.DataFrame.from_dict(rows,orient='index').rename_axis('stream').reset_index()
