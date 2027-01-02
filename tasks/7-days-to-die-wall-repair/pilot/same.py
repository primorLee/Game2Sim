"""Plays evenings with and without the look, and compares every event, its time, and the last state.

    python -m pilot.same
"""
from concurrent.futures import ProcessPoolExecutor


def play(job):
    plan, seed, look = job
    from env.world import Over, World
    from policies import plans
    w = World(seed, look=look)
    try:
        getattr(plans, plan)(w)
        plans.nothing(w)
    except Over:
        pass
    return w.start, w.game.events, w.d.qpos.tolist()


if __name__ == "__main__":
    pairs = [(p, s) for p in ("win", "lose", "shortcut") for s in (200, 205, 210)]
    with ProcessPoolExecutor(6) as pool:
        out = list(pool.map(play, [(*pair, look) for pair in pairs for look in (False, True)]))
    print("identical to the last digit:", sum(out[2 * k] == out[2 * k + 1] for k in range(len(pairs))), "of", len(pairs))
