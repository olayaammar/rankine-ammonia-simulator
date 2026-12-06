"""Adaptateur de présentation : réutilise le solveur et ses exports sans les modifier."""
import copy
import io
import json
import math
import tempfile
import zipfile
from pathlib import Path
from threading import Lock
import pandas as pd
from main import BASE, run

NOMINAL = json.loads((BASE / 'config/operating_conditions.json').read_text(encoding='utf-8'))
LOCK = Lock()


def make_config(p_low, p_high, mass, eta_t, eta_p, cold_t, hot_t, cold_mass, hot_mass):
    if not 0 < p_low < p_high:
        raise ValueError('La pression haute doit être supérieure à la pression basse, toutes deux positives.')
    if min(mass, cold_mass, hot_mass) <= 0:
        raise ValueError('Les débits doivent être strictement positifs.')
    if not 0 < eta_t <= 1 or not 0 < eta_p <= 1:
        raise ValueError('Les rendements doivent appartenir à ]0, 1].')
    if cold_t >= hot_t:
        raise ValueError('La température de la source chaude doit dépasser celle de la source froide.')
    cfg = copy.deepcopy(NOMINAL)
    cfg.update(P_low_Pa=p_low*101325, P_high_Pa=p_high*101325,
               ammonia_mass_kg_s=mass, turbine_efficiency=eta_t, pump_efficiency=eta_p)
    cfg['cold_feed'].update(T_K=cold_t+273.15, mass_kg_s=cold_mass)
    cfg['hot_feed'].update(T_K=hot_t+273.15, mass_kg_s=hot_mass)
    # Neutraliser les seuls écarts d’arrondi induits par la conversion des unités UI.
    for dest, ref in [(cfg, NOMINAL), (cfg['cold_feed'], NOMINAL['cold_feed']), (cfg['hot_feed'], NOMINAL['hot_feed'])]:
        for key, value in ref.items():
            if isinstance(value, (int, float)) and math.isclose(dest[key], value, rel_tol=1e-12, abs_tol=1e-12):
                dest[key] = value
    return cfg


def execute(cfg, method='PR'):
    # Répertoire isolé par calcul ; les résultats de référence sur disque restent intacts.
    cfg = copy.deepcopy(cfg)
    cfg['python_caloric_method'] = method
    expected = dict(NOMINAL, python_caloric_method=method)
    same = cfg == expected
    with tempfile.TemporaryDirectory(prefix='rankine_web_') as tmp:
        folder = Path(tmp)
        config = folder/'operating_conditions.json'
        config.write_text(json.dumps(cfg, indent=2), encoding='utf-8')
        # Matplotlib n'est pas conçu pour des appels concurrents.
        with LOCK:
            _, _, perf = run(method=method, output=folder, config_path=config, quiet=True)
        tables = {p.stem: pd.read_csv(p) for p in (folder/'results').glob('*.csv')}
        figures = {p.stem: p.read_bytes() for p in (folder/'figures').glob('*.png')}
        pinch = tables['exchangers_python'][['terminal_delta_T1_K','terminal_delta_T2_K']]
        if (pinch <= 0).any().any():
            raise ValueError('Échange thermique non réalisable : écart terminal de température non positif.')
        bundle = io.BytesIO()
        with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED) as z:
            z.write(config, 'operating_conditions.json')
            for sub in ['results','figures']:
                for p in sorted((folder/sub).iterdir()):
                    z.write(p, p.relative_to(folder))
        return dict(tables=tables, figures=figures, perf=perf, same=same, method=method,
                    archive=bundle.getvalue())
