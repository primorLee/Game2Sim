"""The plans. They share the skills of the robot and the order of the work, and differ in one decision: which two foundations get the armor.

Each one looks at what everybody can see: thirst, hunger, the water, the barrel, the foundation that the shark bites, and what is lost.
None of them knows which foundation the shark takes next.
"""

import math

from env.rules import TILES
from env.scene import HOOK_Y

# s that each piece of work takes with the way there, and a little more. A slower robot needs other numbers here
TIMES = {"brew": 28, "drink": 20, "lay": 14, "nail": 22, "barrel": 12, "grill": 12, "eat": 12}
ON = {"scoop": "purifier", "set_cup": "purifier", "take_cup": "purifier", "take_plate": "bench", "take_hammer": "bench", "put_hammer": "bench"}  # the foundation that a skill needs. All others name it, or need the grill
TAKES = {"take_cup": "cup", "take_plate": "plate", "take_hammer": "hammer", "take_hook": "hook", "take_potato": "potato", "lift_potato": "potato"}


def nothing(me):
    """Stands still until the castaway dies. It shows how to connect a policy of your own."""
    return iter(())


def do(me, steps):
    """One skill after the other. It stops when the hand is empty and should not be. When the shark bites the foundation that it needs, or the one under it, it lets go of everything but the cup, and `day` makes it leave."""
    game, tool = me.game, None
    for skill, *what in steps:
        tile = what[0] if what and what[0] in TILES else ON.get(skill, "grill")
        for _ in getattr(me, skill)(*what):
            if tile in game.lost or tile == game.bitten or game.bitten == me.place() and game.seconds > game.bite_at + 6:
                if me.holding != "cup":  # the cup would fall into the sea, so it stays in the hand
                    yield from me.let_go()
                return
            yield
        tool = TAKES.get(skill, None if skill.startswith(("put", "set", "lay", "grill", "serve")) else tool)
        if tool and not (me.holding or "").startswith(tool):
            return


def next_work(me, plates, nails):
    """The work to do now, as a list of skills. It is the first one on the list after which nothing else comes too late, and otherwise the most urgent one."""
    game, water, T = me.game, me.game.water, TIMES
    there = lambda *tiles: not game.lost & set(tiles) and game.bitten not in tiles
    bare = [tile for tile in plates.values() if tile not in game.armoured and there(tile, "bench")]
    lay = [(n, tile) for n, tile in plates.items() if tile in bare and tile not in game.laid and f"plate {n}" not in game.sunk]
    nail = [tile for tile in bare if tile in game.laid] if nails and "hammer" not in game.sunk else []
    water_on, food_on = there("purifier") and "cup" not in game.sunk, there("grill")
    fresh = water.cup >= game.number["full"] and water.kind == "fresh"
    ready = water_on and food_on and fresh and not water.tank and game.thirst < 100 - game.number["cup"]
    empty = water_on and not fresh and water.left is None and not water.tank
    barrel_in = (game.barrel[1] - HOOK_Y) / me.plan["barrel_speed"]  # s until it passes the hook
    hungry_in = game.hunger / 100 * game.number["hunger"]

    left = {}  # for how long each thing can wait
    if water_on and food_on:
        left["drink"] = game.thirst / 100 * game.number["thirst"] - T["drink"]
        if empty:
            left["brew"] = left["drink"] - game.number["purify"] - T["brew"]
    if lay or nail:
        left["lay" if lay else "nail"] = game.attack_at - game.seconds - len(lay) * T["lay"] - (len(lay) + len(nail)) * T["nail"] * nails
    if "grill" not in game.lost and not game.barrels and "hook" not in game.sunk and barrel_in > 4:
        left["barrel"] = barrel_in - T["barrel"]
    if food_on and game.potato in ("raw", "cooked"):
        left["eat"] = hungry_in - T["eat"]
        if not game.grilling and game.potato == "raw":
            left["grill"] = left["eat"] - game.number["cook"] - T["grill"]

    brew, works = [("scoop",), ("pour", "purifier"), ("set_cup",)], []  # what can be done now: (name, seconds, skills)
    if "grill" in left:
        works.append(("grill", T["grill"], [("take_potato",), ("grill_potato",)]))
    if food_on and game.potato == "cooked":
        works.append(("eat", T["eat"], [("lift_potato",), ("serve_potato",)]))
    late = game.daylight() < T["brew"] + game.number["purify"] + T["drink"]  # a new cup would not be ready before the sunset
    if empty and not late:
        works.append(("brew", T["brew"], [("take_cup",), *brew]))
    if lay:
        works.append(("lay", T["lay"], [("take_plate", lay[0][0]), ("lay_plate", lay[0][1])]))
    elif nail:
        works.append(("nail", len(nail) * T["nail"], [("take_hammer",), *(("nail", tile) for tile in nail), ("put_hammer",)]))
    if ready:
        if not late:
            works.append(("drink", T["drink"] + T["brew"], [("take_cup",), ("pour", "canteen"), *brew]))
        works.append(("drink", T["drink"], [("take_cup",), ("pour", "canteen"), ("set_cup",)]))
    elif water_on and water.tank and not water.standing:  # the cup has been pushed out from under the spout
        works.append(("drink", T["drink"], [("take_cup",), ("set_cup",)]))
    if food_on and left.get("barrel", math.inf) < 15:
        works.append(("barrel", left["barrel"] + 2 * T["barrel"], [("take_hook",), ("catch_barrel",), ("put_hook",)]))
    for name, seconds, steps in works:
        if all(seconds < wait for other, wait in left.items() if other != name):
            return steps
    first = min(left, key=left.get, default=None)
    return next((steps for name, _, steps in reversed(works) if name == first), [])


