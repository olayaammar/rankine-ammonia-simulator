"""Tableau de bord Streamlit du cycle de Rankine à l'ammoniac."""
import json
from pathlib import Path
import streamlit as st
from dashboard import NOMINAL, make_config, execute

st.set_page_config(page_title='Cycle de Rankine • NH₃', page_icon='⚙️', layout='wide')
st.markdown('''<style>
[data-testid="stMetric"] {background:white;border:1px solid #d8e4ec;border-radius:14px;padding:16px;box-shadow:0 3px 12px #17334a08;}
[data-testid="stMetricValue"] {font-size:1.85rem;color:#17334a;}
.block-container {padding-top:2rem;max-width:1500px;}
</style>''', unsafe_allow_html=True)

@st.cache_data(show_spinner=False, max_entries=8)
def calculate(config_json, method):
    return execute(json.loads(config_json), method)


def default_inputs():
    c=NOMINAL
    return {'p_low':c['P_low_Pa']/101325, 'p_high':c['P_high_Pa']/101325,
            'mass':c['ammonia_mass_kg_s'], 'eta_t':100*c['turbine_efficiency'],
            'eta_p':100*c['pump_efficiency'], 'cold_t':c['cold_feed']['T_K']-273.15,
            'hot_t':c['hot_feed']['T_K']-273.15,'cold_mass':c['cold_feed']['mass_kg_s'],
            'hot_mass':c['hot_feed']['mass_kg_s'],'method':'PR'}


def reset():
    for key,val in default_inputs().items():
        st.session_state[key]=val
    st.session_state['active']=None
    st.session_state['error']=None

for key,val in default_inputs().items():
    if key not in st.session_state:
        st.session_state[key]=val

with st.sidebar:
    st.header('Conditions opératoires')
    st.caption('Cas DWSIM original chargé par défaut.')
    st.button('Réinitialiser le cas de référence', on_click=reset, use_container_width=True)
    with st.form('conditions'):
        st.markdown('**Circuit NH₃**')
        st.number_input('Pression basse (atm)',min_value=0.1,max_value=20.0,step=0.1,format='%.5f',key='p_low')
        st.number_input('Pression haute (atm)',min_value=0.1,max_value=30.0,step=0.1,format='%.5f',key='p_high')
        st.number_input('Débit NH₃ (kg/s)',min_value=0.001,step=0.1,format='%.6f',key='mass')
        st.number_input('Rendement turbine (%)',min_value=1.0,max_value=100.0,step=1.0,key='eta_t')
        st.number_input('Rendement pompe (%)',min_value=1.0,max_value=100.0,step=1.0,key='eta_p')
        st.markdown('**Sources thermiques**')
        st.number_input('Température fluide profond (°C)',min_value=0.0,max_value=40.0,step=0.5,key='cold_t')
        st.number_input('Température eau de surface (°C)',min_value=0.0,max_value=60.0,step=0.5,key='hot_t')
        st.number_input('Débit fluide profond (kg/s)',min_value=0.001,step=1.0,format='%.10f',key='cold_mass')
        st.number_input('Débit eau de surface (kg/s)',min_value=0.001,step=1.0,format='%.10f',key='hot_mass')
        st.selectbox('Méthode calorique Python',['PR','LK'],key='method',format_func=lambda m: 'Peng-Robinson (PR)' if m=='PR' else 'Lee-Kesler (sensibilité)')
        submitted=st.form_submit_button('Lancer la simulation',type='primary',use_container_width=True)
    st.caption('Équilibre binaire : Peng-Robinson. Composition du fluide profond fixée à 50 % molaires NH₃ et 50 % H₂O, comme dans DWSIM.')

