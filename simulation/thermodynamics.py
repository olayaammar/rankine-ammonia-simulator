"""Equilibre PR, saturation ChemSep, calorique PR ou Lee-Kesler.
Toutes les propriétés sont calculées indépendamment des résultats DWSIM.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import brentq, least_squares
from scipy.integrate import quad
from functools import lru_cache
R=8.314462618
PREF=101325.
TREF=298.15
# Lee-Kesler (1975), fluides simple et de référence.
LK=((.1181193,.265728,.154790,.030323,.0236744,.0186984,0.,.042724,.0000155488,.0000623689,.65392,.060167),
    (.2026579,.331511,.027655,.203488,.0313385,.0503618,.016901,.041577,.000048736,.00000740336,1.226,.03754))

@dataclass(frozen=True)
class State:
    T: float
    P: float
    z: float
    beta: float
    x: float
    y: float
    h: float
    s: float
    vapor_mass: float

class Thermo:
    def __init__(self, cfg):
        self.method=cfg.get('python_caloric_method','PR')
        self.c=[cfg['compounds'][i] for i in ('Ammonia','Water')]
        self.M=np.array([c['M'] for c in self.c]); self.Tc=np.array([c['Tc'] for c in self.c]); self.Pc=np.array([c['Pc'] for c in self.c]); self.w=np.array([c['omega'] for c in self.c]); self.Vc=np.array([c['Vc'] for c in self.c]); self.kij=np.array([[0,cfg['kij']],[cfg['kij'],0]])
    @staticmethod
    def comp(z): return np.array([z,1-z])
    def mw(self,z): return float(self.comp(z)@self.M)
    def psat(self,T,i):
        a,b,c,d,e=self.c[i]['psat']; return np.exp(a+b/T+c*np.log(T)+d*T**e)
    def tsat(self,P,i): return brentq(lambda T:self.psat(T,i)-P,195 if i==0 else 260,400 if i==0 else 640,xtol=1e-10)
    def rho_ammonia(self,T):
        a,b,c,d,_=self.c[0]['rho']; return a/b**(1+(1-T/c)**d)*self.M[0]*1000
    def lnphi(self,T,P,z,liquid):
        x=self.comp(z); k=.37464+1.54226*self.w-.26992*self.w**2
        a=.45724*R**2*self.Tc**2/self.Pc*(1+k*(1-np.sqrt(T/self.Tc)))**2
        b=.07780*R*self.Tc/self.Pc; aa=np.sqrt(np.outer(a,a))*(1-self.kij)
        am=x@aa@x; bm=x@b; A=am*P/(R*T)**2; B=bm*P/(R*T)
        roots=np.roots([1,B-1,A-3*B*B-2*B,-A*B+B*B+B**3]); roots=sorted(v.real for v in roots if abs(v.imag)<1e-8 and v.real>B)
        if not roots: raise ValueError('Pas de racine physique PR')
        Z=roots[0] if liquid else roots[-1]; sq=np.sqrt(2)
        return b/bm*(Z-1)-np.log(Z-B)-A/(2*sq*B)*(2*(aa@x)/am-b/bm)*np.log((Z+(1+sq)*B)/(Z+(1-sq)*B))
    def vle_binary(self,T,P,z):
        # A cette pression et pour l'intervalle étudié, coexistence liquide/vapeur.
        def eq(v):
            x,y=v; return np.log(self.comp(x))+self.lnphi(T,P,x,True)-np.log(self.comp(y))-self.lnphi(T,P,y,False)
        sol=least_squares(eq,[.40,.998],bounds=([1e-8,.85],[.85,1-1e-8]),xtol=1e-12,ftol=1e-12,gtol=1e-12)
        x,y=sol.x
        if np.max(np.abs(eq(sol.x)))>1e-7 or y-x<1e-4: raise ValueError(f'Echec équilibre PR à {T:.3f} K')
        if z<=x: return 0.,z,y
        if z>=y: return 1.,x,z
        return (z-x)/(y-x),x,y
    def pseudo(self,z):
        x=self.comp(z); w=float(x@self.w)
        if z>1-1e-12: return self.Tc[0],self.Pc[0],w
        if z<1e-12: return self.Tc[1],self.Pc[1],w
        # Mélange Plöcker, sans paramètre binaire calorique spécifique fourni.
        vc=(self.Vc[:,None]**(1/3)+self.Vc[None,:]**(1/3))**3/8
        weights=np.outer(x,x); vm=np.sum(weights*vc)
        tm=np.sum(weights*vc**.25*np.sqrt(np.outer(self.Tc,self.Tc)))/vm**.25
        pm=(.2905-.085*w)*R*tm/vm
        return tm,pm,w
    def pr_depart(self,T,P,z,liquid):
        """Fonctions résiduelles Peng-Robinson, J/mol et J/(mol K)."""
        x=self.comp(z); k=.37464+1.54226*self.w-.26992*self.w**2
        ac=.45724*R**2*self.Tc**2/self.Pc
        g=1+k*(1-np.sqrt(T/self.Tc)); a=ac*g*g
        da=-ac*g*k/np.sqrt(T*self.Tc)
        aij=np.sqrt(np.outer(a,a))*(1-self.kij)
        am=x@aij@x; dam=x@(aij*.5*(da[:,None]/a[:,None]+da[None,:]/a[None,:]))@x
        bm=x@(.07780*R*self.Tc/self.Pc); A=am*P/(R*T)**2; B=bm*P/(R*T)
        roots=np.roots([1,B-1,A-3*B*B-2*B,-A*B+B*B+B**3])
        roots=sorted(v.real for v in roots if abs(v.imag)<1e-8 and v.real>B)
        if not roots: raise ValueError('Pas de racine PR physique')
        Z=roots[0] if liquid else roots[-1]; sq=np.sqrt(2)
        L=np.log((Z+(1+sq)*B)/(Z+(1-sq)*B))
        return np.array([R*T*(Z-1)+(T*dam-am)/(2*sq*bm)*L,R*np.log(Z-B)+dam/(2*sq*bm)*L])
    def lk_depart(self,T,P,z,liquid):
        tc,pc,w=self.pseudo(z); tr=T/tc; pr=P/pc; vals=[]
        for b1,b2,b3,b4,c1,c2,c3,c4,d1,d2,beta,gamma in LK:
            B=b1-b2/tr-b3/tr**2-b4/tr**3; C=c1-c2/tr+c3/tr**3; D=d1+d2/tr
            def fun(v): return pr*v/tr-1-B/v-C/v**2-D/v**5-c4/tr**3/v**2*(beta+gamma/v**2)*np.exp(-gamma/v**2)
            grid=np.geomspace(.015,max(100,4*tr/pr),500); f=fun(grid); ids=np.where(f[:-1]*f[1:]<0)[0]
            if not len(ids): raise ValueError('Pas de racine Lee-Kesler')
            i=ids[0] if liquid else ids[-1]; v=brentq(fun,grid[i],grid[i+1],xtol=1e-13); Z=pr*v/tr
            E=c4/(2*tr**3*gamma)*(beta+1-(beta+1+gamma/v**2)*np.exp(-gamma/v**2))
            # H/RT = Z-1 - T d(alpha_res)/dT à densité constante.
            h=Z-1-(b2/tr+2*b3/tr**2+3*b4/tr**3)/v-(c2/tr-3*c3/tr**3)/(2*v**2)+d2/(5*tr*v**5)+3*E
            alpha=B/v+C/(2*v**2)+D/(5*v**5)+E
            s=h-(Z-1-np.log(Z)+alpha)
            vals.append(np.array([h*R*T,s*R]))
        return vals[0]+w/.3978*(vals[1]-vals[0])
    @lru_cache(maxsize=4096)
    def ideal_integrals(self,T,i):
        a,b,c,d,e=self.c[i]['cp']
        def cp(t): return (a+np.exp(b/t+c+d*t+e*t*t))/1000
        return quad(cp,TREF,T)[0],quad(lambda t:cp(t)/t,TREF,T)[0]
    def phase_hs(self,T,P,z,liquid):
        comp=self.comp(z); hs=np.array([self.ideal_integrals(T,i) for i in range(2)])
        h,s=comp@hs; s-=R*np.log(P/PREF)+R*np.sum(comp*np.log(np.maximum(comp,1e-300)))
        dh,ds=(self.pr_depart if self.method=='PR' else self.lk_depart)(T,P,z,liquid); return (h+dh)/self.mw(z)/1000,(s+ds)/self.mw(z)/1000
    def from_phases(self,T,P,z,beta,x,y):
        mv=beta*self.mw(y)/self.mw(z); h=s=0.
        if beta<1-1e-12:
            hl,sl=self.phase_hs(T,P,x,True); h+=(1-mv)*hl; s+=(1-mv)*sl
        if beta>1e-12:
            hv,sv=self.phase_hs(T,P,y,False); h+=mv*hv; s+=mv*sv
        return State(T,P,z,beta,x,y,h,s,mv)
    def saturated(self,P,z,beta):
        i=0 if z>.5 else 1; return self.from_phases(self.tsat(P,i),P,z,beta,z,z)
    def tp(self,T,P,z):
        if z<1e-12 or z>1-1e-12:
            i=0 if z>.5 else 1; beta=float(P<self.psat(T,i)); x=y=z
        else: beta,x,y=self.vle_binary(T,P,z)
        return self.from_phases(T,P,z,beta,x,y)
    def pure_flash(self,P,z,target,prop):
        l=self.saturated(P,z,0.); v=self.saturated(P,z,1.); lo=getattr(l,prop); hi=getattr(v,prop)
        if lo<=target<=hi:
            return self.from_phases(l.T,P,z,(target-lo)/(hi-lo),z,z)
        liquid=target<lo
        fn=lambda T:self.from_phases(T,P,z,float(not liquid),z,z)
        bounds=((200. if z>.5 else 273.15),l.T) if liquid else (v.T,min(600,v.T+100))
        T=brentq(lambda t:getattr(fn(t),prop)-target,*bounds,xtol=1e-9)
        return fn(T)
    def ph(self,P,z,h,bracket=None):
        if z<1e-12 or z>1-1e-12: return self.pure_flash(P,z,h,'h')
        if bracket is None: bracket=(270.,295.)
        T=brentq(lambda t:self.tp(t,P,z).h-h,*bracket,xtol=1e-8)
        return self.tp(T,P,z)
    def ps(self,P,z,s): return self.pure_flash(P,z,s,'s')
