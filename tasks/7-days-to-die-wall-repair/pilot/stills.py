"""Pictures of one evening for the proposal, without the numbers on the screen: python -m pilot.stills win 100, and python -m pilot.stills lose 100 for the horde"""
import sys

import mujoco
from PIL import Image

from env.real import Stage, free_camera
from pilot.demo import CLOSE, YARD, Film, play

if __name__ == "__main__":
    plan, seed = sys.argv[1], int(sys.argv[2])
    w, states = play(plan, seed)
    if plan == "lose":  # after 22:00
        film = Film(w, states, plan, seed)
        film.arrive()
        for name, until, broken in (("7-horde-at-the-hole", 6.0, 0), ("8-horde-in-the-yard", 11.5, 1)):
            while film.horde.seconds < until:
                film.horde.step()
            w.d.qpos[:] = states[-1]["q"]
            w.game.seconds = film.end
            mujoco.mj_forward(w.m, w.d)
            x, y, z, far, turn, up = film.eye(broken)
            Image.fromarray(film.stage.picture(free_camera((x, y, z), far, turn, -up), 1600, 900)).save(f"downloads/corner-{name}.jpg", quality=93)
        sys.exit()
    w.m.vis.global_.fovy = 50
    stage, base, start = Stage(w), w.q["x"], w.lay["start"]
    first = lambda fits, more: next(k for k, s in enumerate(states) if fits(s)) + more
    when = lambda event: next(e["t"] for e in w.game.events if e["event"] == event)
    at_time = lambda t: first(lambda s: s["t"] >= t, 0)
    hole = w.spots[0]
    picks = {"1-overview": (first(lambda s: s["act"] == "fetch" and not s["driving"], 250), "yard"), "2-loading-wood": (first(lambda s: s["wood"] == 2, 380), "fetch"),
             "3-setting-the-panel": (at_time(when("laid") - 1.6), "repair"), "4-driving-it-home": (at_time(when("repaired") - .03), "repair"),
             "5-hole-closed": (at_time(when("driven_home") + 75), "hole"), "6-after-three-blocks": (first(lambda s: s["whole"] == 3, 150), "wall")}
    for name, (k, shot) in picks.items():
        s = states[k]
        w.d.qpos[:] = s["q"]
        w.game.seconds, w.game.missing = s["t"], s["missing"]
        mujoco.mj_forward(w.m, w.d)
        x, y, yaw = s["q"][base:base + 3]
        if shot == "yard":
            at, far, turn, up = YARD[:3], YARD[3], YARD[4], YARD[5]
        elif shot == "hole":
            at, far, turn, up = (hole, 3.95, .9), 1.2, 70, -12
        elif shot == "wall":
            at, far, turn, up = (x + start[0] - 1.2, 3.6, .9), 4.6, 75, -8
        else:
            turn, up, far = CLOSE[shot]
            at = (x + start[0], y + start[1], .80)
        Image.fromarray(stage.picture(free_camera(at, far, turn, -up), 1600, 900)).save(f"downloads/corner-{name}.jpg", quality=93)
        print(name, round(s["t"], 1), "s")