st.title('Cycle de Rankine à l’ammoniac')
st.caption('Simulation indépendante en Python · Comparaison quantitative avec DWSIM · Échanges thermiques surface / profondeur')
if submitted or ('active' not in st.session_state) or (st.session_state.get('active') is None and not st.session_state.get('error')):
    try:
        cfg=make_config(st.session_state.p_low,st.session_state.p_high,st.session_state.mass,
                        st.session_state.eta_t/100,st.session_state.eta_p/100,st.session_state.cold_t,
                        st.session_state.hot_t,st.session_state.cold_mass,st.session_state.hot_mass)
        with st.spinner('Calcul thermodynamique et génération des graphiques…'):
            st.session_state['active']=calculate(json.dumps(cfg,sort_keys=True),st.session_state.method)
        st.session_state['error']=None
    except Exception as e:
        st.session_state['active']=None
        st.session_state['error']=str(e)
if st.session_state.get('error'):
    st.error('Simulation impossible : '+st.session_state['error'])
    st.info('Vérifiez les conditions opératoires ou réinitialisez le cas de référence.')
    st.stop()

r=st.session_state['active']; t=r['tables']; f=r['figures']; perf=r['perf']
if r['same']:
    st.success('Conditions opératoires identiques au cas DWSIM sauvegardé.')
else:
    st.warning('Conditions Python modifiées : les résultats DWSIM restent ceux du cas de référence. Les écarts incluent les changements de conditions et ne mesurent pas uniquement la différence de modèle.')
st.caption('Méthode calorique active : '+r['method']+' · DWSIM : fichier sauvegardé, pas une nouvelle exécution.')

LABELS={'X-1':'Turbine X-1','PUMP-1':'Pompe PUMP-1','HX-3':'Condenseur HX-3','HX-2':'Évaporateur HX-2'}
COLS={'stream':'Courant','item':'Élément','property':'Grandeur','equipment':'Équipement', 'T_C':'T (°C)', 'T_K':'T (K)', 'P_atm':'P (atm)', 'P_Pa':'P (Pa)', 'mass_kg_s':'Débit (kg/s)', 'mol_s':'Débit (mol/s)', 'h_kJ_kg':'h (kJ/kg)', 's_kJ_kgK':'s (kJ/kg/K)', 'vapor_mol':'Fraction vapeur molaire', 'vapor_mass':'Fraction vapeur massique', 'z_NH3':'Fraction NH₃', 'z_H2O':'Fraction H₂O', 'absolute_error':'Écart absolu', 'relative_error_percent':'Écart relatif (%)', 'delta':'Python − DWSIM','note':'Note','power_kW':'Puissance (kW)','mass_residual_kg_s':'Résidu masse (kg/s)','energy_residual_kW':'Résidu énergie (kW)'}

def table(name, columns=None, df=None):
    d=t[name] if df is None else df
    if columns is not None: d=d[columns]
    st.dataframe(d.rename(columns=COLS),hide_index=True,use_container_width=True)
    st.download_button('Télécharger CSV',d.to_csv(index=False).encode('utf-8-sig'),file_name=name+'.csv',mime='text/csv',key='csv_'+name)


def figure(name):
    st.image(f[name],use_container_width=True)
    st.download_button('Télécharger PNG',f[name],file_name=name+'.png',mime='image/png',key='png_'+name)

p=t['equipment_python'].set_index('equipment')['power_kW']
a,b,c,d=st.columns(4)
a.metric('Puissance nette',f"{perf['net_power_kW']:.3f} kW")
b.metric('Rendement thermique',f"{perf['thermal_efficiency_percent']:.4f} %")
c.metric('Puissance turbine',f"{p['X-1']:.3f} kW")
d.metric('Puissance pompe',f"{p['PUMP-1']:.4f} kW")

