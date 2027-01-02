"""A deterministic, disclosed physical projection of two pinned xArm6 URDF inertias.

No changes to native geometry, mass, center of mass, joint positions or limits.
Bullet otherwise sets two links' inertia to zero. This is a simulation-parameter
repair, not a claim of calibrated masses/inertia on an actual robot.
"""
import numpy as np

def project_inertias(urdf_root):
    receipts=[]
    for link in urdf_root.findall("link"):
        a=link.find('inertial/inertia')
        if a is None:continue
        v=lambda k:float(a.get(k))
        A=np.array([[v('ixx'),v('ixy'),v('ixz')],[v('ixy'),v('iyy'),v('iyz')],[v('ixz'),v('iyz'),v('izz')]])
        w,U=np.linalg.eigh(A)
        gap=w[2]-w[0]-w[1]
        if gap<=0:continue
        old=w.copy()
        # Orthogonal closest symmetric tensor projection in Frobenius norm,
        # with a 1e-7 kg*m^2 interior margin for numerical physical validity.
        w+=((gap+1e-7)/3)*np.array((1.,1.,-1.))
        assert w[0]>0 and w[2]<w[0]+w[1]
        B=(U*w)@U.T
        for k,i,j in (("ixx",0,0),("ixy",0,1),("ixz",0,2),("iyy",1,1),("iyz",1,2),("izz",2,2)):
            a.set(k,f"{B[i,j]:.15g}")
        receipts.append(dict(link=link.get('name'),original_principal_kg_m2=old.tolist(),projected_principal_kg_m2=w.tolist(),original_triangle_gap_kg_m2=float(gap),projected_triangle_margin_kg_m2=float(w[0]+w[1]-w[2]),frobenius_change_kg_m2=float(np.linalg.norm(A-B))))
    return receipts
