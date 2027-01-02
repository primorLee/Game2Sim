"""Plays days with half the time step of the physics, and compares how they end: python -m pilot.halfstep"""
from concurrent.futures import ProcessPoolExecutor


def play(job):
    plan, seed, half = job
    from env import world
    if half:
        world.STEP, world.CONTROL = world.STEP / 2, world.CONTROL * 2
    from policies import plans
    w = world.World(seed)
    try:
        getattr(plans, plan)(w)
        plans.nothing(w)
    except world.DayOver:
        pass
    return w.game.completed, round(w.game.seconds, 2), w.game.done()


if __name__ == "__main__":
    pairs = [(p, s) for p in ("win", "lose") for s in (100, 104, 108, 112)]
    with ProcessPoolExecutor(4) as pool:
        out = list(pool.map(play, [(*pair, half) for pair in pairs for half in (False, True)]))
    for k, pair in enumerate(pairs):
        print(*pair, "2 ms", out[2 * k], "1 ms", out[2 * k + 1])
    print("same ending:", sum(out[2 * k][0] == out[2 * k + 1][0] for k in range(len(pairs))), "of", len(pairs))