pages=st.tabs(['Vue générale','Courants','Comparaison DWSIM / Python','Bilans','Graphiques','Documentation'])
with pages[0]:
    st.subheader('Flowsheet du cycle')
    figure('flowsheet')
    x,y=st.columns(2)
    x.metric('Chaleur au condenseur',f"{p['HX-3']:.3f} kW")
    y.metric('Chaleur à l’évaporateur',f"{p['HX-2']:.3f} kW")
    st.info('Le fluide de travail NH₃ circule en boucle fermée. Il n’y a pas de réaction chimique. Le rendement affiché est celui du cycle, sans auxiliaires externes.')
    st.download_button('Télécharger tous les résultats (ZIP)',r['archive'],file_name='resultats_rankine_'+r['method']+'.zip',mime='application/zip',type='primary')
with pages[1]:
    st.subheader('États thermodynamiques et compositions')
    source=st.radio('Source',['Python','DWSIM'],horizontal=True)
    detail=st.checkbox('Afficher toutes les propriétés (phases, enthalpies, entropies…)')
    table(source.lower()+'_streams', None if detail else ['stream','T_C','P_atm','mass_kg_s','mol_s','vapor_mol','z_NH3','z_H2O','h_kJ_kg','s_kJ_kgK'])
with pages[2]:
    st.subheader('Puissances des équipements')
    eq=t['comparison_equipment'].copy(); eq['item']=eq['item'].map(LABELS)
    table('comparison_equipment', ['item','DWSIM','Python','absolute_error','relative_error_percent'],eq)
    figure('puissances'); figure('ecarts_puissances')
    st.subheader('Indicateurs de performance'); table('comparison_performance')
    st.subheader('Comparaison détaillée des courants')
    comp=t['comparison_streams']; prop=st.selectbox('Propriété à comparer', ['Toutes']+list(comp['property'].unique()),format_func=lambda x:COLS.get(x,x))
    subset=comp if prop=='Toutes' else comp[comp['property']==prop]
    table('comparison_streams',df=subset)
    st.caption('Écart relatif en % : |Python − DWSIM| / |DWSIM| × 100. Températures relatives en Kelvin ; référence nulle ou phase absente : non défini.')
with pages[3]:
    st.subheader('Bilans de matière et d’énergie')
    bp=t['balances_python']; mass=bp['mass_residual_kg_s'].abs().max(); energy=bp['energy_residual_kW'].abs().max()
    if mass<=1e-10 and energy<=1e-5:
        st.success(f'Bilans Python fermés : résidu massique maximal {mass:.3e} kg/s ; résidu énergétique maximal {energy:.3e} kW.')
    else: st.error('Tolérance de fermeture des bilans dépassée.')
    st.markdown('**Python**'); table('balances_python')
    st.markdown('**DWSIM sauvegardé**'); table('balances_dwsim')
    st.markdown('**Échangeurs : chaleur et écarts terminaux de température**'); table('exchangers_python'); table('exchangers_dwsim')
    figure('bilans_energie')
with pages[4]:
    st.subheader('Graphiques comparatifs et diagrammes thermodynamiques')
    options={'temperatures':'Températures','pressions':'Pressions','debits_massiques':'Débits massiques','debits_molaires':'Débits molaires','fraction_vapeur':'Fractions vapeur','compositions':'Compositions globales','compositions_phases':'Compositions des phases','enthalpies':'Enthalpies','diagramme_ts':'Diagramme T–s','diagramme_ph':'Diagramme P–h'}
    selected=st.selectbox('Graphique',list(options),format_func=options.get)
    figure(selected)
with pages[5]:
    st.warning('Le fluide profond du fichier DWSIM est un mélange NH₃/H₂O à 50/50 molaires, et non de l’eau océanique pure. Cette composition est conservée pour la comparaison.')
    docs=Path(__file__).resolve().parent/'docs'
    st.caption('Documents scientifiques du cas nominal ; les scénarios modifiés nécessitent une interprétation spécifique.')
    for name,title in [('methodologie.md','Modèle mathématique et méthodologie'),('comparaison_scientifique.md','Analyse scientifique et limites')]:
        with st.expander(title):
            st.markdown((docs/name).read_text(encoding='utf-8'))
