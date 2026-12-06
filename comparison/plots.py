"""Figures statiques, utilisables sans écran ni interface graphique."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from simulation.cycle import ORDER

plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':135})
COLORS=['#285b91','#d98033']
LABELS=['1','2','3','4','1A','Eau profonde\nentrée','Eau profonde\nsortie','Eau surface\nentrée','Eau surface\nsortie']


def save(fig,path):
    fig.tight_layout(); fig.savefig(path,dpi=170,bbox_inches='tight',facecolor='white'); plt.close(fig)


def bars(ref,py,prop,ylabel,title,path):
    fig,ax=plt.subplots(figsize=(11,4.7)); x=np.arange(len(ORDER)); w=.36
    for i,(d,label) in enumerate([(ref,'DWSIM'),(py,'Python')]):
        ax.bar(x+(i-.5)*w,[d[k][prop] for k in ORDER],w,label=label,color=COLORS[i])
    ax.set_xticks(x,LABELS,rotation=20,ha='right'); ax.set_ylabel(ylabel); ax.set_title(title); ax.grid(axis='y',alpha=.2); ax.legend(); save(fig,path)


def flowsheet(folder):
    fig,ax=plt.subplots(figsize=(11,6)); ax.set_xlim(0,11); ax.set_ylim(0,7); ax.axis('off')
    def box(x,y,text,color): ax.text(x,y,text,ha='center',va='center',fontsize=12,weight='bold',bbox=dict(boxstyle='round,pad=.55',fc=color,ec='#31536d'))
    def arr(a,b,txt='',offset=(0,0)):
        ax.annotate('',b,a,arrowprops=dict(arrowstyle='->',lw=1.7,color='#31536d'))
        if txt: ax.text((a[0]+b[0])/2+offset[0],(a[1]+b[1])/2+offset[1],txt,ha='center',va='center',fontsize=10,color='#243e53')
    box(3,5.4,'X-1\nTurbine','#dceafa'); box(8,5.4,'HX-3\nCondenseur','#d9efeb'); box(8,2,'PUMP-1\nPompe','#dceafa'); box(3,2,'HX-2\nÉvaporateur','#ffead6'); box(1,3.7,'R-1','#e7e5f6')
    arr((3.95,5.4),(6.9,5.4),'2',(0,.25)); arr((8,4.8),(8,2.6),'3',(.25,0)); arr((6.95,2),(4.05,2),'4',(0,.25)); arr((2.15,2),(1,2)); arr((1,2),(1,3.3),'1A',(-.28,0)); arr((1,4.1),(1,5.4)); arr((1,5.4),(2.1,5.4),'1',(0,.25))
    arr((8,6.8),(8,5.95),'Eau profonde IN',(1.0,0)); arr((9.15,5.4),(10.9,5.4),'OUT',(0,.23)); arr((3,.35),(3,1.42),'Eau surface IN',(1.05,0)); arr((4.1,1.72),(5.8,1.03),'OUT',(0,-.22)); arr((3,6),(3,6.75),'E1',(.28,0)); arr((10.7,2),(9.05,2),'E4',(0,.25))
    ax.set_title('Cycle fermé NH₃ — reproduction de la topologie DWSIM',pad=15,fontsize=15); save(fig,folder/'flowsheet.png')


def generate(ref,py,p_ref,p_py,comparison,folder,br,bp):
    folder.mkdir(exist_ok=True)
    flowsheet(folder)
    for prop,y,title,name in [('T_C','Température (°C)','Températures des courants','temperatures'),('P_atm','Pression (atm)','Pressions des courants','pressions'),('vapor_mol','Fraction molaire','Fraction vapeur','fraction_vapeur'),('mass_kg_s','Débit (kg/s)','Débits massiques','debits_massiques'),('mol_s','Débit (mol/s)','Débits molaires','debits_molaires'),('z_NH3','Fraction molaire NH₃','Compositions globales','compositions'),('h_kJ_kg','h (kJ/kg)','Enthalpies spécifiques','enthalpies')]:
        bars(ref,py,prop,y,title,folder/f'{name}.png')
    keys=['X-1','PUMP-1','HX-3','HX-2']; fig,axs=plt.subplots(1,2,figsize=(10,4.5))
    for ax,group,title in zip(axs,[keys[:2],keys[2:]],['Puissances mécaniques','Puissances thermiques']):
        x=np.arange(len(group)); w=.36
        ax.bar(x-w/2,[p_ref[k] for k in group],w,color=COLORS[0],label='DWSIM'); ax.bar(x+w/2,[p_py[k] for k in group],w,color=COLORS[1],label='Python'); ax.set_xticks(x,group); ax.set_title(title); ax.set_ylabel('kW'); ax.grid(axis='y',alpha=.2); ax.legend()
    save(fig,folder/'puissances.png')
    fig,ax=plt.subplots(figsize=(8,4)); errs=[100*abs(p_py[k]-p_ref[k])/abs(p_ref[k]) for k in keys]; bars_=ax.bar(keys,errs,color='#285b91'); ax.bar_label(bars_,fmt='%.5f %%',padding=3); ax.set_ylim(0,max(errs)*1.35); ax.set_ylabel('Écart relatif (%)'); ax.set_title('Écarts relatifs sur les équipements'); ax.grid(axis='y',alpha=.2); save(fig,folder/'ecarts_puissances.png')
    for xprop,yprop,xlab,ylab,name in [('s_kJ_kgK','T_C','Entropie (kJ/kg/K)','Température (°C)','diagramme_ts'),('h_kJ_kg','P_atm','Enthalpie (kJ/kg)','Pression (atm)','diagramme_ph')]:
        fig,ax=plt.subplots(figsize=(7,4.8)); seq=['1','2','3','4','1A']
        for i,(d,label) in enumerate([(ref,'DWSIM'),(py,'Python')]):
            ax.plot([d[k][xprop] for k in seq],[d[k][yprop] for k in seq],marker='o' if i==0 else 'x',ls='-' if i==0 else '--',color=COLORS[i],label=label)
        for k in ['1','2','3','4']: ax.annotate(k,(py[k][xprop],py[k][yprop]),xytext=(5,6),textcoords='offset points')
        ax.set_xlabel(xlab); ax.set_ylabel(ylab); ax.set_title('États du cycle (segments indicatifs)'); ax.grid(alpha=.2); ax.legend(); save(fig,folder/f'{name}.png')

    fig,ax=plt.subplots(figsize=(8.5,4.5)); x=np.arange(len(br)); w=.36
    ax.bar(x-w/2,br.energy_residual_kW,w,label='DWSIM (sauvegardé)',color=COLORS[0]); ax.bar(x+w/2,bp.energy_residual_kW,w,label='Python',color=COLORS[1]); ax.axhline(0,color='black',lw=.7); ax.set_xticks(x,br.equipment,rotation=25,ha='right'); ax.set_ylabel('Résidu énergétique (kW)'); ax.set_title('Fermeture des bilans énergétiques'); ax.legend(); ax.grid(axis='y',alpha=.2); save(fig,folder/'bilans_energie.png')
    fig,ax=plt.subplots(figsize=(8,4.6)); keys=['DEPTH WATER IN','DEPTH WATER OUT']; labels=['Entrée','Sortie']; x=np.arange(2); w=.17
    for i,(d,lab) in enumerate([(ref,'DWSIM'),(py,'Python')]):
        for j,(prop,phase) in enumerate([('liquid_NH3','liquide'),('vapor_NH3','vapeur')]):
            ax.bar(x+(i*2+j-1.5)*w,[d[k][prop] for k in keys],w,label=f'{lab} — {phase}',color=COLORS[i],alpha=1 if j==0 else .55,hatch=None if j==0 else '//')
    ax.set_xticks(x,labels); ax.set_ylabel('Fraction molaire NH₃'); ax.set_ylim(0,1.15); ax.set_title('Composition des phases du fluide profond'); ax.legend(ncol=2); ax.grid(axis='y',alpha=.2); save(fig,folder/'compositions_phases.png')
