"""One block alone: a panel from the store onto the ledge, and the hammer drives it home. python -m pilot.one [seed] [panels] [png]"""
import collections
import sys

from env.layout import HOME_Y, WALL_Y
from env.world import Over, World

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    w = World(seed, off=["blood_moon"], limit=400)
    touched = collections.Counter()

    def frame(world):
        for c in world.d.contact.geom.tolist():
            one, two = (world.body_of[g] for g in c)
            if (one in world.mine or two in world.mine) and not set(c) & world.pads:
                names = [world.m.geom(g).name or world.m.body(world.body_of[g]).name for g in c]
                if not any("wood" in n for n in names) and not {"handle", "head"} & set(names):
                    touched[tuple(names), round(world.seconds)] += 1
    w.on_frame = frame
    try:
        w.fetch(count)
        for k in range(max(1, count)):
            w.repair(k)
    except Over:
        pass
    for e in w.game.events:
        print(e)
    for k in range(count):
        p = w.d.xpos[w.wood[k]]
        print("panel", k, p.round(4), "from home", round(HOME_Y - p[1], 4))
    print("bumps", w.bumps, "own", w.own, "t", round(w.seconds, 1), "hammer", w.d.xpos[w.hammer].round(3), "missing", w.game.missing, "home", w.game.home)
    print(list(touched.items())[:12])
    if len(sys.argv) > 3:
        import mujoco
        from PIL import Image
        r = mujoco.Renderer(w.m, 720, 1280)
        c = mujoco.MjvCamera()
        c.lookat[:], c.distance, c.azimuth, c.elevation = (w.spots[0] - .4, WALL_Y - .4, .8), 2.6, 130, -20
        r.update_scene(w.d, c)
        Image.fromarray(r.render()).save(sys.argv[3])
