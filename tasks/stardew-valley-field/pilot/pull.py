"""Measures how hard it is to pull a parsnip out of the soil: python -m pilot.pull"""
import numpy as np

from env.world import SET, World

w, most = World(100, day_seconds=0), []
for crop in w.lay["ripe"]:
    px, py = w.lay["plots"][crop]
    body, force, high = w.d.body(w.crop[crop]), [], []

    def feel(w):
        both = np.zeros(3)
        for k in range(w.d.ncon):
            c = w.d.contact[k]
            if {int(w.body_of[g]) for g in c.geom} & {w.crop[crop]} and {int(g) for g in c.geom} & w.pads.keys():
                f = np.zeros(6)
                import mujoco
                mujoco.mj_contactForce(w.m, w.d, k, f)
                both += c.frame.reshape(3, 3).T @ f[:3] * (1 if int(w.body_of[c.geom[1]]) == w.crop[crop] else -1)
        force.append(both[2])
        high.append(body.xpos[2] - SET)
    w.on_frame = feel
    held = w.harvest(crop)
    w.on_frame = None
    force, high = np.array(force), np.array(high)
    k = int(force.argmax())
    print(f"crop {crop}: held {held}, pull at most {force[k]:.1f} N at {1000 * high[k]:.0f} mm, in the air {force[-50:].mean():.1f} N, lifted {high[-1]:.2f} m, moved in the hand by", w.in_hand(crop).round(4))
    print("   N at 0, 10, 20, 40, 60, 80, 100 mm:", [round(float(force[high >= h / 1000].tolist()[0]), 1) for h in (1, 10, 20, 40, 60, 80, 100)])
    w.ship(w.lay["ripe"].index(crop))
    print("   events", [e["event"] for e in w.game.events], "bumps", w.bumps, w.own)
