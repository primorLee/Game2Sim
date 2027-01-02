"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score."""

import math

from env.detect import Held, lies_in, to_water
from env.rules import NUMBERS, Game
from env.scene import BARREL_R, BARREL_X, CUP_H, DEEP, DISH_Y, GRILL, GRILL_Z, HOOK_Y, NAIL, PLATE, SEA, TABLE, TABLE_Z, TILE, TILES, TRAY_Y, at, corner, drawn, layout, slot, turned
from env.shark import Shark
from env.water import Water, places
from policies import plans

CONTROL_S = 0.02
LONGEST_S = 600.0  # stops a trial that never ends, which is not a rule of the game
UPSTREAM = 2.5  # m, where a barrel comes into sight, and as far down the current it is out of sight again
SUNK = SEA - 0.5  # what is deeper than this is gone
THINGS = ("cup", "hammer", "hook", "plate 1", "plate 2")


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    plan = layout(seed)
    drink, eat = (round(plan[need] / 100 * NUMBERS[need][1], 1) for need in ("thirst", "hunger"))
    return {"first_drink_by_s": drink, "meal_by_s": eat, "barrel_s": plan["barrel_s"], "layout": plan,
            "problems": [f"{eat - plan['barrel_s']:.0f} s are not enough to fetch, grill, and eat the potato"] if eat - plan["barrel_s"] < NUMBERS["cook"][1] + 50 else []}


def hole(plan, tile):
    """Two corners of a foundation in the drawing."""
    x, y = (sorted((0.0, side * TILE)) for side in corner(plan, tile))
    return (x[0], y[0]), (x[1], y[1])


def drifts(plan, seconds):
    """Where a barrel is that nobody touches, in the drawing. When one is out of sight, the next one comes."""
    begins = plan["barrel_s"] - (UPSTREAM - HOOK_Y) / plan["barrel_speed"]
    return BARREL_X, UPSTREAM - plan["barrel_speed"] * max(0.0, seconds - begins) % (2 * UPSTREAM)


class Barrel:
    """The current takes it past the raft, until the hook has pulled it to the edge. Then it stays there."""

    def __init__(self, model, data, plan):
        self.data, self.begins = data, plan["barrel_s"] - (UPSTREAM - HOOK_Y) / plan["barrel_speed"]
        self._q = [model.joint(f"barrel {axis}").qposadr[0] for axis in ("x", "y", "turn")]
        self._v = [model.joint(f"barrel {axis}").dofadr[0] for axis in ("x", "y", "turn")]
        self._drive = [model.actuator(f"barrel {axis}").id for axis in ("x", "y")]
        self.ask = plan["barrel_speed"] * (1 + model.dof_damping[self._v[1]] / model.actuator_gainprm[self._drive[1], 0])  # the joint brakes a little
        self.caught = False

    def place(self):
        x, y = self.data.qpos[self._q[:2]]
        return float(BARREL_X + x), float(UPSTREAM + y)

    def step(self, seconds, hooked):
        """Returns True once, when it is in."""
        x, y = self.place()
        if not self.caught and hooked and x < TILE + BARREL_R + 0.06 and abs(y - HOOK_Y) < 0.5:
            self.caught = True
            self.data.ctrl[self._drive] = 0
            return True
        if y < -UPSTREAM:
            self.data.qpos[self._q], self.data.qvel[self._v] = 0, 0
        self.data.ctrl[self._drive[1]] = 0 if self.caught or seconds < self.begins else -self.ask
        return False


def to_the_end(me, moves):
    """A plan, and then a robot that stands still, because its motors would go on with the last speed."""
    yield from moves
    while True:
        yield from me.wait(1.0)


