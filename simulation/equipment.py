"""Opérations unitaires adiabatiques ou échangeurs sans perte de chaleur."""

def turbine(th, inlet, p_out, mass, eta):
    if not 0 < eta <= 1 or not 0 < p_out < inlet.P: raise ValueError('Spécifications turbine invalides')
    iso=th.ps(p_out,inlet.z,inlet.s)
    h_out=inlet.h-eta*(inlet.h-iso.h)
    out=th.ph(p_out,inlet.z,h_out)
    return out,mass*(inlet.h-out.h),iso


def pump(th, inlet, p_out, mass, eta):
    if not 0 < eta <= 1 or p_out <= inlet.P or inlet.beta>1e-8: raise ValueError('Spécifications pompe invalides')
    rho=th.rho_ammonia(inlet.T)
    dh=(p_out-inlet.P)/(rho*eta*1000)
    out=th.ph(p_out,inlet.z,inlet.h+dh)
    return out,mass*(out.h-inlet.h),rho


def condenser(th,inlet,cold,mass,mass_cold,beta):
    out=th.saturated(inlet.P,inlet.z,beta)
    Q=mass*(inlet.h-out.h)
    cold_out=th.ph(cold.P,cold.z,cold.h+Q/mass_cold,bracket=(cold.T,min(inlet.T,295.)))
    if Q<0 or cold_out.T>inlet.T+1e-6: raise ValueError('Condenseur: échange non réalisable')
    return out,cold_out,Q


def evaporator(th,inlet,hot,mass,mass_hot,beta):
    out=th.saturated(inlet.P,inlet.z,beta)
    Q=mass*(out.h-inlet.h)
    hot_out=th.ph(hot.P,hot.z,hot.h-Q/mass_hot)
    if Q<0 or hot.T<out.T or hot_out.T<inlet.T-1e-6: raise ValueError('Evaporateur: échange non réalisable')
    return out,hot_out,Q