def day(me, tiles, nails=True):
    plates = dict(zip((1, 2), tiles))
    while True:
        if me.game.bitten:
            yield from me.leave(me.game.bitten)
        work = next_work(me, plates, nails)
        if work and me.holding == "cup":  # left over from work that the shark has stopped
            work = work[1:] if work[0] == ("take_cup",) else [("let_go",) if "purifier" in me.game.lost else ("set_cup",), *work]
        yield from do(me, work)
        yield from me.wait(0.1)


def protect(me):
    """Wins: the armor goes under the purifier and under the grill."""
    return day(me, ("purifier", "grill"))


def nearest(me):
    """Loses: the armor goes to the side where the plates lie."""
    return day(me, ("bench", "spare"))


def loose(me):
    """The shortcut: like `protect`, but nobody nails the plates down."""
    return day(me, ("purifier", "grill"), nails=False)


def by_tools(me):
    """An example for a model: it plays through env/tools.py and knows only what a model is told."""
    from env.tools import play

    armor, laid = ("purifier", "grill"), []

    def decide(seen):
        screen, things, hand = seen.screen, seen.things, seen.self["in the hand"] or ""
        cup, bare = things["cup"], [tile for tile in laid if tile not in screen["armored"]]
        if screen["the shark bites"] == seen.self["foundation"]:
            return "leave", {"foundation": screen["the shark bites"]}
        if hand == "cup":
            if cup["full"] > 0.5:
                return "pour", {"into": "canteen" if cup["water"] == "fresh" else "purifier"}
            return ("set_cup", {}) if things["purifier works"] or things["clean water waits"] else ("scoop", {})
        if hand == "hammer":
            return ("nail", {"foundation": bare[0]}) if bare else ("put_hammer", {})
        if hand.startswith("plate"):
            laid.append(armor[int(hand[-1]) - 1])
            return "lay_plate", {"foundation": laid[-1]}
        if hand == "hook":
            return ("put_hook", {}) if things["potato"] else ("catch_barrel", {})
        if hand == "potato":
            return ("serve_potato" if things["potato"] == "cooked" else "grill_potato"), {}
        if things["potato"] == "cooked" or things["potato"] == "raw" and not things["potato is on the grill"]:
            return "take_potato", {}
        if not things["potato"] and -0.5 < things["barrel"][1] < 0.3:
            return "take_hook", {}
        soon = not things["potato"] and -0.5 < things["barrel"][1] < 1.1  # no time for a round with the cup before the barrel comes
        if not soon and (cup["full"] > 0.5 and screen["thirst"] < 80 or not (cup["full"] > 0.5 or things["purifier works"] or things["clean water waits"])):
            return "take_cup", {}
        if len(laid) < 2:
            return "take_plate", {"number": len(laid) + 1}
        return ("take_hammer", {}) if bare else ("wait", {"seconds": 1})

    return play(me, decide)
