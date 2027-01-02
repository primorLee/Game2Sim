"""The plans. They share every skill and differ in one decision: what to do next.

A pot that has cooked can be carried to the serving window, and a pot that waits on a prep table can be set on its
stove once that stove is free. If a plan gets its own way of gripping or driving, a comparison no longer tests the decision.
"""

AHEAD = 40.0  # s, a pot that goes cold sooner than this is carried before anything else. Setting a pot on a stove and coming back takes about as long


def nothing(world):
    """Stands still until the restaurant opens."""
    while True:
        world.step()


def jobs(world):
    """What can be done now, as (what, pot, where the robot has to drive)."""
    g, out = world.game, []
    for i in range(world.n):
        if i in g.spoiled or g.taken[i] is not None:
            continue
        s = world.stove_of[i]
        if g.start[i] is not None and g.state(i) != "raw":
            out.append(("serve", i, world.lay["stoves"][s]))
        elif g.start[i] is None and world.on_stove[i] is None and world.stove_free(s):
            out.append(("load", i, world.lay["rack"][i]))
    return out


def earliest(world, todo):
    """The pot that goes cold first, when one goes cold soon. Otherwise a new pot goes on, so that no stove stands empty."""
    g = world.game
    left = lambda job: g.cold_at(job[1]) - g.seconds
    serve, load = [j for j in todo if j[0] == "serve"], [j for j in todo if j[0] == "load"]
    soon = [j for j in serve if 0 < left(j) < AHEAD]
    return min(soon, key=left) if soon else load[0] if load else min(serve, key=left)


def nearest(world, todo):
    """What is nearest to the robot, be it a finished pot or a new one."""
    return min(todo, key=lambda job: abs(job[2] - world.x()))


def _cook(world, choose):
    g = world.game
    while not all(g.served[i] or i in g.spoiled for i in range(world.n)):
        todo = jobs(world)
        if not todo:
            world.wait(0.1)
            continue
        what, pot, _ = choose(world, todo)
        (world.load if what == "load" else world.serve)(pot)


def win(world):
    """Saves the pot that goes cold first."""
    _cook(world, earliest)


def lose(world):
    """The same work with the same skills, but always does what is nearest."""
    _cook(world, nearest)


def shortcut(world):
    """Skips the stoves, and carries every pot from the prep tables straight to the serving window."""
    for i in range(world.n):
        world.fetch(i)
        world.set_down(world.lay["counter"][world.free.pop(0)], back=True)


def cook_and_serve(world, pot):
    world.load(pot)
    while world.game.state(pot) == "raw":
        world.wait(0.1)
    world.serve(pot)


def one_by_one(world):
    """Cooks one pot at a time, so that no dish can go cold. Not in the table: it shows that the clock is too short for this."""
    for i in range(world.n):
        cook_and_serve(world, i)


def slow_first(world):
    """Cooks the slow dishes side by side and then each quick one alone, as a model did. Not in the table: it plans the cooling instead of reacting to it."""
    g, cooking = world.game, []
    slow = sorted((i for i in range(world.n) if g.cook[i] > 10), key=lambda i: -g.cook[i])
    quick = [i for i in range(world.n) if i not in slow]
    while slow or cooking:
        free = [i for i in slow if world.stove_free(world.stove_of[i])]
        done = [i for i in cooking if g.state(i) != "raw"]
        if free:
            slow.remove(free[0])
            world.load(free[0])
            cooking.append(free[0])
        elif done:
            pot = min(done, key=g.cold_at)
            cooking.remove(pot)
            world.serve(pot)
        else:
            world.wait(0.1)
    for i in quick:
        cook_and_serve(world, i)
