"""What the robot needs for one pot, next to what the real one can do: python -m pilot.measure"""

import re

import mujoco
import numpy as np

from env import arm
from env.world import World


def main():
    n = len(arm.JOINTS)
    grip, torque, speed = [], np.zeros(n), np.zeros(n)
    w = World(3)
    act, dof = [w.m.actuator(n).id for n in arm.MOTORS], [w.m.joint(n).dofadr[0] for n in arm.JOINTS]
    left = {g for g in range(w.m.ngeom) if re.fullmatch(arm.PADS, w.m.geom(g).name) and "left" in w.m.geom(g).name}

    def watch(w):
        torque[:] = np.maximum(torque, abs(w.d.actuator_force[act]))
        speed[:] = np.maximum(speed, abs(w.d.qvel[dof]))
        f, total = np.zeros(6), 0
        for k in range(w.d.ncon):
            a, b = w.d.contact.geom[k]
            if {a, b} & left and w.pot[0] in (w.body_of[a], w.body_of[b]):
                mujoco.mj_contactForce(w.m, w.d, k, f)
                total += f[0]
        if total and w.d.xpos[w.pot[0]][2] > .85:
            grip.append(total)

    w.on_frame = watch
    times = [w.game.seconds]
    for skill in (lambda: w.lift(w.lay["rack"][0]), lambda: w.set_down(w.lay["stoves"][0]), lambda: w.press(w.lay["stoves"][0])):
        skill()
        times.append(w.game.seconds)
    w.wait(2)
    w.serve(0)
    need = w.m.body_mass[w.pot[0]] * 9.81
    print(f"pot {need / 9.81:.2f} kg, {need:.1f} N. Grip {np.median(grip):.0f} N a side")
    print("with the drives to them: take {:.1f} s, put {:.1f} s, press {:.1f} s".format(*np.diff(times)))
    print("largest joint torque Nm", torque.round(1), "limits", w.m.actuator_forcerange[act, 1].round(0))
    print("robot kg", round(float(w.m.body_subtreemass[w.m.body("base").id]), 1), " friction of the pads", sorted({float(w.m.geom_friction[g, 0]) for g in left}))
    print("fastest joint rad/s", speed.round(2), " unwanted touches", w.bumps)


if __name__ == "__main__":
    main()
