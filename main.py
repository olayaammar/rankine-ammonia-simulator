"""Exécution du modèle et génération automatique des résultats (sans GUI)."""
import argparse
import json
from pathlib import Path
import pandas as pd
from simulation.source import extract
from simulation.cycle import simulate,performance
from comparison.analysis import reference_rows,compare,balances,exchanger_balances,frame
from comparison.plots import generate

BASE=Path(__file__).resolve().parent


def run(method='PR',output=None,config_path=None,quiet=False):
    extracted,raw,eq_ref=extract(BASE/'data/COMPLETE_FLOWSHEET.dwxmz')
    cfg=json.loads(Path(config_path or BASE/'config/operating_conditions.json').read_text(encoding='utf-8'))
    # Aucun état de sortie ni aucune puissance DWSIM n'est transmis au solveur.
    cfg['python_caloric_method']=method
    output=Path(output or (BASE if method=='PR' else BASE/'alternative_LK'))
    out=output/'results'; figs=output/'figures'; out.mkdir(parents=True,exist_ok=True); figs.mkdir(parents=True,exist_ok=True)
    ref=reference_rows(raw,extracted)
    py,eq_py,perf_py=simulate(cfg)
    perf_ref=performance(eq_ref,ref)
    perf_ref.update(turbine_isentropic_efficiency=extracted['turbine_efficiency'],pump_efficiency=extracted['pump_efficiency'],pump_inlet_density_kg_m3=raw['3']['density_kg_m3'])
    # Indiquer explicitement si l'utilisateur a modifié le cas de référence.
    expected=dict(extracted); expected['python_caloric_method']=method
    same=cfg==expected
    for name,df in [('dwsim_streams',frame(ref)),('python_streams',frame(py))]: df.to_csv(out/f'{name}.csv',index=False,float_format='%.12g')
    eq=compare({k:{'power_kW':v} for k,v in eq_ref.items()},{k:{'power_kW':v} for k,v in eq_py.items()},'equipment')
    comp=compare(ref,py,'stream')
    perf=compare({'cycle':perf_ref},{'cycle':perf_py},'performance')
    all_comparisons=pd.concat([comp,eq,perf],ignore_index=True)
    for name,df in [('comparison_streams',comp),('comparison_equipment',eq),('comparison_performance',perf),('comparison_all',all_comparisons)]: df.to_csv(out/f'{name}.csv',index=False,float_format='%.12g')
    for name,rows,powers in [('dwsim',ref,eq_ref),('python',py,eq_py)]:
        balances(rows,powers).to_csv(out/f'balances_{name}.csv',index=False,float_format='%.12g')
        exchanger_balances(rows,powers).to_csv(out/f'exchangers_{name}.csv',index=False,float_format='%.12g')
    bp=balances(py,eq_py); br=balances(ref,eq_ref)
    compare(br.set_index('equipment').to_dict('index'),bp.set_index('equipment').to_dict('index'),'balance').to_csv(out/'comparison_balances.csv',index=False,float_format='%.12g')
    for tag,eqs,perf_rows in [('dwsim',eq_ref,perf_ref),('python',eq_py,perf_py)]:
        pd.DataFrame([{'equipment':k,'power_kW':v,'type':'work' if k in ['X-1','PUMP-1'] else 'heat'} for k,v in eqs.items()]).to_csv(out/f'equipment_{tag}.csv',index=False,float_format='%.12g')
        pd.DataFrame([{'indicator':k,'value':v} for k,v in perf_rows.items()]).to_csv(out/f'performance_{tag}.csv',index=False,float_format='%.12g')
    energy_error=float(bp.energy_residual_kW.abs().max()); mass_error=float(bp.mass_residual_kg_s.abs().max())
    if energy_error>1e-5 or mass_error>1e-10: raise RuntimeError('Bilans Python non fermés')
    # Le fichier texte contient aussi les limites, pour éviter de confondre accord et validation expérimentale.
    summary=[f'Méthode calorique Python : {method}',f'DWSIM sauvegardé : {extracted["version"]}',f'Cas identique aux données source : {same}',
             '\nPuissances (kW) :',eq[['item','DWSIM','Python','absolute_error','relative_error_percent']].to_string(index=False,float_format=lambda v:f'{v:.7f}'),
             '\nPerformances :',perf[['property','DWSIM','Python','absolute_error','relative_error_percent']].to_string(index=False,float_format=lambda v:f'{v:.7f}'),
             f'\nRésidu énergétique maximal Python : {energy_error:.3e} kW',f'Résidu énergétique maximal DWSIM sauvegardé : {br.energy_residual_kW.abs().max():.3e} kW',
             f'Résidu massique maximal Python : {mass_error:.3e} kg/s',
             f'\nEau profonde (mélange NH3/H2O 50/50 molaire) : T sortie Python {py["DEPTH WATER OUT"]["T_C"]:.5f} °C, DWSIM {ref["DEPTH WATER OUT"]["T_C"]:.5f} °C.',
             f'Titre molaire vapeur entrée : Python {py["DEPTH WATER IN"]["vapor_mol"]:.8f}, DWSIM {ref["DEPTH WATER IN"]["vapor_mol"]:.8f}.',
             'Pas de réaction chimique : conversion et rendement chimique non applicables.',
             'Comparaison à un fichier DWSIM sauvegardé, non à une nouvelle exécution DWSIM ni à des mesures expérimentales.']
    if not same: summary.append('Attention : configuration modifiée ; comparaison au cas de référence, non aux mêmes conditions.')
    text='\n'.join(summary)+'\n'; (out/'summary.txt').write_text(text,encoding='utf-8')
    generate(ref,py,eq_ref,eq_py,all_comparisons,figs,br,bp)
    if not quiet:
        print(text)
    return py,eq_py,perf_py

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--method',choices=['PR','LK'],default='PR',help='Méthode calorique ; équilibre toujours PR')
    parser.add_argument('--output',type=Path,help='Dossier de sortie (results et figures)')
    parser.add_argument('--config',type=Path,help='Fichier JSON alternatif')
    args=parser.parse_args(); run(args.method,args.output,args.config)
