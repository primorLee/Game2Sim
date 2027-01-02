"""Plays one trial: the plans move the robots, the detectors turn motion into events, the rules keep the score."""

import math

from env.detect import Held
from env.rules import Game
from env.scene import BUTTONS, CREW, LEFT, OTHERS, RIGHT, ROBOTS, SIDE, SWIPE, TRAVEL, layout
from policies import plans

LONGEST_S = 300.0  # stops a trial that never ends, which is not a rule of the game


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    plan = layout(seed)
    places = {**plan["scanners"], **plan["stations"]}
    return {"between_m": round(max(plan["stations"].values()) - min(plan["stations"].values()), 2), "layout": plan,
            "problems": [f"{name} is too close to the end of the wall" for name, x in places.items() if not LEFT + 0.8 < x < RIGHT - 0.8]}


def run(plan, seed, rules_off=(), watch=None):
    import mujoco
    import numpy as np

    from env.eyes import Eyes
    from env.others import unseen, wander
    from env.robot import CONTROL_S, Robot
    from env.scene import build

    start, game = layout(seed), Game(rules_off)
    model = build(start)
    data = mujoco.MjData(model)
    robots = {name: Robot(name, model, data, start, game) for name in ROBOTS}
    eyes = Eyes(start, data, game)
    for robot in robots.values():
        robot.all, robot.eyes = robots, eyes
    policy = plan if callable(plan) else getattr(plans, plan)
    moves = [policy(robots[name]) for name in CREW] + [wander(robots[name], seed) for name in OTHERS]
    impostor = robots[start["impostor"]]

    at = {name: model.joint(name).qposadr[0] for name in ("card", "breaker", "garbage", *(f"button {n}" for n in range(1, len(BUTTONS) + 1)), *(f"plate {w}" for w in SIDE))}
    # one number per geom: 1 to 4 for the robots, 0 for the rest. Two different robots that touch give a product above 1
    whose = np.zeros(model.ngeom, dtype=int)
    for geom in range(model.ngeom):
        body = model.body(model.geom_bodyid[geom]).name
        whose[geom] = next((k for k, name in enumerate(ROBOTS, 1) if body.startswith(name + " ")), 0)
    plates = {wall: Held(start_s=0.2, end_s=0.1) for wall in SIDE}
    buttons = {n: Held(start_s=0.05, end_s=0.1) for n in range(1, len(BUTTONS) + 1)}
    breaker, chute = Held(start_s=0.1), Held(start_s=game.number["garbage"])
    caught = {name: Held(start_s=game.number["catch"]) for name in CREW}
    bumped = Held(start_s=0.05, end_s=1.0)
    step_s, each, entered = model.opt.timestep, round(CONTROL_S / model.opt.timestep), None
    while not game.over and game.seconds < LONGEST_S:
        for move in moves:
            next(move, None)
        for _ in range(each):
            mujoco.mj_step(model, data)
            game.tick(step_s)
            if game.alarm_at is None and game.seconds >= start["sabotage_s"]:
                game.happen("sabotage", what="reactor")
            for wall, held in plates.items():
                change = held.step(step_s, data.qpos[at[f"plate {wall}"]] > 0.5 * TRAVEL)
                if change:
                    game.happen("scanner held" if change == "began" else "scanner released", scanner=wall)
            for number, held in buttons.items():
                if held.step(step_s, data.qpos[at[f"button {number}"]] > 0.5 * TRAVEL) == "began":
                    game.happen("button pressed", number=number)
            card = data.qpos[at["card"]] / SWIPE
            if card < 0.2:
                entered = None
            elif entered is None:
                entered = game.seconds
            elif entered >= 0 and card > 0.8:
                game.happen("card swiped", speed=round(0.6 * SWIPE / (game.seconds - entered), 3))
                entered = -1.0
            if breaker.step(step_s, data.qpos[at["breaker"]] > math.radians(45)) == "began":
                game.happen("breaker down")
            if chute.step(step_s, data.qpos[at["garbage"]] > math.radians(45)) == "began":
                game.happen("chute emptied")
            if game.over:
                break
        alone = unseen(impostor) if game.seconds > game.number["quiet"] else []
        for name, held in caught.items():
            hunted = robots[name] in alone and impostor.sees(robots[name]) and impostor.far(robots[name].pose()[:2]) < game.number["near"]
            if held.step(CONTROL_S, hunted) == "began":
                game.happen("caught", robot=name)
        both = whose[data.contact.geom].reshape(-1, 2)
        both = both[(both[:, 0] * both[:, 1] > 0) & (both[:, 0] != both[:, 1])]
        if bumped.step(CONTROL_S, len(both) > 0) == "began":
            game.happen("robots touch", robots=sorted(list(ROBOTS)[k - 1] for k in both[0]))
        if watch:
            watch(model, data, game, robots)
    eyes.close()
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": game.seconds,
        "source_score": game.score, "start": start, "events": game.events,
    }