def run(plan, seed, rules_off=(), watch=None, robot=None):
    """Plays a plan by its name, or any function that gets the robot. `robot` is the class of another robot, for tests."""
    import mujoco
    import numpy as np

    from env.eyes import Eyes
    from env.scene import build

    if robot is None:
        from env.robot import Robot as robot

    start = layout(seed)
    game, model = Game(rules_off, start), build(start)
    data = mujoco.MjData(model)
    game.water, game.shark = Water(places(start), game.number), Shark(start)
    barrel = Barrel(model, data, start)
    game.barrel = barrel.place()
    me = robot(model, data, start, game)
    me.eyes = Eyes(start, data, game)
    mujoco.mj_forward(model, data)
    moves = to_the_end(me, (plan if callable(plan) else getattr(plans, plan))(me))

    body = {name: model.body(name).id for name in (*THINGS, "potato", "shark")}
    fin = model.body("shark").mocapid[0]
    nails = {(n, mark): model.joint(f"nail {n} {mark}").qposadr[0] for n in (1, 2) for mark in "ab"}
    hold = {tile: model.equality(f"hold {tile}").id for tile in TILES}
    slots = {tile: (*slot(start, tile)[0], slot(start, tile)[1]) for tile in TILES}
    lies = {(n, tile): Held(start_s=0.3, end_s=0.3) for n in (1, 2) for tile in TILES}
    on_grill, on_dish = Held(start_s=0.3, end_s=0.1), Held(start_s=0.3, end_s=0.1)
    q, v = model.joint("potato").qposadr[0], model.joint("potato").dofadr[0]
    # one number per geom: what touches what is then a product of two of them
    ROBOT, HOOK, BARREL, POTATO = 2, 3, 5, 7
    whose = np.ones(model.ngeom, dtype=int)
    for geom in range(model.ngeom):
        name = model.body(model.geom_bodyid[geom]).name
        whose[geom] = ROBOT if name.startswith("robot ") else {"hook": HOOK, "barrel": BARREL, "potato": POTATO}.get(name, 1)

    def put_potato(x, y, z):
        data.qpos[q:q + 7] = [*at(start, x, y), z, math.cos(turned(start, 0) / 2), 0, 0, math.sin(turned(start, 0) / 2)]
        data.qvel[v:v + 6] = 0

    each, gone = round(CONTROL_S / model.opt.timestep), set()
    try:
        while not game.over and game.seconds < LONGEST_S:
            next(moves)
            mujoco.mj_step(model, data, nstep=each)
            game.tick(CONTROL_S)
            touching = set((whose[data.contact.geom[:, 0]] * whose[data.contact.geom[:, 1]]).tolist())

            # water
            bottom = data.xpos[body["cup"]]
            for event, facts in game.water.step(CONTROL_S, bottom.tolist(), (bottom + CUP_H * data.xmat[body["cup"]].reshape(3, 3)[:, 2]).tolist(), game.lost):
                game.happen(event, **facts)

            # armor
            for n in (1, 2):
                x, y, z = data.xpos[body[f"plate {n}"]]
                turn = data.xmat[body[f"plate {n}"]].reshape(3, 3)
                place = (*drawn(start, x, y), start["mirror"] * (math.atan2(turn[1, 0], turn[0, 0]) - turned(start, 0)))
                flat = abs(z - PLATE[2]) < 0.012 and turn[2, 2] > math.cos(math.radians(8))
                for tile in TILES:
                    change = lies[n, tile].step(CONTROL_S, flat and tile not in game.lost and lies_in(place, slots[tile], 0.07, math.radians(12)))
                    if change:
                        game.happen("plate laid" if change == "began" else "plate moved", tile=tile, plate=n)
            for (n, mark), joint in list(nails.items()):
                if data.qpos[joint] >= 0.9 * NAIL:
                    del nails[n, mark]
                    game.happen("nail in", plate=n, nail=mark)

            # food
            if barrel.step(game.seconds, HOOK * BARREL in touching):
                game.happen("barrel in")
                put_potato(TABLE[0], TABLE[1] + TRAY_Y, TABLE_Z + 0.036)
            game.barrel = barrel.place()
            if game.potato in ("raw", "cooked"):
                x, y = drawn(start, *data.xpos[body["potato"]][:2])
                z = data.xpos[body["potato"]][2]
                still = np.linalg.norm(data.qvel[v:v + 3]) < 0.05 and ROBOT * POTATO not in touching
                change = on_grill.step(CONTROL_S, still and max(abs(x - GRILL[0]), abs(y - GRILL[1])) < 0.2 and 0 < z - GRILL_Z < 0.06)
                if change:
                    game.happen("potato on grill" if change == "began" else "potato off grill")
                if on_dish.step(CONTROL_S, still and math.dist((x, y), (TABLE[0], TABLE[1] + DISH_Y)) < 0.07 and 0 < z - TABLE_Z < 0.06) == "began":
                    game.happen("potato on dish", potato=game.potato)
                    if game.potato == "eaten":
                        put_potato(-0.3, 0.0, DEEP + 0.03)

            # the sea
            for tile in game.lost:
                data.eq_active[hold[tile]] = 0
            for name in THINGS:
                if name not in gone and data.xpos[body[name]][2] < SUNK:
                    gone.add(name)
                    game.happen("sank", thing=name)
            if to_water(me.pose()[:2], TILE, [hole(start, tile) for tile in game.lost]) < game.number["edge"]:
                game.happen("overboard")
            game.shark.step(CONTROL_S, game)
            heading = turned(start, game.shark.heading + game.shark.shake) / 2
            data.mocap_pos[fin] = [*at(start, game.shark.x, game.shark.y), SEA - (0.10 if game.shark.biting else 0.15)]
            data.mocap_quat[fin] = [math.cos(heading), 0, 0, math.sin(heading)]
            if watch:
                watch(model, data, game, me, game.water)
    finally:  # a plan that raises an error closes the renderer too
        me.eyes.close()
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": game.seconds,
        "source_score": game.score, "start": start, "events": game.events,
    }
