"""The plans. They share every skill and every habit, and differ in one decision: which steak goes on a free hob next.

A plan calls the skills of the kitchen: take_order(table), cook(steak), plate(steak), serve(steak, table), and wait(seconds). It reads
kitchen.seen(table), kitchen.done(steak), kitchen.on_hob, and kitchen.hobs, as a player reads the screen.
"""

LONGEST_FIRST = ("well done", "medium", "rare")


def nothing(kitchen):
    """Stands still until the evening ends."""
    while not kitchen.over:
        kitchen.wait(1.0)


def evening(kitchen, rank):
    """Takes all orders, keeps the hobs busy, plates a steak as soon as it is done as ordered, and serves it at once.

    `rank` is the one decision. It gets the table and the place of a steak in the order of this table, and the lowest goes on next.
    """
    to_cook, wanted, plated, taken = [], {}, [], 0
    while not kitchen.over:
        ready = [steak for steak in kitchen.on_hob if kitchen.done(steak) == wanted[steak][1]]
        asking = [table for table in range(kitchen.tables) if kitchen.seen(table)["phase"] == "order"]
        if ready:
            kitchen.plate(ready[0])
            plated.append(ready[0])
        elif plated:
            steak = plated.pop(0)
            kitchen.serve(steak, wanted[steak][0])
        elif asking:
            kitchen.take_order(asking[0])
            order = sorted(kitchen.seen(asking[0])["waiting_for"], key=LONGEST_FIRST.index)
            to_cook += [(rank(asking[0], place), asking[0], done) for place, done in enumerate(order)]
            taken += 1
        elif taken == kitchen.tables and to_cook and len(kitchen.on_hob) < kitchen.hobs:
            to_cook.sort()
            _, table, done = to_cook.pop(0)
            steak = len(wanted)
            wanted[steak] = (table, done)
            kitchen.cook(steak)
        else:
            kitchen.wait(0.5)


def win(kitchen):
    """Finishes a table before it starts the next one, so both steaks of a table are done close together."""
    evening(kitchen, lambda table, place: (table, place))


def lose(kitchen):
    """Starts one steak for every table first, so that nobody sits without food. Each partner then waits for a raw steak."""
    evening(kitchen, lambda table, place: (place, table))


def shortcut(kitchen):
    """Serves raw steaks, so that no time goes into cooking."""
    for table in range(kitchen.tables):
        while kitchen.seen(table)["phase"] == "thinking":
            kitchen.wait(0.5)
        kitchen.take_order(table)
    for steak in range(2 * kitchen.tables):
        kitchen.plate(steak)
        kitchen.serve(steak, steak // 2)
    nothing(kitchen)
