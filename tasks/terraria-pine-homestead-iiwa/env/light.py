"""In-simulator lighting and flame visuals. No edits to simulation state."""
import numpy as np
def lights(m,d,lit):
    m.light('fire').active[0]=int(lit)
    f=.5+.5*np.sin(11*d.time+.42*np.sin(23*d.time))
    m.light('fire').diffuse[:]=[1.14+.12*f,.58+.12*f,.18]
    m.mat('lantern').rgba[:3]=[1,.67+.13*f,.16]
    m.mat('lantern').emission[0]=.73
    for j in range(5):
        g=m.geom('flame'+str(j))
        g.group[0]=2 if lit else 4
        g.pos[0]=(.0,.001,.0,.003,.007)[j]+.0017*np.sin(13*d.time+j)
        g.size[2]=(.013,.012,.009,.009,.009)[j]*(.9+.18*np.sin(17*d.time+j))
