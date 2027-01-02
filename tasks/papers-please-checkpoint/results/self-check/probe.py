"""Pushes, drops, and bends things of the booth, for item 4. Run it from the task folder: python results/self-check/probe.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mujoco
import numpy as np
from env.trial import Task

def fresh():
    t = Task(0); t.skills.wait(0.5); return t, t.sim.model, t.sim.data

def push(t, body, force, seconds, point=None):
    m, d = t.sim.model, t.sim.data; b = m.body(body).id
    for _ in range(int(seconds / 0.01)):
        d.xfrc_applied[b, :3] = force; t.skills.tick()
    d.xfrc_applied[b] = 0
    return d.xpos[b].copy()

t, m, d = fresh()
for f in (1.0, 2.0, 4.0):
    push(t, "stamp_bar", (-f, 0, 0), 1.5); print(f"stamp bar, pulled at with {f} N for 1.5 s: out {1000 * t.sim.bar_out():.0f} mm")
push(t, "stamp_bar", (5, 0, 0), 2); print(f"stamp bar, pushed back with 5 N: out {1000 * t.sim.bar_out():.0f} mm")
t, m, d = fresh(); a = d.body("person0").xpos.copy(); b = push(t, "person0", (0, -200, 0), 1.0); t.skills.wait(3); c = d.body("person0").xpos
print(f"entrant 0, pushed with 200 N for 1 s: moved {np.linalg.norm(b - a):.2f} m, stands {np.linalg.norm(c - a):.2f} m from the place again after 3 s")
t, m, d = fresh(); a = d.body("rulebook").xpos.copy(); push(t, "rulebook", (0, 0, 12), 0.25); top = d.body("rulebook").xpos[2]; t.skills.wait(2); c = d.body("rulebook").xpos.copy()
print(f"rulebook, lifted with 12 N for 0.25 s: {1000 * (top - a[2]):.0f} mm high, then falls and lies {1000 * abs(c[2] - a[2]):.2f} mm from its first height")
b = push(t, "rulebook", (-14, 0, 0), 0.5); print(f"rulebook, pushed with 14 N for 0.5 s: {1000 * abs(b[0] - c[0]):.0f} mm")
t, m, d = fresh(); z = lambda k: d.body(f"passport0_strip{k}").xpos[2]
push(t, "passport0_strip4", (0, 0, 0.35), 0.4); print(f"passport in the tray, its end lifted with 0.35 N: bends {np.degrees(max(abs(d.qpos[q]) for q in t.sim.bends['passport0'])):.0f} degrees at a hinge"); t.skills.wait(1.5)
print(f"and flat again after 1.5 s: {np.degrees(max(abs(d.qpos[q]) for q in t.sim.bends['passport0'])):.1f} degrees")
g = np.array([-1], np.int32); hit = {}
for y in np.linspace(-0.85, 0.85, 18):
    r = mujoco.mj_ray(m, d, np.array([0.5, y, 1.5]), np.array([1.0, 0, 0]), None, 1, -1, g); n = m.geom(g[0]).name or "window bar"; hit[n] = hit.get(n, 0) + 1
print("18 rays from the booth through the window hit first:", hit)
