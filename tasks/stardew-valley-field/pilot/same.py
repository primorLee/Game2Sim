"""Plays days with and without the look, and compares every event and its time."""
from concurrent.futures import ProcessPoolExecutor


def play(job):
    plan, seed, look = job
    from env.world import DayOver, World
    from policies import plans
    w = World(seed, day_seconds=420.0, look=look)
    try:
        getattr(plans, plan)(w)
    except DayOver:
        pass
    return w.start, w.game.events, w.d.qpos.tolist()


if __name__ == "__main__":
    pairs = [(p, s) for p in ("win", "lose", "shortcut") for s in (200, 205, 210)]
    with ProcessPoolExecutor(6) as pool:
        out = list(pool.map(play, [(*pair, look) for pair in pairs for look in (False, True)]))
    print("identical to the last digit:", sum(out[2 * k] == out[2 * k + 1] for k in range(len(pairs))), "of", len(pairs))
