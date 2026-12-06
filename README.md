# Cycle de Rankine à l’ammoniac — simulation Python / DWSIM

Simulation indépendante, en régime permanent, du flowsheet fourni par Bellisima D. Chatumba et Emmanuel Mtatiro (FOSSEE). Le cycle exploite un fluide chaud de surface et un fluide froid dit « Depth Water ».

**Attention :** le fichier natif DWSIM contient un fluide froid composé de 50 % molaires de NH₃ et 50 % de H₂O. Ce n’est pas de l’eau de mer pure. Le modèle Python conserve exactement cette composition pour reproduire le cas étudié, sans prétendre valider une centrale océanique réelle.

## Démarrage (Windows / Visual Studio Code)

1. Extraire le ZIP, ouvrir le dossier `rankine_ammonia_simulator` dans VS Code.
2. Ouvrir le terminal intégré à la racine (Python 3.10+ ; testé avec Python 3.13.5).
3. Exécuter :

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Cette méthode ne nécessite pas d'activer PowerShell. Avec un environnement Python déjà configuré : `python -m pip install -r requirements.txt` puis `python -m streamlit run app.py`.

Sous Linux/macOS, remplacer `.\.venv\Scripts\python.exe` par `.venv/bin/python`.

L’interface web locale s’ouvre dans le navigateur (adresse habituelle `http://localhost:8501`). Les résultats, tableaux, bilans et graphiques sont visibles dans six onglets. Le bouton de simulation recalcule le modèle Python ; le ZIP de résultats et les CSV/PNG sont téléchargeables depuis l’interface. Le serveur local affiche uniquement ses messages techniques dans le terminal. DWSIM n’est pas nécessaire : ses résultats sauvegardés servent de référence. Le mode terminal historique `python main.py` reste facultatif.

## Vérification automatique

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Le solveur et les exports du tableau de bord ont été testés. Le lancement réel de Streamlit dans un navigateur reste à vérifier sur un environnement où Streamlit est installé.

## Étude de sensibilité calorique

```powershell
.\.venv\Scripts\python.exe main.py --method LK
```

Le mode principal PR utilise les fonctions résiduelles de Peng-Robinson (cohérent avec le réglage EOS sauvegardé et l'accord numérique observé). Le mode LK utilise une implémentation indépendante Lee-Kesler/Plöcker à titre de comparaison, sans écraser les résultats PR. Il ne prétend pas reproduire toutes les particularités internes de DWSIM 8.6.6.0. Les deux méthodes utilisent PR pour l'équilibre binaire et la corrélation ChemSep pour la saturation pure.

## Structure

| Fichier / dossier | Rôle |
|---|---|
| `app.py`, `dashboard.py` | Interface Streamlit et adaptation des résultats du solveur |
| `.streamlit/config.toml` | Thème clair de l’interface |
| `main.py` | Orchestration, exécution et export des résultats |
| `config/operating_conditions.json` | Spécifications d'entrée et constantes extraites du modèle natif |
| `data/` | Fichier DWSIM d'origine, abstract et provenance |
| `simulation/source.py` | Extraction XML des données et résultats DWSIM |
| `simulation/thermodynamics.py` | Pression de saturation, équilibre PR, enthalpie, entropie, flash PH/PS et option LK |
| `simulation/equipment.py` | Turbine, pompe, condenseur et évaporateur |
| `simulation/cycle.py` | Cycle fermé, flux et performances |
| `comparison/` | Écarts, bilans et figures statiques |
| `tests/` | Treize tests automatiques (solveur et données du tableau de bord) |
| `results/` | Tableaux complets et journal de tests, cas PR |
| `figures/` | Schéma, graphiques comparatifs, diagrammes thermodynamiques |
| `alternative_LK/` | Résultats alternatifs et figures LK |
| `docs/` | Méthodologie, interprétation et limites |

## Résultats principaux — cas de référence

| Grandeur | DWSIM (sauvegardé) | Python PR |
|---|---:|---:|
| Puissance turbine (kW) | 32,21004 | 32,21174 |
| Puissance pompe (kW) | 0,51675 | 0,51675 |
| Chaleur condenseur (kW) | 1243,83278 | 1243,90076 |
| Chaleur évaporateur (kW) | 1275,52596 | 1275,59575 |
| Puissance nette mécanique (kW) | 31,69328 | 31,69499 |
| Rendement thermique (%) | 2,48472 | 2,48472 |
| Température de sortie du fluide profond (°C) | 7,04328 | 6,80316 |

Le rendement est celui du cycle NH₃, sans auxiliaires externes. Il n'y a pas de réaction chimique ; les conversions chimiques ne sont pas applicables. Les titres vapeur et quantités condensées/vaporisées sont calculés.

## Modifier les entrées

Les paramètres peuvent être modifiés dans la barre latérale Streamlit, ou dans le JSON pour le mode terminal. Pour revenir au cas fourni, exécuter `python -m simulation.source`. Une configuration alternative peut être utilisée via `python main.py --config mon_cas.json --output mon_cas`. Le programme indique si le cas a été modifié ; la comparaison reste alors une comparaison avec le cas de référence, pas avec un nouveau calcul DWSIM. Les solveurs sont conçus pour les fluides et le domaine de fonctionnement de ce cycle, pas pour un simulateur universel.

Voir [la méthodologie](docs/methodologie.md) et [la comparaison scientifique](docs/comparaison_scientifique.md) pour les équations, les hypothèses et les écarts.
