"""Summarize the compiled inertial, joint and drive parameters by role."""
import csv
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np

from verify_shapes import load


def digest(*arrays):
    h = sha256()
    for array in arrays:
        a = np.ascontiguousarray(array)
        h.update(a.dtype.str.encode())
        h.update(str(a.shape).encode())
        h.update(a)
    return h.hexdigest()


def scope(name):
    return name[0] if name.startswith(("A_", "B_", "C_")) else "scene"


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("team scope bodies mass_kg mass_digest inertia_digest joint_digest actuator_digest".split())
    for task in sys.argv[1:]:
        team, m, _ = load(Path(task))
        for role in ("A", "B", "C", "scene"):
            sel = [i for i in range(m.nbody) if scope(m.body(i).name) == role]
            jt = np.isin(m.jnt_bodyid, sel)
            dof = np.isin(m.dof_bodyid, sel)
            act = np.array([scope(m.actuator(i).name) == role for i in range(m.nu)])
            writer.writerow([
                team, role, len(sel), f"{m.body_mass[sel].sum():.8f}", digest(m.body_mass[sel]),
                digest(m.body_ipos[sel], m.body_iquat[sel], m.body_inertia[sel]),
                digest(m.jnt_type[jt], m.jnt_range[jt], m.jnt_stiffness[jt],
                       m.dof_frictionloss[dof], m.dof_damping[dof], m.dof_armature[dof]),
                digest(m.actuator_ctrlrange[act], m.actuator_forcerange[act],
                       m.actuator_gainprm[act], m.actuator_biasprm[act]),
            ])


if __name__ == "__main__":
    main()
